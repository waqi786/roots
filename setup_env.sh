#!/bin/bash
# CANOPY one-time setup: creates env/venv inside the project and installs every dependency.
# Usage (from the project root, on a GPU node or any machine with CUDA for vLLM):  bash setup_env.sh
set -e
source "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/env.sh"
[ -x $PROJ/env/venv/bin/python ] || python -m venv $PROJ/env/venv
source $PROJ/env/venv/bin/activate
pip install -q --upgrade pip setuptools wheel
pip install -q -r $PROJ/requirements.txt
python -c "import vllm, torch, sentence_transformers, faiss, networkx, sklearn, statsmodels; print('CANOPY environment ready: vllm', vllm.__version__, '| torch', torch.__version__, '| cuda', torch.version.cuda)"
