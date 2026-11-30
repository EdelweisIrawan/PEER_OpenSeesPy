import pandas as pd
import numpy as np 
import os, shutil

from matplotlib import pyplot as plt

def draw_loop(config, root, result_dir):
    # plt.style.use('dark_background')
    L = config.lMeasured

    simulated_disp = pd.read_table(f"{result_dir}/DispDOF1_c1.out", sep=" ", names=["Time", "x", "y", "z"])
    simulated_reac = pd.read_table(f"{result_dir}/ReacDOF1_c1.out", sep=" ", names=["Time", "x", "y", "z"])
    fig, ax1 = plt.subplots()
    ax2 = ax1.twiny()

    ax1.plot(simulated_disp["x"], -simulated_reac["x"]/1000, color='tab:red', linestyle='--', label=f'Simulated', alpha=0.7)
    ax1.legend()
    ax1.set_ylabel("Base Shear Force (kN)")
    ax1.set_xlabel("Displacement (mm)")

    ax2.plot(simulated_disp["x"]/L*100, -simulated_reac["x"]/1000, color='tab:red', linestyle='--', label=f'Simulated', alpha=0.7)
    ax2.set_xlabel("Drift Ratio (%)")

    ax1.set_title(f"Specimen {config.id}")
    plt.savefig(f"{result_dir}/shear_disp.png", bbox_inches="tight")
    plt.close("all")