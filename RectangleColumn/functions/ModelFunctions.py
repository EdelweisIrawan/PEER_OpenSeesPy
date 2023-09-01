import math
import openseespy.opensees as op
import openseespy.postprocessing.Get_Rendering as opsplt
import opsvis as opsv
import matplotlib.pyplot as plt
import numpy as np


mm = 1.
cm = 10.*mm
m = 1000.*mm
cm2 = cm**2
N = 1.
MPa = 1.
GPa = 10**3*MPa
KgfPercm2 = 0.0980665 * MPa


def getSections(specimen, with_constraint = True):
    
    op.model('Basic', '-ndm', 2, '-ndf', 3)
    
    # Define Logitudinal Steel Material (C307: #5, else: #7)
    Fy = 420.*MPa
    E0 = 200.*GPa
    b = 1.4 if specimen == "C307" else 1.45
    
    #  uniaxialMaterial('Steel02', matTag, Fy, E0, b)    
    op.uniaxialMaterial('Steel02', 1, Fy, E0, b)    
    
    # Define Concrete Material
    #  uniaxialMaterial('Concrete02', matTag, fpc, epsc0, fpcu, epsU, lambda, ft, Ets)    
    fpc = -317.3 * KgfPercm2
    fpcu = fpc*0.1
    epsc0 = -0.002
    epsU = epsc0*8
    lam = 0.2
    ft = -fpc/30
    Ets = 2*fpc / (epsc0 * 20)
    
    op.uniaxialMaterial('Concrete02', 2, fpc, epsc0, fpcu, epsU, lam, ft, Ets)  

    #  uniaxialMaterial('ConfinedConcrete01', matTag, secType, fpc, Ec, epscu_type, epscu_val, nu, L1, L2, L3, phis, S, 
    #                       fyh, Es0, haRatio, mu, phiLon, '-internal', *internalArgs, '-wrap', *wrapArgs, '-gravel', '-silica', '-tol', tol, 
    #                       '-maxNumIter', maxNumIter, '-epscuLimit', epscuLimit, '-stRatio', stRatio)
    secType = "R"
    fpc = -317.3 * KgfPercm2
    Ec = 12000. * ((-fpc)**0.5) * MPa
    epscu = -0.03
    nu = '-varUB'
    L1 = 750.*mm
    L2 = 500.*mm
    phis = 9.5*mm                                           # Diameter of the hoop steel.
    S = 95.*mm if specimen == "C307" else 110.*mm           # Spacing of the hoop steel.
    fyh = 451.05*MPa                                        # Yield strength of the hoop steel.
    Es0 = 200.*GPa                                          # Young's modulus of the hoop steel.
    haRatio = 0.0                                           # hardening ratio of the hoop steel.
    mu = 1000.0                                             # ductivity factor
    phiLon = 15.9*mm if specimen == "C307" else 22.2*mm     # Diameter of the longitudinal steel. (C307:#5, else: #7)
    
    
    op.uniaxialMaterial('ConfinedConcrete01 ', 3, secType, fpc, Ec, "-epscu", epscu, nu, L1, L2, phis, S, fyh, Es0, haRatio, mu, phiLon, '-stRatio', 0.85)
    
    
    fib_sec = getFiberSection(specimen, with_constraint = with_constraint)
    opsv.fib_sec_list_to_cmds(fib_sec)
    
    # Define transform and integration
    op.geomTransf('PDelta', 1)
    
    #  beamIntegration('Lobatto', tag, secTag, N)
    op.beamIntegration('Lobatto', 1, 1, 4)
    
    return fib_sec
    






def buildModel(length, n):   
    nodeY = np.linspace(0., length, n)
    nodeX = np.zeros_like(nodeY)

    Nnode = len(nodeX)   
    
    # Define Nodes
    for ii in range(Nnode):
        tag = int(ii + 1)
        
        op.node(tag, nodeX[ii],nodeY[ii])
    
    # Assign boundary constraints
    op.fix(1,1,1,1)
    
    # define Element
    #  element('forceBeamColumn', eleTag, *eleNodes, transfTag, integrationTag, '-iter', maxIter=10, tol=1e-12, '-mass', mass=0.0)
    for i in range(Nnode-1):
        tag = int(i + 1)
        op.element('forceBeamColumn', tag, *[tag, tag+1], 1, 1, '-iter', 50, 1e-10)
        
def getFiberSection(SpecimenName, with_constraint = True):
    # Define Sections    
    #  section('Fiber', secTag)
    #  patch('quad', matTag, numSubdivIJ, numSubdivJK, *crdsI, *crdsJ, *crdsK, *crdsL)
    #  layer('straight', matTag, numFiber, areaFiber, *start, *end)
    NfibeZ = 1
    NfibeY = 20
    nFibCover, nFibCore = 1, 18
    
    h = 750*mm
    w = 500*mm
    h0 = h/2.
    w0 = w/2.
    cover = 24*mm
    
    if with_constraint:
        fib_sec = [['section', 'Fiber', 1, '-GJ', 1.0e6],
                    ['patch', 'rect', 2, nFibCover, NfibeZ, w0, h0, w0-cover, -h0,],                    # Left Cover
                    ['patch', 'rect', 2, nFibCover, NfibeZ, cover-w0, h0, -w0, -h0,],                   # Right Cover
                    ['patch', 'rect', 2, nFibCore, NfibeZ, w0-cover, h0, cover-w0, h0-cover],           # Top Cover
                    ['patch', 'rect', 2, nFibCore, NfibeZ, w0-cover, cover-h0, cover-w0, -h0],          # Bottom Cover
                    ['patch', 'rect', 3, nFibCore, NfibeZ, cover-w0, h0-cover, w0-cover, -h0+cover],    # Core    
        ]
    else:
        fib_sec = [['section', 'Fiber', 1, '-GJ', 1.0e6],
                    ['patch', 'rect', 2, NfibeY, NfibeZ, w0, h0, -w0, -h0,]]
    
    # Define different sections
    if SpecimenName == "C307":     
        area = 1.986*cm2
        n_list = [2, 2, 2, 2, 2]
        z_list = [-330., -130., 0., 130., 330.] 
        y = [-205., 205.] 
        
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
            
        n_list = [2, 2]
        z_list = [-330., 330.] 
        y = [-65., 65.] 
        
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
        
    
    # Define different sections
    elif SpecimenName == "C315" or SpecimenName == "C615" or SpecimenName == "C1015":
        area = 3.871*cm2
        n_list = [2, 2, 2, 2, 2]
        z_list = [-330., -130., 0., 130., 330.] 
        y = [-205., 205.] 
        
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
            
        n_list = [2, 2]
        z_list = [-330., 330.] 
        y = [-65., 65.] 
        
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
            
    # Define different sections
    elif SpecimenName == "C330": 
        area = 3.871*cm2
        diameter = 22.22*mm
        delta = diameter / (2**0.5)
        n_list = [2, 2, 2, 2, 2]
        z_list = [-330., -130., 0., 130., 330.] 
        y = [-205., 205.] 
        
        # outer hoop
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
            
        # inner hoop
        for i, (n, z) in enumerate(zip(n_list, z_list)):
            if i == 0:
                fib_sec.append(['layer', 'straight', 1, n, area, (y[0]+delta)*mm, (z+delta)*mm, (y[1]-delta)*mm, (z+delta)*mm])
            elif i == 4:
                fib_sec.append(['layer', 'straight', 1, n, area, (y[0]+delta)*mm, (z-delta)*mm, (y[1]-delta)*mm, (z-delta)*mm])
            else:
                fib_sec.append(['layer', 'straight', 1, n, area, (y[0]+diameter)*mm, (z)*mm, (y[1]-diameter)*mm, (z)*mm])    
            
        n_list = [2, 2]
        z_list = [-330., 330.] 
        y = [-65., 65.] 
        
        # outer hoop
        for n, z in zip(n_list, z_list):
            fib_sec.append(['layer', 'straight', 1, n, area, y[0]*mm, z*mm, y[1]*mm, z*mm])
        
        # inner hoop
        for i, (n, z) in enumerate(zip(n_list, z_list)):
            if i == 0:
                fib_sec.append(['layer', 'straight', 1, n, area, (y[0])*mm, (z+diameter)*mm, (y[1])*mm, (z+diameter)*mm])
            else:
                fib_sec.append(['layer', 'straight', 1, n, area, (y[0])*mm, (z-diameter)*mm, (y[1])*mm, (z-diameter)*mm])
        
    else:
        raise NameError(f"Specimen {SpecimenName} is not defined")
    
    return fib_sec


if __name__ == "__main__":
    getSections("C307")