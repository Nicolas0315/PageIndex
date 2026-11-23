#!/bin/bash
# reproduce: ./run_all.sh   (needs .venv from PLAN.md; LLM_MODEL env optional, default haiku)
cd "$(dirname "$0")"
export SCRATCH=$PWD/logs/scratch; mkdir -p $SCRATCH logs
for p in llm_only rag_diff rag_snap_versions rag_snap_naive pi_diff pi_snap; do
  .venv/bin/python src/run.py $p --workers 4 2>&1 | tee logs/run_$p.log
done
