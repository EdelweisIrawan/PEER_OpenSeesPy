import os, json, pygad
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

from src.unit import *
from src.utils import listNamespace2dict, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from cyclic_loading import run_cyclic_loading_anaylsis, visualize_section_and_component

# root 
root = "Peer"
# id
idx = "COC"

# Read specimen configuration
config = json.load(open(os.path.join(root, 'rectangle.json'), 'r'))
config = listNamespace2dict(config)

config = config[idx]

# args
args = {
    "eleType": 1, # force-based = 1; displacement-based = 2
    "bond_slip": False,
    
    # Concrete model parameters
    "fc": config.materialProperties.concreteStrength,
    "fcc": config.materialProperties.confinedConcrete.fcc,
    "epscc": config.materialProperties.confinedConcrete.epscc,
    "fcu": config.materialProperties.confinedConcrete.fcu,
    "epscu": config.materialProperties.confinedConcrete.epscu,
    
    # Steel model parameters
    "corner_fy": config.materialProperties.longitudinalSteel.corner.yieldStress,
    "intermediate_fy": config.materialProperties.longitudinalSteel.intermediate.yieldStress,
    "b": 0.025, 
    "cR0": 10.0,
    "cR1": 0.95,
    "cR2": 0.15,
    
    # Model setting
    "nDim": 2,
    "nDof": 3,
    "noEle": 1, # Displacement-based element: 1; Force-based element: 4
    "numIntPts": 5, # Displacement-based element: 5; Force-based element: 3
    
}



if __name__ == '__main__':    
    # Create result directory
    result_dir = os.path.join(f"results/CyclicLoading/ID_{config.id}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
        
    # Save args
    args["config"] = Namespace2dict(config)
    args["result_dir"] = result_dir
    with open(os.path.join(result_dir, "args_init.json"), 'w') as f:
        json.dump(args, f, indent=2)
    
    # Change to namespace
    args = dict2Namespace(args)
    
    # Visualize the section and component
    visualize_section_and_component(args, result_dir, config)
    
    
    
    disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    
    # Plot the results
    draw_loop(config, root, result_dir)