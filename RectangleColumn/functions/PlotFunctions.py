import os
import matplotlib.pyplot as plt
import numpy as np



def plotPushover(SpecimenName, ExpName, length):
    
    baseName = os.path.join('outputs', SpecimenName, ExpName)
    dispFileName = os.path.join(baseName, 'Top_Dsp.out')
    reactionFileName = os.path.join(baseName, 'Reactions.out')
    
    Disp = np.loadtxt(dispFileName, delimiter= ' ')
    Reactions = np.loadtxt(reactionFileName, delimiter= ' ')
    
    x = Disp[:, 1] / length * 100
    shear = -Reactions[:, 1] / 1000
    
    
    fig, ax = plt.subplots()
    plt.plot(x, shear)
    plt.ylabel("Shear Force (kN)")
    plt.xlabel("Drift Ratio (%)")
    plt.savefig(os.path.join(baseName, 'Pushover.png'))
    
    
    return Disp, Reactions
    

