import openseespy.opensees as op
import math

from src.unit import *

def getConcreteEc(fc):
    return 15000.*0.8*math.sqrt(fc*100./9.8)*kgf_cm2

def defineConcrete(config):   
    fc = config.concreteStrength
    eps0 = 0.002
    epss = 0.005
    
    fcc = config.fcc
    epscc = config.epscc
    fcu = config.fcu
    epscu = config.epscu
    
    # uniaxialMaterial('Concrete02', matTag, fpc, epsc0, fpcu, epsU, lambda, ft, Ets)
    op.uniaxialMaterial('Concrete02', 1, fcc, epscc, fcu, epscu, 0.1, -0.04*fcc, 0.04*fcc/(2*fcc/getConcreteEc(fc)))
    op.uniaxialMaterial('Concrete02', 2, fc, eps0, 0.0, epss, 0.1, -0.04*fc, 0.04*fc/(2*fc/getConcreteEc(fc)))
    

def defineSteel(config):
    Es = 210000 * MPa
    corner_fy = config.longitudinal_corner_yield
    intermediate_fy = config.longitudinal_intermediate_yield
    
    # uniaxialMaterial('Steel02', matTag, Fy, E0, b, *params, a1=a2*Fy/E0, a2=1.0, a3=a4*Fy/E0, a4=1.0, sigInit=0.0)
    # uniaxialMaterial('MinMax', matTag, otherTag, '-min', minStrain=1e-16, '-max', maxStrain=1e16)
    op.uniaxialMaterial('Steel02', 6, corner_fy, Es, config.b, config.cR0, config.cR1, config.cR2)
    op.uniaxialMaterial('MinMax', 3, 6, "-min", -0.15, "-max", 0.15)
    op.uniaxialMaterial('Steel02', 7, intermediate_fy, Es, config.b, config.cR0, config.cR1, config.cR2)
    op.uniaxialMaterial('MinMax', 4, 7, "-min", -0.15, "-max", 0.15)
    
    
    