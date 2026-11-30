import os, json, argparse
import pandas as pd
from datetime import datetime

from src.unit import *
from src.utils import NumpyEncoder, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from src.cyclic_loading import run_cyclic_loading_anaylsis, visualize_section_and_component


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
        
        
        # Loading protocol schedule (依表3-2；只對 c1s/c1t/c2s/c2t 這組低高橋柱試體有意義，
        # 其餘 PEER 資料庫試體（001, 002... R307, RS307 等）沒有對應的迴圈排程設計，
        # 一律使用預設的單迴圈排程)
        drift_ratios = [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]
        if idx.lower() in ("c2s", "c2t"):
            cycles_per_drift = [15, 10, 10, 7, 7, 5, 5, 3, 2, 2, 2, 2, 2]
        else:
            cycles_per_drift = [1] * len(drift_ratios)

        disp_sim, reac_sim, _, _, status = run_cyclic_loading_anaylsis(
            config, drift_ratios=drift_ratios, cycles_per_drift=cycles_per_drift
        )
        if status == 0:
            print(f"Cyclic Lateral Load Analysis for Specimen {idx} Success!!")
        else:
            print(f"Cyclic Lateral Load Analysis for Specimen {idx} Failed!!")
        
        # Plot the results (只畫模擬結果，draw_loop 已改為不需要 root 參數)
        draw_loop(config, result_dir)
    except Exception as e:
        print(f"Cyclic Lateral Load Analysis for Specimen {idx} Failed!!")
        print(f"Error: {e}")