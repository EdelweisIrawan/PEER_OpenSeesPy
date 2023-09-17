import importlib

mm = 1.
cm = 10.*mm
m = 1000.*mm

mm2 = mm ** 2
cm2 = cm ** 2
m2 = m ** 2

N = 1.
kgf = 9.80665 * N
kN = 1000.*N

MPa = 1.
Pa = MPa / 10**6
GPa = 10**3*MPa
kgfPercm2 = kgf/cm2

def getFiberSection(config):
    # Define unit system
    
    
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
    
    if config.specimen.with_constraint:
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
    if config.specimen.name == "C307":     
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
    elif config.specimen.name == "C315" or config.specimen.name == "C615" or config.specimen.name == "C1015":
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
    elif config.specimen.name == "C330": 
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
        raise NameError(f"Specimen {config.specimen.name} is not defined")
    
    return fib_sec

if __name__ ==  "__main__":
    config = {
        "specimen": {
            "name": "C307",
            "with_constraint": True
    }}
    
    from utils import dict2Namespace
    print(getFiberSection(dict2Namespace(config)))