import openseespy.opensees as op
import numpy as np
from unit import *

nDim = 2    # number of dimensions
nDof = 3    # number of degrees of freedom per node
eleType = 1 # force-based = 1; displacement-based = 2


def defineNodes(config, nEle):
    numNodes = nEle + 1
    nCoords = np.zeros([numNodes, nDim])

    eleTag = []
    nodeTags = []

    for i in range(numNodes):
        nCoords[i, 0] = 0.0
        nCoords[i, 1] = i * config.geometry.lMeasured / nEle
        nodeTags.append(i + 1)
        
    for i in range(nEle):
        eleTag.append(i + 1)
        
    for i in range(numNodes):
        op.node(nodeTags[i], nCoords[i, 0], nCoords[i, 1])