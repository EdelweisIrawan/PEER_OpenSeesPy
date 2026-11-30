#!/bin/bash
#PBS -l select=1:ncpus=1:gpu_id=7
#PBS -l place=shared
#PBS -o output2604128_rs307.txt				
#PBS -e error260428_rs307.txt				
#PBS -N eval
cd ~/PEER_OpenSeesPy										

source ~/.bashrc											
conda activate opensees	

module load cuda-12.4										
python run_analysis.py --id c1t
