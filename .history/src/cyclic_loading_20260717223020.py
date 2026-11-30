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


def generate_displacement_protocol(L, drift_ratios, cycles_per_drift):
    """
    產生位移控制分析用的位移歷程，取代原本從實驗csv讀取的 dispIncrProfile。

    Parameters
    ----------
    L : float
        config.lMeasured，柱淨高 (mm)，用來把 drift ratio 換算成實際位移。
    drift_ratios : list[float]
        位移比排程，單位 %，例如 [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]。
    cycles_per_drift : list[int]
        對應每個 drift ratio 要跑幾圈的迴圈數排程，長度需與 drift_ratios 一致。

    Returns
    -------
    np.ndarray
        位移序列 (mm)，每一圈為 0 -> +target -> 0 -> -target -> 0 的形式。
    """
    assert len(drift_ratios) == len(cycles_per_drift), \
        "drift_ratios 和 cycles_per_drift 長度必須一致"

    disp_profile = []
    for dr, n_cycle in zip(drift_ratios, cycles_per_drift):
        target_disp = dr / 100.0 * L
        for _ in range(n_cycle):
            disp_profile += [target_disp, 0.0, -target_disp, 0.0]
    return np.array(disp_profile)


def run_cyclic_loading_anaylsis(config, drift_ratios=None, cycles_per_drift=None):
    """
    跑反覆側向載重分析，只產生模擬結果，不再讀取/比對實驗數據。

    drift_ratios, cycles_per_drift 若不指定，預設用單迴圈排程
    (0.25% ~ 8%，每個位移比跑1圈)。若要模擬多迴圈試體（例如C2S/C2T），
    請呼叫時自行帶入對應排程。
    """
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
    
    
    # Loading profile —— 改為自行生成，不再讀取 Peer/processed_csv/{id}.csv
    dofLatLoad = 1

    if drift_ratios is None:
        drift_ratios = [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]
    if cycles_per_drift is None:
        cycles_per_drift = [1] * len(drift_ratios)

    dispIncrProfile = generate_displacement_protocol(
        config.lMeasured, drift_ratios, cycles_per_drift
    )
    
    # list of displacement and reaction
    disp_hist = []
    reac_hist = []
    time_hist = []
    
    d0  = 0.0
    status = 0
    # Run the cyclic load analysis
    for i in tqdm(range(len(dispIncrProfile)), desc="Cyclic Lateral Load Analysis"):
        d1 = dispIncrProfile[i]
        du = d1 - d0
        numberSteps = 1
        dt = du / numberSteps
        op.integrator('DisplacementControl', nodeTags[-1], dofLatLoad, dt)
        op.analysis('Static')
        status = op.analyze(numberSteps)
        disp_hist.append(op.nodeDisp(nodeTags[-1], 1))
        reac_hist.append(-op.nodeReaction(nodeTags[0], 1)/1000.)
        time_hist.append(op.getTime())
        if status < 0:
            break
        else:
            d0 = d1

    # Save the simulation results into csv
    if len(disp_hist) == len(dispIncrProfile):
        df = pd.DataFrame({"Time(s)":time_hist, "Displacement(mm)": disp_hist, "Force(kN)": reac_hist})
        df.to_csv(f"./{config.result_dir}/{config.id}.csv", index=False)
    else:
        print("Simulation Failed!!")
    
    # 不再有實驗 ground truth 可比對
    disp_gt, reac_gt = None, None

    if status != 0:
        disp_hist = np.zeros(len(dispIncrProfile))
        reac_hist = np.zeros(len(dispIncrProfile))
        
    
    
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