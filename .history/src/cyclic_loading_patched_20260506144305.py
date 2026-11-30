import os
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from tqdm import tqdm

from src.element import defineNodes, defineElements
from src.material import defineConcrete, defineSteel
from src.section import defineSection, defineShearSection

from src.unit import *

# Import patches and lines from matplotlib
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D


def try_algorithms(numSteps=1):
    """
    Try multiple algorithms with increasing robustness.
    Returns status (0 = success).
    """
    # Strategy 1: NewtonLineSearch (default)
    op.algorithm('NewtonLineSearch')
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    # Strategy 2: Newton with initial tangent
    op.algorithm('Newton', '-initial')
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    # Strategy 3: ModifiedNewton
    op.algorithm('ModifiedNewton')
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    # Strategy 4: Broyden
    op.algorithm('Broyden', 50)
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    # Strategy 5: BFGS
    op.algorithm('BFGS')
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    # Strategy 6: KrylovNewton
    op.algorithm('KrylovNewton')
    status = op.analyze(numSteps)
    if status == 0:
        return 0

    return -1


def analyze_one_step_adaptive(nodeTags, dofLatLoad, dt_target, max_subdivisions=5):
    """
    Attempt to analyze one displacement increment dt_target.
    If it fails, subdivide into smaller steps and retry with multiple algorithms.
    max_subdivisions: how many times we can halve the step (2^max_subdivisions sub-steps max).
    """
    # First try with the original step
    op.integrator('DisplacementControl', nodeTags[-1], dofLatLoad, dt_target)
    op.analysis('Static')
    status = try_algorithms(numSteps=1)
    if status == 0:
        return 0

    # If failed, try subdividing
    for power in range(1, max_subdivisions + 1):
        n_sub = 2 ** power
        dt_sub = dt_target / n_sub
        success = True
        for j in range(n_sub):
            op.integrator('DisplacementControl', nodeTags[-1], dofLatLoad, dt_sub)
            op.analysis('Static')

            # Try with relaxed tolerance first
            op.test('NormDispIncr', 1.0e-8, 100)
            status = try_algorithms(numSteps=1)

            if status != 0:
                # Try even more relaxed tolerance
                op.test('NormDispIncr', 1.0e-6, 200)
                status = try_algorithms(numSteps=1)

            # Restore default tolerance for next attempt
            op.test('NormDispIncr', 1.0e-10, 50)

            if status != 0:
                success = False
                break

        if success:
            return 0

    return -1


def run_cyclic_loading_anaylsis(config):        
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', config.nDim, '-ndf', config.nDof)

    # Define the nodes and elements
    eleTag, nodeTags = defineNodes(config.lMeasured, config.noEle, config.nDim)
    
    # Transformation
    geomTransfTag = 1
    op.geomTransf('Corotational', geomTransfTag)
    
    # Define the materials
    defineConcrete(config)
    defineSteel(config) 

    # Define the sections
    fibSec = defineSection(config)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Deinfe Element and integration
    defineElements(config.noEle, config.eleType, eleTag, nodeTags, config.numIntPts)
    
    # Define the boundary conditions
    op.fix(nodeTags[0], 1, 1, 1)
    
    # Define the gravity load analysis
    tsTag = 1
    patternTag = 1
    op.timeSeries('Linear', tsTag)
    op.pattern('Plain', patternTag, tsTag)
    op.load(nodeTags[-1], 0.0, -config.axialLoad*1000.0, 0.0)

    op.constraints('Plain')
    op.numberer('Plain')
    op.system('BandGeneral')
    op.test('NormDispIncr', 1.0e-5, 10)

    op.algorithm('Newton')
    
    # Run the gravity load analysis
    numSteps = 10
    dt = 1 / numSteps
    op.integrator('LoadControl', dt)
    op.analysis('Static')

    ok = op.analyze(numSteps)
    if ok == 0:
        print("Gravity Analysis Successful!!")
    else:
        print("Gravity Analysis Failed!!")
    
    op.loadConst('-time', 0.0) # hold gravity constant and restart time
    
    # Define the recorders
    op.recorder('Node', '-file', f'{config.result_dir}/ReacDOF1_c1.out', '-time', '-node', nodeTags[0], '-dof', 1, 2, 3, 'reaction')
    op.recorder('Node', '-file', f'{config.result_dir}/DispDOF1_c1.out', '-time', '-node', nodeTags[-1], '-dof', 1, 2, 3, 'disp')
    
    # Define the cyclic load analysis
    patternTag = 2
    op.loadConst('-time', 0.0)
    op.pattern('Plain', patternTag, tsTag)
    op.load(nodeTags[-1], 1.0, 0.0, 0.0)
    op.wipeAnalysis()
    op.constraints('Plain')
    op.numberer('Plain')
    op.system('BandGeneral')
    op.test('NormDispIncr', 1.0e-10, 50)
    op.algorithm('NewtonLineSearch')
    
    
    # Loading profile
    dofLatLoad = 1
    test_data = pd.read_csv(os.path.join("Peer", "processed_csv", f"{config.id}.csv"))
    dispIncrProfile = test_data['Displacement(mm)']
    
    
    # list of displacement and reaction
    disp_hist = []
    reac_hist = []
    time_hist = []
    
    consecutive_failures = 0
    max_consecutive_failures = 5  # Allow some failures before giving up entirely
    
    d0  = 0.0
    # Run the cyclic load analysis
    for i in tqdm(range(dispIncrProfile.shape[0]), desc="Cyclic Lateral Load Analysis"):
        d1 = dispIncrProfile[i]
        du = d1 - d0
        
        # Use adaptive step subdivision with algorithm fallbacks
        status = analyze_one_step_adaptive(nodeTags, dofLatLoad, du, max_subdivisions=5)
        
        disp_hist.append(op.nodeDisp(nodeTags[-1], 1))
        reac_hist.append(-op.nodeReaction(nodeTags[0], 1)/1000.)
        time_hist.append(op.getTime())
        
        if status < 0:
            consecutive_failures += 1
            print(f"\n  Warning: Step {i} failed to converge (disp={d1:.2f} mm), "
                  f"consecutive failures: {consecutive_failures}/{max_consecutive_failures}")
            if consecutive_failures >= max_consecutive_failures:
                print(f"\n  Analysis stopped: {max_consecutive_failures} consecutive failures.")
                break
            # Even though it failed, update d0 so we don't accumulate error
            d0 = d1
        else:
            consecutive_failures = 0  # Reset on success
            d0 = d1

    # Save the simulation results into csv
    if len(disp_hist) == len(dispIncrProfile):
        df = pd.DataFrame({"Time(s)":time_hist, "Displacement(mm)": disp_hist, "Force(kN)": reac_hist})
        df.to_csv(f"./{config.result_dir}/{config.id}.csv", index=False)
    else:
        print("Simulation Failed!!")
    
    disp_gt = test_data["Displacement(mm)"].values
    reac_gt = test_data["Force(kN)"].values

    if status != 0:
        disp_hist = np.zeros_like(disp_gt)
        reac_hist = np.zeros_like(reac_gt)
        
    
    
    return disp_hist, reac_hist, disp_gt, reac_gt, status

def visualize_section_and_component(result_dir, config):
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', config.nDim, '-ndf', config.nDof)

    # Define the nodes and elements
    eleTag, nodeTags = defineNodes(config.lMeasured, config.noEle, config.nDim)
    
    # Transformation
    geomTransfTag = 1
    op.geomTransf('Corotational', geomTransfTag)
    
    # Define the materials
    defineConcrete(config)
    defineSteel(config) 

    # Define the sections
    fibSec = defineSection(config)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Draw
    # plt.style.use('dark_background')
    matcolor = ['lightgrey', 'gold', 'r', "w"]
    osv.plot_fiber_section(fibSec, matcolor=matcolor)
    # Draw the lines and rectangle for legend
    legend_elements = [Rectangle((0, 0), 1, 1, color="lightgrey", label='Confined Concrete'), 
                        Rectangle((0, 0), 1, 1, color="gold", label='Unconfined Concrete'), 
                        Line2D([0], [0], linestyle="none", marker="o", markeredgecolor="k", markerfacecolor="r", label='Corner Rebars'),
                        Line2D([0], [0], linestyle="none", marker="o", markeredgecolor="k", markerfacecolor="w", label='Intermediate Rebars'),
                        ]
    
    plt.axis("equal")
    # plt.axis("off")
    plt.title(f"Section of Specimen {config.id}")
    plt.legend(handles=legend_elements, loc="lower center", ncol=4, fancybox=True, shadow=True, bbox_to_anchor=(0.5, -0.25))
    plt.savefig(f"{result_dir}/section.svg", bbox_inches="tight")
    
    
    # Deinfe Element and integration
    defineElements(config.noEle, config.eleType, eleTag, nodeTags, config.numIntPts)
    
    # Draw
    osv.plot_model(fig_wi_he=(5, 15))
    plt.xlabel("Length")
    plt.ylabel("Height")
    plt.title("Undeformed Model")
    plt.savefig(os.path.join(result_dir, "undeformed_model.png"), bbox_inches="tight")