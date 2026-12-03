#!/bin/bash
#SBATCH -p short_el9,short
#SBATCH -c 8
#SBATCH --mem=96G
#SBATCH -t 12:00:00
#SBATCH -o /well/immune-rep/users/hql758/Bregs/breg_markers/pass2_%j.log
export PYTHONNOUSERSITE=1 OMP_NUM_THREADS=8
PY=/well/immune-rep/users/hql758/conda/skylake/envs/scvi_cpu/bin/python
$PY -I /well/immune-rep/users/hql758/Bregs/breg_markers/pass2_stats.py && $PY -I /well/immune-rep/users/hql758/Bregs/breg_markers/pass3_disease.py && $PY -I /well/immune-rep/users/hql758/Bregs/breg_markers/build_site.py
