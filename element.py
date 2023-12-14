import openseespy.opensees as op
import numpy as np
from unit import *


def defineNodes(config, noEle, nDim):
    numNodes = noEle + 1
    nCoords = np.zeros([numNodes, nDim])

    eleTag = []
    nodeTags = []

    for i in range(numNodes):
        nCoords[i, 0] = 0.0
        nCoords[i, 1] = i * config.geometry.lMeasured / noEle
        nodeTags.append(i + 1)
        
    for i in range(noEle):
        eleTag.append(i + 1)
        
    for i in range(numNodes):
        op.node(nodeTags[i], nCoords[i, 0], nCoords[i, 1])
    
    return eleTag, nodeTags
        
def defineElements(noEle, eleType, eleTag, nodeTags, numIntPts):
    if eleType == 1:
        numIntPts = 5
    elif eleType == 2:
        numIntPts = 3
        
    intSchemeTag = 1
    numIntPts = 5
    op.beamIntegration('Lobatto', intSchemeTag, 1, numIntPts)
    for i in range(noEle):
        if eleType == 1:
            op.element('forceBeamColumn', eleTag[i], nodeTags[i], nodeTags[i+1], 1, intSchemeTag)
        elif eleType == 2:
            op.element('dispBeamColumn', eleTag[i], nodeTags[i], nodeTags[i+1], 1, intSchemeTag)