import os, json
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime

from src.unit import *
from src.utils import listNamespace2dict, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from cyclic_loading import run_cyclic_loading_anaylsis, visualize_section_and_component
from tqdm import tqdm



if __name__ == '__main__':    
    
    # root 
    root = "Peer"
    # id
    idx = "002"

    # Read specimen configuration
    label = pd.read_csv("./Peer/rectangular_w_mander.csv")
    progress = pd.read_excel("./Progress.xlsx")

    
    if os.path.exists("./error.log"):
        os.remove("./error.log")

    for idx in progress[progress["Finished"]==True]["Specimen"].values:
        print("==========================================================================================")
        print(f"Start Cyclic Lateral Load Analysis for Specimen {idx}...")
        try:
            try:
                idx = f"{int(idx):03d}"
            except:
                idx = idx
            
            
            config = label[label["id"] == idx].iloc[0]

            # args
            args = {
                "eleType": 2, # force-based = 1; displacement-based = 2
                
                # Concrete model parameters
                "fc": config.concreteStrength,
                "fcc": config.fcc,
                "epscc": config.epscc,
                "fcu": config.fcu,
                "epscu": config.epscu,
                
                # Steel model parameters
                "corner_fy": config.longitudinal_corner_yield,
                "intermediate_fy": config.longitudinal_intermediate_yield,
                "b": 0.025, 
                "cR0": 18.0,
                "cR1": 0.925,
                "cR2": 0.15,
                
                # Model setting
                "nDim": 2,
                "nDof": 3,
            }

            if args["eleType"] == 1:
                args["noEle"] = 1
                args["numIntPts"] = 5
            else:
                args["noEle"] = 4
                args["numIntPts"] = 3
            
            # Create result directory
            result_dir = os.path.join(f"results/CyclicLoading/{idx}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
            
            if not os.path.exists(result_dir):
                os.makedirs(result_dir)
                
            # Save args
            args["config"] = config.to_json(orient="index")
            args["result_dir"] = result_dir
            with open(os.path.join(result_dir, "args_init.json"), 'w') as f:
                json.dump(args, f, indent=2)
            
            # Change to namespace
            args = dict2Namespace(args)
            
            # Visualize the section and component
            visualize_section_and_component(args, result_dir, config)
            
            
            
            disp_sim, reac_sim, disp_gt, reac_gt, status= run_cyclic_loading_anaylsis(args, config)
            if status == 0:
                print(f"Cyclic Lateral Load Analysis for Specimen {idx} Success!!")
            else:
                print(f"Cyclic Lateral Load Analysis for Specimen {idx} Failed!!")
            
            # Plot the results
            draw_loop(config, root, result_dir)
        except:
            pass