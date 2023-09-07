import math
import openseespy.opensees as op
import opsvis as opsv
import numpy as np
import importlib

def getMaterials(materials):
    for k, v in materials.items():
        op.uniaxialMaterial(k, *v.values())
    

def getSections(config):
        
    op.model('Basic', '-ndm', 2, '-ndf', 3)
    getMaterials(config.specimen.materials)
    fib_sec = config.specimen.sections
    opsv.fib_sec_list_to_cmds(fib_sec)
    
    # Define transform and integration
    op.geomTransf('PDelta', 1)
    
    #  beamIntegration('Lobatto', tag, secTag, N)
    op.beamIntegration(config.element.integration, 1, 1, config.element.nips)
    
    return fib_sec
    
def buildModel(config):  
    fib_sec = getSections(config)
    
    
    nodeY = np.linspace(0., config.specimen.length, config.n_nodes)
    nodeX = np.zeros_like(nodeY)

    Nnode = len(nodeX)   
    
    # Define Nodes
    for ii in range(Nnode):
        tag = int(ii + 1)
        
        op.node(tag, nodeX[ii],nodeY[ii])
    
    # Assign boundary constraints
    op.fix(1,1,1,1)
    
    # define Element
    #  element('nonlinearBeamColumn', eleTag, *eleNodes, numIntgrPts, secTag, transfTag, '-iter', maxIter=10, tol=1e-12, '-mass', mass=0.0, '-integration', intType)
    for i in range(Nnode-1):
        tag = int(i + 1)
        op.element(config.element.type, tag, *[tag, tag+1], config.element.nips, 1, 1, '-iter', 50, 1e-10, 'integration', config.element.integration)
    
    return fib_sec



if __name__ == "__main__":
    getSections("C307")