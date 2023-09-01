import os
import openseespy.opensees as op
import numpy as np
import opsvis as opsv
import matplotlib.pyplot as plt

import functions.ModelFunctions as mf
import functions.AnalysisFunctions as af
import functions.RecorderFunctions as rf
import functions.PlotFunctions as pf

# =============================================================================
# Define Variables
# =============================================================================
specimen_name = "C315"
with_constraint = False
exp_name = "with_constraint" if with_constraint else "without_constraint"
length = int(specimen_name[1]) * 500. 
n = 4

loadProtocol = np.array([0.25, 0.375, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0]) * 0.01 * length
Nrepeat      = np.array([3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 3])


# =============================================================================
# Disp control with force
# =============================================================================

for specimen_name in ["C315", "C330", "C615", "C1015"]:
    op.wipe()

    # Build Model
    fib_sec = mf.getSections(specimen = specimen_name, with_constraint=with_constraint)
    mf.buildModel(length = length, n = n)

    # Run Analysis
    rf.getPushoverRecorders(SpecimenName = specimen_name, ExpName = exp_name, n = n)
    # visualize the section
    matcolor = ['r', 'gold', 'lightgrey']
    opsv.plot_fiber_section(fib_sec, matcolor=matcolor)
    plt.axis('equal')
    plt.savefig(os.path.join('outputs', specimen_name, exp_name, 'section.png'))

    # af.PushoverDcF(0.1)
    af.CyclicAnalysisDcL(loadProtocol = loadProtocol, Nrepeat = Nrepeat, n = n, dx=0.0001)
    op.wipe()

    # Plot Analysis
    u, F = pf.plotPushover(SpecimenName = specimen_name, ExpName = exp_name, length = length)
    print("End")