#!/bin/bash
# CANOPY progress (safe to run on the login node: it only reads small files).
PROJ=${CANOPY_PROJ:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}
cd $PROJ
echo "== queue"; squeue -u $USER -o "%.10i %.14j %.3t %.10M %.10l %R"
echo "== stages"; [ -f state/stage_status.json ] && grep -o '"s[0-9][0-9]_[a-z]*": {"state": "[a-z]*"' state/stage_status.json | sed 's/": {"state": "/  /; s/"//g'
echo "== last checkpoint"; cat state/heartbeat.json 2>/dev/null | head -20
echo "== LLM calls saved"; for f in state/llm_cache/*.jsonl; do [ -f "$f" ] && printf "  %-22s %s\n" $(basename $f .jsonl) $(wc -l < $f); done
echo "== chain"; cat state/chain.json state/chain_v2.json 2>/dev/null | tr -d "\n "; echo
L=$(ls -t logs/canopy_*.out logs/iclrall_run_*.out 2>/dev/null | head -1); echo "== last lines of $L"; [ -n "$L" ] && tail -25 $L
