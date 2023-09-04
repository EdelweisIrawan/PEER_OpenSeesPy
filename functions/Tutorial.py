import openseespy.opensees as op

from ..units.mm_N import *

def getSections():
    Fy = 438 * MPa
    b = 0.01
    
    FpcUncon = -32 * MPa
    epsc0Uncon = -0.003
    FpcUUncon = 0.25 * FpcUncon
    epsUUncon = -0.01
    
    UnconToConRatio = 1.3
    FpcCon = FpcUncon * UnconToConRatio
    epsc0Con = epsc0Uncon * UnconToConRatio
    FpcUCon = FpcUUncon * UnconToConRatio
    epsUCon = epsUUncon * UnconToConRatio
    
    SteelTag = 1
    UnConConTag = 2
    ConConcTag = 3
    
    
    
    op.uniaxialMaterial('Concrete02', ConConcTag, FpcCon, epsc0Con, FpcUCon, epsUCon)
    op.uniaxialMaterial('Concrete02', UnConConTag, FpcUncon, epsc0Uncon, FpcUUncon, epsUUncon)
    op.uniaxialMaterial('Steel02', SteelTag, Fy, 200*GPa, b)
    
    
    
    
    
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