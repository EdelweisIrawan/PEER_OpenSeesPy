import os
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from tqdm import tqdm

from src.element import defineNodes, defineElements
from src.material import defineConcrete, defineSteel
from src.section import defineSection, defineShearSection, locate_key_fibers  # 多 import 這個

from src.unit import *

# Import patches and lines from matplotlib
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D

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
    corner_loc, core_loc, cover_loc = locate_key_fibers(fibSec)   # <- 新增

    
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
    corner_stress_hist, corner_strain_hist = [], []               # <- 新增
    core_stress_hist, core_strain_hist = [], []                    # <- 新增
    cover_strain_hist = []                                         # <- 新增
    
    d0  = 0.0
    # Run the cyclic load analysis
    for i in tqdm(range(dispIncrProfile.shape[0]), desc="Cyclic Lateral Load Analysis"):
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

        # 取基底斷面 (section 1，Lobatto積分下對應柱底固定端，也就是最大彎矩/塑鉸位置)
        corner_resp = op.eleResponse(eleTag[0], 'section', 1, 'fiber', corner_loc[0], corner_loc[1], 'stressStrain')
        core_resp   = op.eleResponse(eleTag[0], 'section', 1, 'fiber', core_loc[0],   core_loc[1],   'stressStrain')
        cover_resp  = op.eleResponse(eleTag[0], 'section', 1, 'fiber', cover_loc[0],  cover_loc[1],  'stressStrain')

        corner_stress_hist.append(corner_resp[0]); corner_strain_hist.append(corner_resp[1])
        core_stress_hist.append(core_resp[0]);     core_strain_hist.append(core_resp[1])
        cover_strain_hist.append(cover_resp[1])

        if status < 0:
            break
        else:
            d0 = d1

    # Save the simulation results into csv
    if len(disp_hist) == len(dispIncrProfile):
        df = pd.DataFrame({
            "Displacement (mm)": disp_hist,
            "Force (kN)": reac_hist,
            "角落鋼筋 σ (MPa)": corner_stress_hist,
            "角落鋼筋 ε": corner_strain_hist,
            "核心混凝土(圍束) σ (MPa)": core_stress_hist,
            "核心混凝土(圍束) ε": core_strain_hist,
            "保護層混凝土(未圍束) ε": cover_strain_hist,
        })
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