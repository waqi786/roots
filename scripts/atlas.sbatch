#!/bin/bash
#SBATCH -A cis261763-gpu
#SBATCH -p gpu
#SBATCH -J canopy_atlas
#SBATCH --nodes=1
#SBATCH --ntasks=1
#SBATCH --gpus-per-node=1
#SBATCH --cpus-per-task=16
#SBATCH --mem=120G
#SBATCH -t 01:30:00
#SBATCH -o logs/%x_%j.out
# Builds the full interactive atlas viewer (outputs/viewer/index.html) from the finished run. No model servers needed.
set -u
source ${CANOPY_PROJ:-$SLURM_SUBMIT_DIR}/env.sh
echo "==== atlas job $SLURM_JOB_ID on $(hostname) $(date)"
python -m py_compile $PROJ/src/s13_atlas.py || exit 2
python -u $PROJ/src/pipeline.py --force s13_atlas s16_export
echo "==== done $(date)"
ls -la $PROJ/outputs/viewer
