import os
import json
import shutil
import openseespy.opensees as op
import numpy as np
import opsvis as opsv
import matplotlib.pyplot as plt
import argparse
from datetime import datetime

from functions.ModelFunction import getSections, buildModel
from functions.RecorderFunctions import getPushoverRecorders
from functions.AnalysisFunctions import CyclicAnalysisDcL
from functions.PlotFunctions import plotPushover

from utils import load_config, save_fn

if __name__ == "__main__":
    # parser
    parser = argparse.ArgumentParser(prog='Cyclic Loading Analysis', description='Analyze the cyclic behaviour of the RC column.')
    parser.add_argument('--config', type=str, default="C307_without_constraint_concrete01", help='Configuration name.')
    parser.add_argument('--result_dir', type=str, default="./results", help='Path of the result directory.')
    args = parser.parse_args()

    

    # load config    
    config = load_config(args.config)
    
        
    # Define save directory
    result_dir = os.path.join(args.result_dir, datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    args.result_dir = result_dir
    save_fn(args, result_dir, config)
    
    op.wipe()
    
    # Define model with config
    fib_sec = buildModel(config)
    # visualize the section
    matcolor = ['r', 'gold', 'lightgrey']
    opsv.plot_fiber_section(fib_sec, matcolor=matcolor)
    plt.axis('equal')
    plt.savefig(os.path.join(result_dir, 'section.png'))
    
    # Set recorders
    getPushoverRecorders(args, config)
    
    # Run analysis
    CyclicAnalysisDcL(config)
    op.wipe()
    
    # Plot results
    u, F = plotPushover(args, config)