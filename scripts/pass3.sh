#!/bin/bash
#SBATCH -p short_el9,short
#SBATCH -c 4
#SBATCH --mem=48G
#SBATCH -t 4:00:00
#SBATCH -o /well/immune-rep/users/hql758/Bregs/breg_markers/pass3_%j.log
export PYTHONNOUSERSITE=1 OMP_NUM_THREADS=4
/well/immune-rep/users/hql758/conda/skylake/envs/scvi_cpu/bin/python -I /well/immune-rep/users/hql758/Bregs/breg_markers/pass3_disease.py
