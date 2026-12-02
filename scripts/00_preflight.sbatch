#!/bin/bash
#SBATCH -A cis261763-gpu
#SBATCH -p gpu
#SBATCH -J canopy_preflight
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=2
#SBATCH --cpus-per-task=32
#SBATCH --mem=240G
#SBATCH -t 02:30:00
#SBATCH -o logs/%x_%j.out
set -u
source ${CANOPY_PROJ:-$SLURM_SUBMIT_DIR}/env.sh
SUM=$PROJ/preflight/summary.txt
: > $SUM
echo "preflight job $SLURM_JOB_ID on $(hostname) $(date)" | tee -a $SUM
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv | tee -a $SUM
step() { local n=$1; shift; echo; echo "=================== [$n] $(date +%T)"; local t=$SECONDS
  if "$@"; then echo "PASS  $n  ($((SECONDS-t))s)" | tee -a $SUM; else echo "FAIL  $n  ($((SECONDS-t))s)" | tee -a $SUM; fi; }

install_env() {
  [ -x $PROJ/env/venv/bin/python ] || python -m venv $PROJ/env/venv || return 1
  source $PROJ/env/venv/bin/activate
  pip install -q --upgrade pip setuptools wheel || return 1
  pip install -q vllm || return 1
  pip install -q pandas pyarrow networkx scikit-learn scipy sentence-transformers faiss-cpu datasketch matplotlib statsmodels requests huggingface_hub || return 1
  python -c "import vllm, torch, transformers, sentence_transformers, faiss, datasketch, networkx, sklearn, statsmodels, matplotlib, pandas; print('VERSIONS vllm', vllm.__version__, '| torch', torch.__version__, 'cuda', torch.version.cuda, '| gpus', [torch.cuda.get_device_name(i) for i in range(torch.cuda.device_count())], '| transformers', transformers.__version__, '| st', sentence_transformers.__version__, '| pandas', pandas.__version__)" | tee -a $SUM
}
download_models() {
  python - << 'PY'
import os, time
from huggingface_hub import snapshot_download
M = ["Qwen/Qwen2.5-14B-Instruct", "Qwen/Qwen2.5-32B-Instruct", "Qwen/Qwen2.5-7B-Instruct", "Qwen/Qwen2.5-72B-Instruct-AWQ", "microsoft/phi-4",
     "sentence-transformers/all-mpnet-base-v2", "BAAI/bge-base-en-v1.5", "allenai/specter2_base"]
bad = 0
for m in M:
    t = time.time()
    try:
        p = snapshot_download(m, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "*.tiktoken", "tokenizer*", "*.py", "*.jinja"])
        gb = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(p) for f in fs) / 1e9
        print(f"MODEL OK  {m}  {gb:.1f} GB  {time.time()-t:.0f}s", flush=True)
    except Exception as e:
        bad += 1
        print(f"MODEL FAIL {m}: {e}", flush=True)
raise SystemExit(bad)
PY
}
serve_test() {  # model tp gpus tag offset
  local port=$((20000 + SLURM_JOB_ID % 20000 + $5)) log=$PROJ/logs/vllm_preflight_$4_${SLURM_JOB_ID}.log
  CUDA_VISIBLE_DEVICES=$3 HF_HUB_OFFLINE=1 vllm serve $1 --tensor-parallel-size $2 --max-model-len 8192 --gpu-memory-utilization 0.90 \
      --port $port --served-model-name $4 > $log 2>&1 &
  local pid=$! ok=0
  for i in $(seq 1 90); do
    if curl -sf http://localhost:$port/health > /dev/null; then ok=1; break; fi
    kill -0 $pid 2> /dev/null || break
    sleep 10
  done
  if [ $ok = 0 ]; then echo "server $4 did not start"; tail -30 $log; kill $pid 2> /dev/null; wait $pid 2> /dev/null; return 1; fi
  echo "server $4 ready after $((i*10))s"
  python $PROJ/preflight/vllm_test.py http://localhost:$port $4 $4 | tee -a $SUM
  local rc=${PIPESTATUS[0]}
  kill $pid 2> /dev/null; wait $pid 2> /dev/null; sleep 8
  return $rc
}

step install_env install_env
source $PROJ/env/venv/bin/activate
step data_inventory python $PROJ/preflight/inventory.py
step download_models download_models
step vllm_qwen14b serve_test Qwen/Qwen2.5-14B-Instruct 1 0 qwen14b 1
step vllm_phi4 serve_test microsoft/phi-4 1 1 phi4 2
step vllm_qwen32b serve_test Qwen/Qwen2.5-32B-Instruct 2 0,1 qwen32b 3
step vllm_qwen72b_awq serve_test Qwen/Qwen2.5-72B-Instruct-AWQ 2 0,1 qwen72b 4
step blossom_benchmark python $PROJ/preflight/blossom_bench.py 1024 2048 4096
echo; echo "cache size: $(du -sh $PROJ/cache 2> /dev/null | cut -f1)" | tee -a $SUM
grep -E "ELIGIBLE|of which|reviews of eligible" $PROJ/logs/canopy_preflight_${SLURM_JOB_ID}.out >> $SUM
grep -E "^blossom" $PROJ/logs/canopy_preflight_${SLURM_JOB_ID}.out >> $SUM
echo "preflight finished $(date)" | tee -a $SUM
