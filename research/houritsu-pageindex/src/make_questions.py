"""Build the question set + ground truth mechanically from git-derived snapshots (data/snapshots.pkl)."""
import pickle, re, json, random
data = pickle.load(open("data/snapshots.pkl", "rb"))
# rev idx of baseline: the 2022-04-01 digital-reform commit renumbers 個情法 articles, so earlier keys are incomparable
WINDOW_START = {"個人情報保護法": 10, "不正競争防止法": 0, "公益通報者保護法": 0}
random.seed(20261123)


def events(law):
    revs, s = data[law], WINDOW_START[law]
    ev = {}
    for i in range(s + 1, len(revs)):
        a, b = revs[i - 1]["articles"], revs[i]["articles"]
        for k in set(a) | set(b):
            if k in a and k in b:
                if a[k] != b[k]:
                    ev.setdefault(k, []).append((i, "changed"))
            elif k in b:
                ev.setdefault(k, []).append((i, "added"))
            else:
                ev.setdefault(k, []).append((i, "removed"))
    return ev


def clauses(t):
    return [c.strip() for c in re.split(r"[、。\n]", t) if c.strip()]


def new_phrase(law, k, i):
    revs, s = data[law], WINDOW_START[law]
    cur = revs[i]["articles"][k][1]
    prev = revs[i - 1]["articles"].get(k, ("", ""))[1]
    final = revs[-1]["articles"].get(k, ("", ""))[1]
    older = " ".join(revs[j]["articles"].get(k, ("", ""))[1] for j in range(s, i))
    for c in clauses(cur):
        if 8 <= len(c) <= 40 and c not in older and c not in prev and c in final and cur.count(c) == 1 and "　" not in c:
            return c
    return None


def build():
    qs = []

    def add(law, typ, q, gt, schema, **meta):
        qs.append(dict(id=f"Q{len(qs)+1:02d}", law=law, type=typ, question=q, gt=gt, schema=schema, **meta))

    for law in data:
        revs, s = data[law], WINDOW_START[law]
        ev = events(law)
        win = "" if s == 0 else f"（{revs[s]['enforced']}施行の改正（{revs[s]['amend_num']}）後の条文番号で考える。それ以前の条番号は使わない）"
        chg = {k: [i for i, t in v if t == "changed"] for k, v in ev.items()}
        multi = sorted([k for k, v in chg.items() if len(v) >= 2])
        added = sorted([k for k, v in ev.items() if any(t == "added" for _, t in v)])
        by_rev = {}
        for k, v in ev.items():
            for i, t in v:
                by_rev.setdefault(i, []).append(k)
        cands = sorted(k for k in chg if len(chg[k]) >= 1)
        # A: dates of changes
        for k in multi[:2]:
            dates = [revs[i]["enforced"] for i in chg[k]]
            if len(set(dates)) == len(dates):
                add(law, "change_dates", f"{law}{k}の条文は、いつの施行日の改正で変更されたか。すべて挙げよ。{win}",
                    sorted(dates), '{"dates": ["YYYY-MM-DD", ...]}')
        # B: count
        kb = random.choice(multi if multi else cands)
        add(law, "change_count", f"{law}{kb}の条文は、当該期間に改正により何回変更されたか（回数のみ）。{win}", len(chg[kb]), '{"count": <int>}')
        # C: last amending law
        kc = random.choice([k for k in cands if k != kb] or cands)
        last = revs[chg[kc][-1]]
        add(law, "last_amending_law", f"{law}{kc}の条文を最後に変更した改正法令の法令番号（例: 令和五年法律第四十七号）は何か。{win}",
            last["amend_num"], '{"law_num": "<法令番号>"}')
        # D: which articles changed by a given amendment
        for i in sorted(by_rev):
            if i > s and 1 <= len(by_rev[i]) <= 6 and not any(q["type"] == "articles_changed_by" and q["law"] == law for q in qs):
                add(law, "articles_changed_by",
                    f"{law}の本則のうち、{revs[i]['enforced']}施行・{revs[i]['amend_num']}による改正で内容が変わった条（新設・削除を含む）をすべて挙げよ。{win}",
                    sorted(by_rev[i]), '{"articles": ["第○条", ...]}', rev_idx=i)
        # E: phrase introduced
        quota = 2 if law != "公益通報者保護法" else 1
        n = 0
        for k in sorted(chg):
            for i in chg[k]:
                p = new_phrase(law, k, i)
                if p and n < quota:
                    add(law, "phrase_introduced", f"{law}{k}に現在含まれる「{p}」という文言が条文に入ったのは、いつの施行日の改正か。{win}",
                        revs[i]["enforced"], '{"date": "YYYY-MM-DD"}', phrase=p, article=k)
                    n += 1
                    break
            if n >= quota:
                break
        # F: article added
        if added:
            ka = added[0]
            i = [i for i, t in ev[ka] if t == "added"][0]
            add(law, "article_added", f"{law}{ka}の規定はいつの施行日の改正で（本則に）新設されたか。{win}", revs[i]["enforced"], '{"date": "YYYY-MM-DD"}')
    return qs


if __name__ == "__main__":
    qs = build()
    json.dump(qs, open("data/questions.json", "w"), ensure_ascii=False, indent=1)
    for q in qs:
        print(q["id"], q["type"], q["gt"], "|", q["question"][:120])
    print(len(qs))
