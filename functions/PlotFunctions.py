import os
import matplotlib.pyplot as plt
import numpy as np



def plotPushover(args, config):
    baseName = args.result_dir
    dispFileName = os.path.join(baseName, 'out', 'Top_Dsp.out')
    reactionFileName = os.path.join(baseName, 'out', 'Reactions.out')
    
    Disp = np.loadtxt(dispFileName, delimiter= ' ')
    Reactions = np.loadtxt(reactionFileName, delimiter= ' ')
    
    x = Disp[:, 1] / config.specimen.length * 100
    shear = -Reactions[:, 1] / 1000
    
    maximum = int(max(config.loadProtocol.Peak))
    
    fig, ax1 = plt.subplots()
    ax2 = ax1.twiny()
    ax1.plot(x, shear)
    ax1.set_ylabel("Shear Force (kN)")
    ax1.set_xlabel("Drift Ratio (%)")
    ax1.set_xticks(np.linspace(-maximum, maximum, int(maximum+1)))
    
    ax2.plot(Disp[:, 1], shear)
    ax2.set_xlabel("Displacement (mm)")
    ax2.set_xticks(np.linspace(-maximum, maximum, int(maximum+1)) * config.specimen.length / 100)
    
    plt.savefig(os.path.join(baseName, 'Pushover.png'))
    
    
    return Disp, Reactions
    

