"""Diagnostics: did the vector retrievers surface the gold chunks? (results/diagnostics.md)"""
import json, re, glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
import pickle
data = pickle.load(open(f"{ROOT}/data/snapshots.pkl", "rb"))
QS = {q["id"]: q for q in json.load(open(f"{ROOT}/data/questions.json"))}
ART = re.compile(r"第[〇一二三四五六七八九十百千]+条(?:の[〇一二三四五六七八九十百千]+)*")
L = ["# 診断（自動生成: src/diagnose.py）", "", "rag_diff の top10 に、正解に必要な差分チャンク（その条の全イベント／該当リビジョン）がどれだけ入ったか。", "",
     "| qid | type | 必要チャンク数 | top10に入った数 | 結果 |", "|---|---|---|---|---|"]
tot = hit_all = 0
for f in sorted(glob.glob(f"{ROOT}/results/runs/rag_diff/*.json")):
    r = json.load(open(f)); q = QS[r["qid"]]
    law = q["law"]; revs = data[law]
    m = ART.search(q["question"].replace(law, "", 1))
    art = m.group(0) if m else None
    if q["type"] == "articles_changed_by":
        need = {f"D{q['rev_idx']}:{k}" for k in q["gt"]}
    elif art:
        gt_dates = set(q["gt"]) if isinstance(q["gt"], list) else None
        need = set()
        for i in range(1, len(revs)):
            a, b = revs[i-1]["articles"].get(art), revs[i]["articles"].get(art)
            if a != b:
                if q["type"] in ("change_dates", "change_count", "last_amending_law") or revs[i]["enforced"] == q["gt"]:
                    need.add(f"D{i}:{art}")
        if q["type"] in ("change_dates", "change_count"):  # window: restrict to events after baseline
            from make_questions import WINDOW_START
            need = {n for n in need if int(n[1:].split(":")[0]) > WINDOW_START[law]}
        if q["type"] == "last_amending_law":
            need = {max(need, key=lambda n: int(n[1:].split(":")[0]))} if need else need
        if q["type"] in ("phrase_introduced", "article_added"):
            need = {n for n in need if revs[int(n[1:].split(":")[0])]["enforced"] == q["gt"]}
    else:
        continue
    got = len(need & set(r["retrieved"]))
    tot += 1; hit_all += got == len(need)
    L.append(f"| {r['qid']} | {q['type']} | {len(need)} | {got} | {'○' if r['correct'] else '×'} |")
L += ["", f"必要チャンクを全て取得できた設問: {hit_all}/{tot}"]
open(f"{ROOT}/results/diagnostics.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
