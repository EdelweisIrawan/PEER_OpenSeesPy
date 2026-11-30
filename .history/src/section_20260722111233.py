import openseespy.opensees as op
import numpy as np


def defineSection(config, transposed=False):
    if transposed:
        width = config.depth
        depth = config.width
        numberOfBars = config.numberOfBars
        cornerDiameter = config.longitudinal_corner_diameter
        intermediateDiameter = config.longitudinal_intermediate_diameter
        n_parallel = config.perpendicular_numberIntermediateBars + 2
        n_perdendicular = config.parallel_numberIntermediateBars + 2
        cover_parallel = config.perpendicular_clearCover
        cover_perpendicular = config.parallel_clearCover
        
    else:
        width = config.width
        depth = config.depth
        numberOfBars = config.numberOfBars
        cornerDiameter = config.longitudinal_corner_diameter
        intermediateDiameter = config.longitudinal_intermediate_diameter
        n_parallel = config.parallel_numberIntermediateBars + 2
        n_perdendicular = config.perpendicular_numberIntermediateBars + 2
        cover_parallel = config.parallel_clearCover
        cover_perpendicular = config.perpendicular_clearCover
    
    hoopDiameter = config.transverse_diameter
    
    # Corner Bars (Left Top, Right Top, Right Bottom, Left Bottom, Left Top,)
    corner_coords = [
        (cover_parallel+hoopDiameter+cornerDiameter//2, cover_perpendicular+hoopDiameter+cornerDiameter//2),
        (depth-cover_parallel-hoopDiameter-cornerDiameter//2, cover_perpendicular+hoopDiameter+cornerDiameter//2), 
        (depth-cover_parallel-hoopDiameter-cornerDiameter//2, width-cover_perpendicular-hoopDiameter-cornerDiameter//2),
        (cover_parallel+hoopDiameter+cornerDiameter//2, width-cover_perpendicular-hoopDiameter-cornerDiameter//2),
        (cover_parallel+hoopDiameter+cornerDiameter//2, cover_perpendicular+hoopDiameter+cornerDiameter//2)
    ]
    
    
    coords = []
    # All Bars (Left Top, Right Top, Right Bottom, Left Bottom)
    for i in range(4):
        if i % 2 == 0: # Top / Bottom
            temp_y = np.linspace(corner_coords[i][0], corner_coords[i+1][0], int(n_perdendicular)) - depth//2
            temp_z = np.ones(temp_y.shape) * (-corner_coords[i][1] + width // 2)
            temp_coords = np.vstack((temp_y, temp_z)).T
            coords.append(temp_coords[1:, ])
        else: # Left / Right
            temp_z = -np.linspace(corner_coords[i][1], corner_coords[i+1][1], int(n_parallel)) + width // 2
            temp_y = np.ones(temp_z.shape) * (corner_coords[i][0] - depth // 2)
            temp_coords = np.vstack((temp_y, temp_z)).T
            coords.append(temp_coords[1:, ])
    
    coords = np.vstack(coords)
    
    if coords.shape[0] == numberOfBars:
        print("Number of bars match!!!")
    elif numberOfBars % coords.shape[0] == 0:
        n = int(numberOfBars // coords.shape[0])
        coords = scaleCoords(coords, n, max(cornerDiameter, intermediateDiameter))
        if coords.shape[0] == numberOfBars:
            print("Number of bars match!!!")
    else:
        raise ValueError("Number of bars does not match!!!")
    
    fibSec = [['section', 'Fiber', 1, '-GJ', 1000000.0],]
    fibSec += defineConcreteFiberSection(width, depth, cover_parallel, cover_perpendicular, transverse_diameter = hoopDiameter)
    fibSec += defineRebarFiberSection(coords, cornerDiameter, intermediateDiameter, n_parallel, n_perdendicular, numberOfBars)
    
    return fibSec


def defineConcreteFiberSection(w, d, cover_para, cover_perd, transverse_diameter=0.0):
    # Material Tag -> 1: ConfinedConcrete, 2: UnConfinedConcrete, 3: Corner Steel, 4: Intermediate Steel
    Bo = w / 2.0
    Do = d / 2.0
    bs = w - 2.0*cover_perd - transverse_diameter
    ds = d - 2.0*cover_para - transverse_diameter
    Bi = bs / 2.0
    Di = ds / 2.0
    
    nfCoreB = 10
    nfCoreD = 25
    nfCoverB = 14
    nfCoverD = 2
    
    fibSec = [
        ['patch', 'rect', 2, nfCoreD, nfCoverD, -Di, Bi, Di, Bo], # Left
        ['patch', 'rect', 2, nfCoreD, nfCoverD, -Di, -Bo, Di, -Bi], # Right
        ['patch', 'rect', 2, nfCoverD, nfCoverB, -Do, -Bo, -Di, Bo], # Top
        ['patch', 'rect', 2, nfCoverD, nfCoverB, Di, -Bo, Do, Bo], # Down
        ['patch', 'rect', 1, nfCoreD, nfCoreB, -Di, -Bi, Di, Bi], # Core
    ]
    return fibSec
    

def defineRebarFiberSection(coords, cornerDiameter, intermediateDiameter, n_parallel, n_perdendicular, numberOfBars):
    # Material Tag -> 1: ConfinedConcrete, 2: UnConfinedConcrete, 3: Corner Steel, 4: Intermediate Steel
    paral_int = n_parallel - 1 # Minus one corner
    perp_int = n_perdendicular - 1 # Minus one corner
    summation = 2 * (paral_int + perp_int)
    n = int(numberOfBars // summation)

    corner_id = []
    for i in range(n):
        corner_id.append((perp_int - 1) + summation * i) # Right Top
        corner_id.append((perp_int - 1) + (paral_int) + summation * i) # Right Bottom
        corner_id.append((perp_int - 1) + (paral_int) + (perp_int) + summation * i) # Left Bottom
        corner_id.append((perp_int - 1) + (paral_int) + (perp_int) + (paral_int) + summation * i) # Right Bottom
        
    fibSec = []
    # patch('circ', matTag, numSubdivCirc, numSubdivRad, y, z, internal radius, external radius, starting-coordinates angles (degrees), ending-coordinates angles (degrees))
    for i in range(int(numberOfBars)):
        if i in corner_id:
            fibSec.append(['patch', 'circ', 3, 1, 1, coords[i, 0], coords[i, 1], 0, cornerDiameter/2, 0, 360])
        else:  
            fibSec.append(['patch', 'circ', 4, 1, 1, coords[i, 0], coords[i, 1], 0, intermediateDiameter/2, 0, 360])
    return fibSec
        

def defineShearSection(config):
    vn = config.Vn
    vst = config.Vst
    # uniaxialMaterial('Steel01', matTag, Fy, E0, b, a1, a2, a3, a4)
    op.uniaxialMaterial('Steel01', 8, vn, vst, 1.0e-3)
    op.section('Aggregator', 2, 8, "Vy", "-section", 1)

def scaleCoords(coords, n, bar_diameter):
    temp_coords = coords.copy()
    new_coords = [coords]
    w = coords[:, 0].max() - coords[:, 0].min()
    h = coords[:, 1].max() - coords[:, 1].min()
    for i in range(n-1):
        new_w = w - 2 * (i+1) * bar_diameter
        new_h = h - 2 * (i+1) * bar_diameter
        temp_coords[:, 0] = coords[:, 0]* new_w / w
        temp_coords[:, 1] = coords[:, 1]* new_h / h
        new_coords.append(temp_coords)
    
    return np.vstack(new_coords)

def locate_key_fibers(fibSec):
    """
    從 fibSec 找出三個關鍵材料的座標 (y, z)：
    matTag 1=圍束核心混凝土, 2=未圍束保護層, 3=角落鋼筋
    """
    corner_loc = None
    core_loc = None
    cover_loc = None
    for cmd in fibSec:
        if cmd[0] == 'patch' and cmd[1] == 'circ' and cmd[2] == 3 and corner_loc is None:
            # ['patch','circ',matTag,numSubdivCirc,numSubdivRad,y,z,intR,extR,ang1,ang2]
            corner_loc = (cmd[5], cmd[6])
        elif cmd[0] == 'patch' and cmd[1] == 'rect' and cmd[2] == 1:
            # ['patch','rect',1,nfCoreD,nfCoreB,yI,zI,yJ,zJ] -> 核心邊緣 (yJ=Di)
            core_loc = (cmd[7], 0.0)
        elif cmd[0] == 'patch' and cmd[1] == 'rect' and cmd[2] == 2:
            # 保護層有4塊patch(Left/Right/Top/Down)，取yJ最大的那塊(Down, yJ=Do)當最外緣纖維
            if cover_loc is None or cmd[7] > cover_loc[0]:
                cover_loc = (cmd[7], 0.0)
    return corner_loc, core_loc, cover_loc