import openseespy.opensees as op
import math

from unit import *

def getConcreteEc(fc):
    return 15000.*0.8*math.sqrt(fc*100./9.8)*kgf_cm2

def defineConcrete(config):
    confinedConcrete = config.materialProperties.confinedConcrete
    
    fc = config.materialProperties.concreteStrength
    eps0 = 0.002
    epss = 0.005
    
    fcc = confinedConcrete.fcc
    epscc = confinedConcrete.epscc
    fcu = confinedConcrete.fcu
    epscu = confinedConcrete.epscu
    
    # uniaxialMaterial('Concrete02', matTag, fpc, epsc0, fpcu, epsU, lambda, ft, Ets)
    op.uniaxialMaterial('Concrete02', 1, fcc, epscc, fcu, epscu, 0.1, -0.04*fcc, 0.04*fcc/(2*fcc/getConcreteEc(fc)))
    op.uniaxialMaterial('Concrete02', 2, fc, eps0, 0.0, epss, 0.1, -0.04*fc, 0.04*fc/(2*fc/getConcreteEc(fc)))
    

def defineSteel(config, args):
    Es = 210000 * MPa
    corner = config.materialProperties.longitudinalSteel.corner
    corner_fy = corner.yieldStress
    
    intermediate = config.materialProperties.longitudinalSteel.intermediate
    intermediate_fy = intermediate.yieldStress
    
    # uniaxialMaterial('Steel02', matTag, Fy, E0, b, *params, a1=a2*Fy/E0, a2=1.0, a3=a4*Fy/E0, a4=1.0, sigInit=0.0)
    # uniaxialMaterial('MinMax', matTag, otherTag, '-min', minStrain=1e-16, '-max', maxStrain=1e16)
    op.uniaxialMaterial('Steel02', 6, corner_fy, Es, args["b"], args["cR0"], args["cR1"], args["cR2"])
    op.uniaxialMaterial('MinMax', 3, 6, "-min", -0.15, "-max", 0.15)
    op.uniaxialMaterial('Steel02', 7, intermediate_fy, Es, args["b"], args["cR0"], args["cR1"], args["cR2"])
    op.uniaxialMaterial('MinMax', 4, 7, "-min", -0.15, "-max", 0.15)
    
    
    