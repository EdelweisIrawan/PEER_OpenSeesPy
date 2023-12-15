import os, json
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
from datetime import datetime
from tqdm import tqdm

from element import defineNodes, defineElements
from material import defineConcrete, defineSteel
from section import defineSection, defineShearSection

from unit import *
from utils import list2Namespace, dispProfileWithHist, Namespace2dict

from visualize import draw_loop

args = {
    "eleType": 1, # force-based = 1; displacement-based = 2
    "bond_slip": False,
    "b": 0.025, 
    "cR0": 10.0,
    "cR1": 0.95,
    "cR2": 0.15,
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
    
    config = config[-4]
    
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', nDim, '-ndf', nDof)
    
    # Create result directory
    result_dir = os.path.join(f"results/ID_{config.id}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)

    # Define the nodes and elements
    eleTag, nodeTags = defineNodes(config, noEle, nDim, slip=args["bond_slip"])
    

    
    # Trasnformation
    geomTransfTag = 1
    op.geomTransf('Corotational', geomTransfTag)
    
    # Define the materials
    defineConcrete(config)
    defineSteel(config, args) 

    # Define the sections
    fibSec = defineSection(config)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Save args
    args["config"] = Namespace2dict(config)
    with open(os.path.join(result_dir, "args.json"), 'w') as f:
        json.dump(args, f, indent=2)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Draw
    matcolor = ['lightgrey', 'gold', 'r', "w"]
    osv.plot_fiber_section(fibSec, matcolor=matcolor)
    plt.axis("equal")
    plt.title(f"Section of Specimen {config.id}")
    plt.savefig(f"{result_dir}/section.png", dpi=300, bbox_inches='tight')
    
    
    # Deinfe Element and integration
    defineElements(config, noEle, args["eleType"], eleTag, nodeTags, numIntPts, slip=args["bond_slip"])
    
    # Draw
    osv.plot_model(fig_wi_he=(5, 15))
    plt.xlabel("Length")
    plt.ylabel("Height")
    plt.title("Undeformed Model")
    plt.savefig(os.path.join(result_dir, "undeformed_model.png"), dpi=300, bbox_inches='tight')
    plt.show()
    
    
    # Define the boundary conditions
    op.fix(nodeTags[0], 1, 1, 1)
    
    # Define the gravity load analysis
    tsTag = 1
    patternTag = 1
    op.timeSeries('Linear', tsTag)
    op.pattern('Plain', patternTag, tsTag)
    op.load(nodeTags[-1], 0.0, -config.loading.axialLoad*1000.0, 0.0)

    op.constraints('Plain')
    op.numberer('RCM')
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
    op.recorder('Node', '-file', f'{result_dir}/ReacDOF1_c1.out', '-time', '-node', nodeTags[0], '-dof', 1, 2, 3, 'reaction')
    op.recorder('Node', '-file', f'{result_dir}/DispDOF1_c1.out', '-time', '-node', nodeTags[-1], '-dof', 1, 2, 3, 'disp')
    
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
    test_data = pd.read_csv(os.path.join(root, "csv", f"{config.id}.csv"))
    dispIncrProfile = dispProfileWithHist(test_data['Displacement(mm)'].values, incr=0.1)
    
    
    d0  = 0.0
    # Run the cyclic load analysis
    for i in tqdm(range(dispIncrProfile.shape[0]), desc="Cyclic Lateral Load Analysis"):
        d1 = dispIncrProfile[i]
        dt = d1 - d0
        op.integrator('DisplacementControl', nodeTags[-1], dofLatLoad, dt)
        op.analysis('Static')
        status = op.analyze(1)
        if status < 0:
            break
        else:
            d0 = d1

    if status == 0:
        print("Cyclic Lateral Load Analysis Successful!!")
    else:
        print(f"Cyclic Lateral Load Analysis Failed at Step {i}!!")
    
    # Plot the results
    draw_loop(config, root, result_dir)