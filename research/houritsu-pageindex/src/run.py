"""Run pipelines over data/questions.json, score mechanically, log cost/latency.
usage: run.py PIPELINE [--qids Q01,Q02] [--workers 4]
pipelines: llm_only rag_snap_naive rag_snap_versions rag_diff pi_snap pi_diff
"""
import argparse, json, os, re, sys, time, unicodedata
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib
from lib import llm, parse_json, SNAP, ROOT

QS = json.load(open(os.path.join(ROOT, "data/questions.json")))
OUT = os.path.join(ROOT, "results/runs")
K = 10
ART_CAP = 4000     # chars of an article text shown to the agent per read
STEP_CAP = 60000   # chars shown per agent step


def fmt_instr(q):
    return (f"質問: {q['question']}\n\n回答は次の形式のJSONのみで出力すること（説明文は不要）: {q['schema']}\n"
            "施行日は YYYY-MM-DD で答える。")


# ---------------- scoring ----------------
def norm_date(s):
    s = str(s)
    m = re.search(r"(\d{4})-(\d{1,2})-(\d{1,2})", s) or re.search(r"(\d{4})年\s*(\d{1,2})月\s*(\d{1,2})日", s)
    return f"{int(m[1]):04d}-{int(m[2]):02d}-{int(m[3]):02d}" if m else None


def norm_s(s):
    return re.sub(r"\s", "", unicodedata.normalize("NFKC", str(s)))


def score(q, ans):
    if not isinstance(ans, dict):
        return dict(correct=False, f1=0.0, reason="no-json")
    t = q["type"]
    try:
        if t == "change_dates":
            got = {norm_date(x) for x in ans.get("dates", [])} - {None}
            gt = set(q["gt"])
        elif t == "articles_changed_by":
            got = {norm_s(x) for x in ans.get("articles", [])}
            gt = {norm_s(x) for x in q["gt"]}
        elif t == "change_count":
            return dict(correct=int(ans.get("count")) == q["gt"], f1=float(int(ans.get("count")) == q["gt"]))
        elif t == "last_amending_law":
            c = norm_s(ans.get("law_num", "")) == norm_s(q["gt"])
            return dict(correct=c, f1=float(c))
        else:  # date answers
            c = norm_date(ans.get("date")) == q["gt"]
            return dict(correct=c, f1=float(c))
    except Exception as e:
        return dict(correct=False, f1=0.0, reason=f"parse:{e}")
    tp = len(got & gt)
    p, r = tp / len(got) if got else 0, tp / len(gt) if gt else 0
    return dict(correct=got == gt, f1=(2 * p * r / (p + r)) if p + r else 0.0)


# ---------------- pipelines ----------------
_idx = {}


def get_index(kind, law):
    if (kind, law) not in _idx:
        _idx[(kind, law)] = lib.VecIndex(lib.CORPORA[kind](law))
    return _idx[(kind, law)]


def p_llm_only(q):
    r = llm(fmt_instr(q) + "\n（資料は与えられない。記憶に基づいて答えること）")
    return dict(ans=parse_json(r["text"]), calls=[r], retrieved=[])


def p_rag(kind):
    def f(q):
        hits = get_index(kind, q["law"]).search(q["question"], K)
        ctx = "\n\n".join(f"--- 資料{i+1} ---\n{c['text'][:3000]}" for i, (c, _) in enumerate(hits))
        r = llm(f"以下は{q['law']}の改正履歴に関する検索結果（上位{K}件）である。資料だけを根拠に答えること。\n\n{ctx}\n\n{fmt_instr(q)}")
        return dict(ans=parse_json(r["text"]), calls=[r], retrieved=[c["id"] for c, _ in hits])
    return f


_snap_trees, _diff_trees = {}, {}


def get_snap(law):
    if law not in _snap_trees:
        trees = lib.snap_trees(law)
        _snap_trees[law] = [(t, lib.node_text_map(t)) for t in trees]
    return _snap_trees[law]


def get_diff(law):
    if law not in _diff_trees:
        t = lib.diff_tree(law)
        _diff_trees[law] = (t, lib.node_text_map(t))
    return _diff_trees[law]


def is_noise(n):  # drop 附則 subtrees from TOC shown to the agent
    return re.sub(r"\s", "", n["title"]).startswith("附則")


def toc_main(tree):
    out = []
    for n in lib.flatten(tree["structure"]):
        if re.sub(r"\s", "", n["title"]).startswith("附則"):
            break
        out.append(f"[{n['node_id']}] {n['title']}")
    return out


def find_article(nmap, tree, article):
    for n in lib.flatten(tree["structure"]):
        t = re.sub(r"\s", "", n["title"])
        if t.startswith("附則"):
            return None
        if re.match(re.escape(article) + r"(（|$)", t):
            return n
    return None


def agent_loop(q, system_prompt, step_fn, max_steps):
    transcript, calls, reads = "", [], []
    for step in range(max_steps):
        last = step == max_steps - 1
        prompt = system_prompt + (f"\n\n## これまでの経過\n{transcript}" if transcript else "") + \
            ("\n\n【最終ステップ】これ以上読めない。answerを出力せよ。" if last else "") + \
            f"\n\n## 質問\n{q['question']}\n\n次のいずれかのJSONを1つだけ出力: 読む場合は{{\"action\":\"read\", ...}}、答える場合は{{\"action\":\"answer\",\"answer\":{q['schema']}}}"
        r = llm(prompt)
        calls.append(r)
        a = parse_json(r["text"])
        if not a:
            return dict(ans=None, calls=calls, retrieved=reads, note="unparseable")
        if a.get("action") == "answer" or last:
            return dict(ans=a.get("answer", a), calls=calls, retrieved=reads, steps=step + 1)
        obs, rd = step_fn(a)
        reads += rd
        transcript += f"\n[step {step+1}] あなたの行動: {json.dumps(a, ensure_ascii=False)}\n[結果]\n{obs}\n"
    return dict(ans=None, calls=calls, retrieved=reads)


def p_pi_snap(q):
    law = q["law"]
    trees = get_snap(law)
    revs = SNAP[law]
    rl = "\n".join(f"R{i}: {r['enforced']}施行 {r['amend_num']}" for i, r in enumerate(revs))
    sysm = (f"あなたは{law}の改正履歴を調べる。リポジトリには各改正（リビジョン）施行後の全文がツリー索引(PageIndex)として保存されている。\n"
            f"リビジョン一覧（古い順）:\n{rl}\n\n最新リビジョン R{len(revs)-1} の目次:\n" + "\n".join(toc_main(trees[-1][0])) +
            "\n\n使える行動:\n"
            "- {\"action\":\"read\",\"items\":[{\"rev\":3,\"article\":\"第二十七条\"}, ...]}  指定リビジョンの条文を読む（1回に最大30件、各条文は先頭" + str(ART_CAP) + "文字まで）\n"
            "- {\"action\":\"toc\",\"rev\":3}  指定リビジョンの目次を見る\n"
            "複数の改正にまたがる変更を調べるには、複数リビジョンの同じ条を読んで自分で比較する。同じ施行日に複数のリビジョンがあることに注意。")

    def step(a):
        if a.get("action") == "toc":
            i = int(a.get("rev", 0))
            return "\n".join(toc_main(trees[i][0])), [f"TOC:R{i}"]
        out, rd, used = [], [], 0
        for it in (a.get("items") or [])[:30]:
            try:
                i, art = int(it["rev"]), it["article"]
                n = find_article(trees[i][1], trees[i][0], art)
                body = (n["text"] if n else "（該当条なし）")[:ART_CAP]
            except Exception as e:
                body = f"（指定エラー: {e}）"
                i, art = it.get("rev"), it.get("article")
            used += len(body)
            out.append(f"--- R{i} {art} ---\n{body}")
            rd.append(f"R{i}:{art}")
            if used > STEP_CAP:
                out.append("（出力上限。残りは省略）")
                break
        return "\n".join(out) or "（itemsが空）", rd

    return agent_loop(q, sysm, step, 8)


def p_pi_diff(q):
    law = q["law"]
    tree, nmap = get_diff(law)
    sysm = (f"あなたは{law}の改正履歴を調べる。改正履歴はツリー索引(PageIndex)になっており、第一階層が改正（R番号・施行日・改正法令番号）、"
            "その下が各改正で変更された条（［新設］［変更］［削除］）で、各条のノードに差分（unified diff）が入っている。\n\n"
            "ツリー（node_idと題名）:\n" + "\n".join(lib.toc_lines(tree["structure"])) +
            f"\n\n使える行動: {{\"action\":\"read\",\"node_ids\":[\"0012\",...]}} 指定ノードの本文（差分）を読む（1回最大30件、各先頭{ART_CAP}文字まで）。"
            "題名だけで判断できる場合は読まずに答えてよい。")

    def step(a):
        out, rd, used = [], [], 0
        for nid in (a.get("node_ids") or [])[:30]:
            n = nmap.get(str(nid).zfill(4))
            body = (n["text"] if n else "（該当ノードなし）")[:ART_CAP]
            used += len(body)
            out.append(f"--- [{nid}] {n['title'] if n else ''} ---\n{body}")
            rd.append(str(nid))
            if used > STEP_CAP:
                out.append("（出力上限。残りは省略）")
                break
        return "\n".join(out) or "（node_idsが空）", rd

    return agent_loop(q, sysm, step, 6)


PIPES = dict(llm_only=p_llm_only, rag_snap_naive=p_rag("rag_snap_naive"), rag_snap_versions=p_rag("rag_snap_versions"),
             rag_diff=p_rag("rag_diff"), pi_snap=p_pi_snap, pi_diff=p_pi_diff)


def run_one(pipe, q):
    path = os.path.join(OUT, pipe, f"{q['id']}.json")
    if os.path.exists(path):
        return json.load(open(path))
    t = time.time()
    res = PIPES[pipe](q)
    sc = score(q, res["ans"])
    rec = dict(qid=q["id"], pipeline=pipe, type=q["type"], law=q["law"], gt=q["gt"], ans=res["ans"], **sc,
               n_calls=len(res["calls"]), cost_usd=sum(c["cost"] for c in res["calls"]),
               tokens_in=sum(c["tin"] for c in res["calls"]), tokens_out=sum(c["tout"] for c in res["calls"]),
               llm_latency_s=sum(c["latency"] for c in res["calls"]), wall_s=time.time() - t,
               errors=[c["error"] for c in res["calls"] if c.get("error")], retrieved=res.get("retrieved"),
               raw_last=res["calls"][-1]["text"][:600] if res["calls"] else "", model=lib.MODEL)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(rec, open(path, "w"), ensure_ascii=False, indent=1)
    return rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pipe")
    ap.add_argument("--qids")
    ap.add_argument("--workers", type=int, default=4)
    a = ap.parse_args()
    qs = [q for q in QS if not a.qids or q["id"] in a.qids.split(",")]
    # warm shared state serially (indexes/trees are built lazily and are not thread safe)
    for law in {q["law"] for q in qs}:
        if a.pipe.startswith("rag_"):
            get_index(a.pipe, law)
        elif a.pipe == "pi_snap":
            get_snap(law)
        elif a.pipe == "pi_diff":
            get_diff(law)
    with ThreadPoolExecutor(a.workers) as ex:
        recs = list(ex.map(lambda q: run_one(a.pipe, q), qs))
    for r in recs:
        print(r["qid"], r["type"], "OK " if r["correct"] else "NG ", f"f1={r['f1']:.2f}", f"calls={r['n_calls']} ${r['cost_usd']:.4f} {r['wall_s']:.0f}s", "ans=", json.dumps(r["ans"], ensure_ascii=False)[:90], "gt=", str(r["gt"])[:60])
    n = len(recs)
    print(f"{a.pipe}: acc={sum(r['correct'] for r in recs)}/{n} cost=${sum(r['cost_usd'] for r in recs):.3f} mean_wall={sum(r['wall_s'] for r in recs)/n:.1f}s")
