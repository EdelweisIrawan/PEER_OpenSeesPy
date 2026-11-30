import os, json, argparse
import pandas as pd
from datetime import datetime

from src.unit import *
from src.utils import NumpyEncoder, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from src.cyclic_loading_patched import run_cyclic_loading_anaylsis, visualize_section_and_component


def parse_args():
    parser = argparse.ArgumentParser(description="Run Cyclic Lateral Load Analysis")
    parser.add_argument('--id', type=str, required=True, help='Specimen ID')
    return parser.parse_args()


if __name__ == '__main__':    
    
    # root 
    idx = parse_args().id

    # Read specimen configuration
    label = pd.read_csv("./Peer/rectangular_w_mander.csv")
    
    print("==========================================================================================")
    print(f"Start Cyclic Lateral Load Analysis for Specimen {idx}...")
    try:
        try:
            idx = f"{int(idx):03d}"
        except:
            idx = idx
        
        
        config = label[label["id"] == idx].iloc[0]

        # Create result directory
        result_dir = os.path.join(f"results/CyclicLoading/{idx}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
        
        if not os.path.exists(result_dir):
            os.makedirs(result_dir)
            
        # ----- Determine aspect ratio to adjust model settings -----
        aspect_ratio = config["lMeasured"] / max(config["width"], config["depth"])
        is_slender = aspect_ratio > 6.0
        
        if is_slender:
            print(f"  High aspect ratio detected: {aspect_ratio:.1f} -> Using enhanced discretization")

        # args
        args = {
            "eleType": 1, # force-based = 1; displacement-based = 2
            
            # Steel model shape parameters
            "b": 0.025, 
            "cR0": 18.0,
            "cR1": 0.925,
            "cR2": 0.15,
            
            # Model setting
            "nDim": 2,
            "nDof": 3,

            "result_dir": result_dir,
        }

        if args["eleType"] == 1:
            if is_slender:
                # For slender columns: more elements + more integration points
                args["noEle"] = 4
                args["numIntPts"] = 5
            else:
                args["noEle"] = 1
                args["numIntPts"] = 5
        else:
            args["noEle"] = 4
            args["numIntPts"] = 3


        # Add args to config
        for k, v in args.items():
            config[k] = v
        
        # Save config
        json.dump(Namespace2dict(dict2Namespace(config)), open(f'{result_dir}/args.json', 'w'), indent=2, cls=NumpyEncoder)
        
        # Visualize the section and component
        visualize_section_and_component(result_dir, config)
        
        
        
        disp_sim, reac_sim, disp_gt, reac_gt, status = run_cyclic_loading_anaylsis(config)
        if status == 0:
            print(f"Cyclic Lateral Load Analysis for Specimen {idx} Success!!")
        else:
            print(f"Cyclic Lateral Load Analysis for Specimen {idx} Failed!!")
        
        # Plot the results
        draw_loop(config, "./Peer", result_dir)
    except Exception as e:
        print(f"Cyclic Lateral Load Analysis for Specimen {idx} Failed!!")
        print(f"Error: {e}")