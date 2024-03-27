#!/bin/bash
#PBS -l select=1:ncpus=4:gpu_id=7
#PBS -l place=shared
#PBS -o out.out				
#PBS -e err.out		
#PBS -N opensees

cd ~/OpenSees 				

source ~/.bashrc			
conda activate opensees	

module load cuda-12.4

python3 analysis.py 2>&1 | tee log.txt
