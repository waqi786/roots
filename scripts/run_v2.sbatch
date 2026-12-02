#!/bin/bash
#SBATCH -A cis261763-gpu          # your Slurm allocation (change for your cluster)
#SBATCH -p gpu
#SBATCH -J canopy_v2
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=4
#SBATCH --cpus-per-task=64
#SBATCH --mem=400G
#SBATCH -t 10:00:00
#SBATCH --signal=B:USR1@900
#SBATCH -o logs/%x_%j.out          # relative to the folder you submit from (the project root)
# CANOPY update run (v2): fixes + new analyses + figures, report, atlas and the repository release, after run_all.
# One job runs every listed stage. 15 minutes before the time limit Slurm sends USR1: the pipeline saves and stops, and this
# script queues a continuation job that starts only after this one has ended (afterany). Finished stages and every LLM
# call are on disk, so the continuation resumes exactly where this job stopped. Guards: at most 2 resubmissions and a
# cap on the total GPU hours of the whole chain.
set -u
PROJ=${CANOPY_PROJ:-$SLURM_SUBMIT_DIR}   # submit from the project root: cd <canopy> && sbatch scripts/...
source $PROJ/env.sh
CHAIN=$PROJ/state/chain_v2.json
SCRIPT=$PROJ/scripts/run_v2.sbatch
WALL_H=10; GPUS=4; CAP_SU=90; MAX_RESUB=2
export CANOPY_RUN_TAG=v2   # stages finished in this run are not repeated by a continuation job
STAGES="s14_fixes s09_analysis s15_insights s10_figures s11_viewer s12_report s13_atlas s16_export"
mkdir -p $PROJ/state $PROJ/logs
echo "==== job $SLURM_JOB_ID on $(hostname) started $(date)"
nvidia-smi --query-gpu=index,name,memory.total --format=csv
echo "CPUs: $SLURM_CPUS_PER_TASK"

chain() {  # chain.json bookkeeping: start | end <rc> | decide | add <jobid>
python - "$@" << 'PY'
import json, os, sys, time
p = os.environ["CHAIN"]; jid = os.environ["SLURM_JOB_ID"]
c = json.load(open(p)) if os.path.exists(p) else {"jobs": [], "pending": None}
cmd = sys.argv[1]
if cmd == "start":
    if not any(j["id"] == jid for j in c["jobs"]):
        c["jobs"].append({"id": jid, "start": time.time(), "end": None, "rc": None})
    c["pending"] = None
elif cmd == "end":
    for j in c["jobs"]:
        if j["id"] == jid:
            j["end"] = time.time(); j["rc"] = int(sys.argv[2])
elif cmd == "add":
    c["pending"] = sys.argv[2]
elif cmd == "decide":
    wall, gpus, cap, mx = float(os.environ["WALL_H"]), float(os.environ["GPUS"]), float(os.environ["CAP_SU"]), int(os.environ["MAX_RESUB"])
    used = 0.0
    for j in c["jobs"]:
        used += ((j["end"] - j["start"]) / 3600 if j["end"] else wall) * gpus   # current job counted at its full time limit
    nres = len(c["jobs"]) - 1
    ok = nres < mx and used + wall * gpus <= cap
    print("yes" if ok else "no", f"(resubmissions so far {nres}/{mx}, GPU hours of the chain {used:.0f}, cap {cap:.0f})")
    sys.exit(0)
json.dump(c, open(p, "w"), indent=1)
PY
}
export CHAIN WALL_H GPUS CAP_SU MAX_RESUB
chain start

echo "==== checking the code"
python -m py_compile $PROJ/src/*.py || { echo "code check failed, nothing started"; chain end 2; exit 2; }

RESUBMITTED=""
on_usr1() {
  echo "==== $(date): time limit in 15 minutes -> saving and stopping"
  d=$(chain decide)
  echo "resubmission decision: $d"
  if [[ $d == yes* ]]; then
    RESUBMITTED=$(sbatch --parsable --dependency=afterany:$SLURM_JOB_ID $SCRIPT)
    chain add $RESUBMITTED
    echo "continuation job $RESUBMITTED queued (starts after this job ends)"
  else
    echo "no resubmission (guard). Run: sbatch $SCRIPT to continue later."
  fi
  kill -USR1 $PID 2>/dev/null
}
trap on_usr1 USR1

python -u $PROJ/src/pipeline.py --force $STAGES &
PID=$!
wait $PID; RC=$?
while kill -0 $PID 2>/dev/null; do wait $PID; RC=$?; done
chain end $RC
echo "==== pipeline exit code $RC at $(date)"
if [[ $RC == 0 && -n "$RESUBMITTED" ]]; then
  scancel $RESUBMITTED && echo "everything finished: cancelled the queued continuation $RESUBMITTED"
fi
cat $PROJ/state/stage_status.json 2>/dev/null | python -c "import json,sys; d=json.load(sys.stdin); [print(f'  {k:14s} {v.get(\"state\")}') for k,v in d.items()]"
[[ $RC == 0 ]] && echo "==== CANOPY v2 DONE. Release: $PROJ/outputs/canopy_results_for_repo.zip  Report: $PROJ/outputs/report/report.html  Viewer: $PROJ/outputs/viewer/index.html"
exit 0
