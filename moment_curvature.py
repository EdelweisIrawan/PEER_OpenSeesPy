import os, json
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
import matplotlib.ticker as ticker
from datetime import datetime

from src.material import defineConcrete, defineSteel
from src.section import defineSection

from src.unit import *
from src.utils import list2Namespace, dispProfileWithHist, Namespace2dict


args = {
    "eleType": 1, # force-based = 1; displacement-based = 2
    "bond_slip": False,
    "b": 0.025, 
    "cR0": 10.0,
    "cR1": 0.95,
    "cR2": 0.15,
    "numIncr": 100, 
    "mu": 30.0
}
nDim = 2
nDof = 3
if args["eleType"] == 1:
    noEle = 1
    numIntPts = 5
else:
    noEle = 4
    numIntPts = 3


if __name__ == '__main__':
    # root 
    root = "Peer"
    
    # Read specimen configuration
    config = json.load(open(os.path.join(root, 'rectangle.json'), 'r'))
    config = list2Namespace(config)
    
    config = config[-6]
    
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', nDim, '-ndf', nDof)
    
    # Create result directory
    result_dir = os.path.join(f"results/MomentCurvature/ID_{config.id}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
    
    # Define the materials
    defineConcrete(config)
    defineSteel(config, args) 

    # Define the sections
    fibSec = defineSection(config, transposed=True)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Save args
    args["config"] = Namespace2dict(config)
    with open(os.path.join(result_dir, "args.json"), 'w') as f:
        json.dump(args, f, indent=2)
    
    # Draw
    matcolor = ['lightgrey', 'gold', 'r', "w"]
    osv.plot_fiber_section(fibSec, matcolor=matcolor)
    plt.axis("equal")
    plt.title(f"Section of Specimen {config.id}")
    plt.savefig(f"{result_dir}/section.png", dpi=300, bbox_inches='tight')
    
    # Estimate yield curvature
    # (Assuming no axial load and only top and bottom steel)
    # d -- from cover to rebar
    d = config.geometry.width-config.longitudinalReinforcement.perpendicularToLoad.clearCover
    # steel yield strain
    epsy = config.materialProperties.longitudinalSteel.intermediate.yieldStress/(210000 * MPa)
    print("Estimated yield strain ", epsy)
    Ky = epsy/(0.7*d)
    print("Estimated yield curvature: ", Ky)

    # Define two nodes at (0,0)
    op.node(1, 0.0, 0.0)
    op.node(2, 0.0, 0.0)

    # Define the boundary conditions
    op.fix(1, 1, 1, 1)
    op.fix(2, 0, 1, 0)
    
    # Deinfe Element and integration
    op.element('zeroLengthSection', 1, 1, 2, 1)
    
    # Draw
    osv.plot_model(fig_wi_he=(5, 15))
    plt.xlabel("Length")
    plt.ylabel("Height")
    plt.title("Undeformed Model")
    plt.savefig(os.path.join(result_dir, "undeformed_model.png"), dpi=300, bbox_inches='tight')
    plt.show()
    
    # Define the recorders
    op.recorder('Node', '-file', f'{result_dir}/DispD_n2.out', '-time', '-node', 2, '-dof', 3, 'disp')
    
    # Define the gravity load analysis
    tsTag = 1
    patternTag = 1
    op.timeSeries('Constant', tsTag)
    op.pattern('Plain', patternTag, tsTag)
    op.load(2, -config.loading.axialLoad*1000.0, 0.0, 0.0)

    op.integrator('LoadControl', 0.0)
    op.system('BandGeneral')
    op.test('EnergyIncr', 1e-9, 10)
    op.numberer('Plain')
    op.constraints('Plain')
    op.algorithm('Newton')
    op.analysis('Static')

    # Do one analysis for constant axial load
    ok = op.analyze(1)
    if ok == 0:
        print("Axial load Analysis Successful!!")
    else:
        print("Axial load Analysis Failed!!")
    
    
    
    # Define reference moment
    tsTag = 2
    patternTag = 2
    op.timeSeries('Linear', tsTag)
    op.pattern('Plain', patternTag, tsTag)
    op.load(2, 0.0, 0.0, 1.0)
    
    dK = (Ky * args["mu"]) / args["numIncr"]
    op.numberer('Plain')
    # integrator('DisplacementControl', nodeTag, dof, incr, numIter=1, dUmin=incr, dUmax=incr)
    op.integrator('DisplacementControl', 2, 3, dK)
    ok = op.analyze(args["numIncr"])
    if ok == 0:
        print("Moment Curvature Analysis Successful!!")
    else:
        print("Moment Curvature Analysis Failed!!")
    
    moment_curvature = pd.read_table(f"{result_dir}/DispD_n2.out", sep=" ", names=["Moment", "Curvature"])
    
    fig, ax1 = plt.subplots(figsize=(10,8))
    ax1.plot(moment_curvature["Curvature"]*1000, moment_curvature["Moment"]/1000)
    ax1.set_ylabel("Moment (N-m)")
    ax1.set_xlabel("Curvature (1/m)")
    ax1.set_title("Moment-Curvature")
    ax1.ticklabel_format(style='plain')
    ax1.yaxis.set_major_locator(ticker.MultipleLocator(200000))
    ax1.xaxis.set_major_locator(ticker.MultipleLocator(0.02))
    plt.savefig(f"{result_dir}/moment_curvature.png", dpi=300)
    
    

    