"""Aggregate results/runs -> results/summary.md"""
import json, glob, os, collections
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
recs = [json.load(open(f)) for f in glob.glob(f"{ROOT}/results/runs/*/*.json")]
pipes = ["llm_only", "rag_snap_naive", "rag_snap_versions", "rag_diff", "pi_snap", "pi_diff"]
by = collections.defaultdict(list)
for r in recs:
    by[r["pipeline"]].append(r)
L = ["# 集計（自動生成: src/report.py）", "", "| pipeline | 正解/問 | 平均F1 | LLM呼び出し/問 | 入力tok/問 | $/問(list価格) | 合計$ | 平均wall秒/問 |", "|---|---|---|---|---|---|---|---|"]
for p in pipes:
    rs = by.get(p, [])
    if not rs:
        continue
    n = len(rs)
    L.append(f"| {p} | {sum(r['correct'] for r in rs)}/{n} | {sum(r['f1'] for r in rs)/n:.2f} | {sum(r['n_calls'] for r in rs)/n:.1f} | {sum(r['tokens_in'] for r in rs)/n:,.0f} | {sum(r['cost_usd'] for r in rs)/n:.4f} | {sum(r['cost_usd'] for r in rs):.2f} | {sum(r['wall_s'] for r in rs)/n:.0f} |")
types = sorted({r["type"] for r in recs})
L += ["", "## 設問タイプ別 正解数", "", "| type (n) | " + " | ".join(p for p in pipes if p in by) + " |", "|---|" + "---|" * len([p for p in pipes if p in by])]
for t in types:
    n = len([r for r in by[pipes[0]] if r["type"] == t]) if by.get(pipes[0]) else 0
    cells = [f"{sum(r['correct'] for r in by[p] if r['type']==t)}" for p in pipes if p in by]
    L.append(f"| {t} ({n}) | " + " | ".join(cells) + " |")
laws = sorted({r["law"] for r in recs})
L += ["", "## 法令別 正解数", "", "| law | " + " | ".join(p for p in pipes if p in by) + " |", "|---|" + "---|" * len([p for p in pipes if p in by])]
for lw in laws:
    cells = [f"{sum(r['correct'] for r in by[p] if r['law']==lw)}/{len([r for r in by[p] if r['law']==lw])}" for p in pipes if p in by]
    L.append(f"| {lw} | " + " | ".join(cells) + " |")
L += ["", "## 設問ごと（○=正解）", "", "| qid | type | " + " | ".join(p for p in pipes if p in by) + " |", "|---|---|" + "---|" * len([p for p in pipes if p in by])]
for q in sorted({r["qid"] for r in recs}):
    row = {r["pipeline"]: r for r in recs if r["qid"] == q}
    ty = next(iter(row.values()))["type"]
    L.append(f"| {q} | {ty} | " + " | ".join(("○" if row[p]["correct"] else "×") if p in row else "-" for p in pipes if p in by) + " |")
open(f"{ROOT}/results/summary.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
