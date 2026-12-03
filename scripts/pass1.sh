#!/bin/bash
#SBATCH -p short_el9,short
#SBATCH -c 8
#SBATCH --mem=120G
#SBATCH -t 12:00:00
#SBATCH -o /well/immune-rep/users/hql758/Bregs/breg_markers/pass1_%j.log
export PYTHONNOUSERSITE=1 OMP_NUM_THREADS=8
/well/immune-rep/users/bpy338/conda/envs/scbcell/bin/python -I /well/immune-rep/users/hql758/Bregs/breg_markers/pass1_pseudobulk.py
