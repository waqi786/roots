# CANOPY environment: every cache and temporary file stays inside the project folder.
# PROJ is the folder that contains this file, so the repository works wherever it is cloned.
export PROJ="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export HF_HOME=$PROJ/cache/huggingface
export HF_HUB_CACHE=$PROJ/cache/huggingface/hub
export SENTENCE_TRANSFORMERS_HOME=$PROJ/cache/sentence_transformers
export PIP_CACHE_DIR=$PROJ/cache/pip
export TMPDIR=$PROJ/cache/tmp
export XDG_CACHE_HOME=$PROJ/cache/xdg
export VLLM_CACHE_ROOT=$PROJ/cache/vllm
export TRITON_CACHE_DIR=$PROJ/cache/triton
export TORCHINDUCTOR_CACHE_DIR=$PROJ/cache/inductor
export TORCH_HOME=$PROJ/cache/torch
export MPLCONFIGDIR=$PROJ/cache/mpl
export NUMBA_CACHE_DIR=$PROJ/cache/numba
export PYTHONNOUSERSITE=1
export TOKENIZERS_PARALLELISM=false
export VLLM_NO_USAGE_STATS=1
export DO_NOT_TRACK=1
mkdir -p $TMPDIR $MPLCONFIGDIR 2>/dev/null
# on Anvil a module provides Python 3.11; elsewhere any Python 3.10+ works
module load anaconda/2024.02-py311 > /dev/null 2>&1 || true
[ -f $PROJ/env/venv/bin/activate ] && source $PROJ/env/venv/bin/activate
cd $PROJ
