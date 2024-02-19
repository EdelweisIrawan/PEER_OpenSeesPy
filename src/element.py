import openseespy.opensees as op
import numpy as np
import math
from src.unit import *


def defineNodes(config, noEle, nDim, slip=False):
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
        
    if slip:
        op.node(333, 0, 0)
    
    return eleTag, nodeTags
        
def defineElements(config, noEle, eleType, eleTag, nodeTags, numIntPts, slip=False):
    if eleType == 1:
        numIntPts = 5
    elif eleType == 2:
        numIntPts = 3
        if slip:
            raise ValueError("Displacement-based element cannot be used with bond-slip model.")
        
    intSchemeTag = 1
    op.beamIntegration('Lobatto', intSchemeTag, 1, numIntPts)
    
    
    # Define bond-slip elastic rotational spring
    if slip:
        fc = config.materialProperties.concreteStrength * MPa
        w = config.geometry.width * mm
        d = config.geometry.depth * mm
        Ec = 15000.*0.8*math.sqrt(fc*100./9.8)*kgf_cm2
        P = config.loading.axialLoad * kN
        d_long = config.longitudinalReinforcement.diameter * mm
        fy = config.materialProperties.longitudinalSteel.corner.yieldStress * MPa
        
        ubond = 0.8*math.sqrt(fc)
        Ig = w*d**3/12
        
        P_Ag_fc = P/(w*d*fc)
        if P_Ag_fc <= 0.2:
            Ie = 0.2*Ig
        elif P_Ag_fc > 0.5:
            Ie = 0.7*Ig
        else:
            Ie = (5/3.*P_Ag_fc-4/30.)*Ig
        EcIe = Ec*Ie
        Kslip = 8*ubond/d_long/fy*EcIe
        
        op.uniaxialMaterial("Elastic", 5, Kslip)
        # element('zeroLength', eleTag, *eleNodes, '-mat', *matTags, '-dir', *dirs, <'-doRayleigh', rFlag=0>, <'-orient', *vecx, *vecyp>)
        op.element("zeroLength", eleTag[-1]+1, 1, 333, "-mat", 5, "-dir", 6)
        # equalDOF(rNodeTag, cNodeTag, *dofs)
        op.equalDOF(1, 333, 1, 2)
        
    
    
    for i in range(noEle):
        if eleType == 1:
            if slip:
                op.element('forceBeamColumn', eleTag[i], 333, nodeTags[i+1], 1, intSchemeTag)
            else:
                op.element('forceBeamColumn', eleTag[i], nodeTags[i], nodeTags[i+1], 1, intSchemeTag)
        elif eleType == 2:
            op.element('dispBeamColumn', eleTag[i], nodeTags[i], nodeTags[i+1], 1, intSchemeTag)
            
    