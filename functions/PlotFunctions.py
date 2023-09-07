import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np



def plotPushover(args, config):
    baseName = args.result_dir
    dispFileName = os.path.join(baseName, 'out', 'Top_Dsp.out')
    reactionFileName = os.path.join(baseName, 'out', 'Reactions.out')
    
    df = pd.read_csv(os.path.join("documentation", "experiment", f"{config.specimen.name}.csv"))
    
    Disp = np.loadtxt(dispFileName, delimiter= ' ')
    Reactions = np.loadtxt(reactionFileName, delimiter= ' ')
    
    x = Disp[:, 1] / config.specimen.length * 100
    shear = -Reactions[:, 1] / 1000
    
    maximum = int(max(config.loadProtocol.Peak))
    
    fig, ax1 = plt.subplots()
    ax2 = ax1.twiny()
    ax1.plot(x, shear, color='tab:blue', label='Simulated', alpha=0.7)
    ax1.plot(df["Drift(%)"], df["Force(KN)"], color='tab:red', label='Experiment', alpha=0.7, linestyle='--')
    ax1.legend()
    ax1.set_ylabel("Shear Force (kN)")
    ax1.set_xlabel("Drift Ratio (%)")
    ax1.set_xticks(np.linspace(-maximum, maximum, int(maximum+1)))
    
    ax2.plot(Disp[:, 1], shear, color='tab:blue', alpha=0.7)
    ax2.plot(df["Disp(mm)"], df["Force(KN)"], color='tab:red', label='Experiment', alpha=0.7, linestyle='--')
    ax2.set_xlabel("Displacement (mm)")
    ax2.set_xticks(np.linspace(-maximum, maximum, int(maximum+1)) * config.specimen.length / 100)
    
    plt.savefig(os.path.join(baseName, 'Pushover.png'))
    
    
    return Disp, Reactions
    

