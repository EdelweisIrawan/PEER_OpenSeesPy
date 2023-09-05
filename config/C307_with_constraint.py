import numpy as np
from .units.mm_N import *

# Steel
Fy = 420.* MPa
E0 = 200.* GPa
b = 0.001

# Unconfined Concrete
fpc = -317.3 * kgfPercm2
fpcu = fpc*0.1
epsc0 = -0.002
epsU = epsc0*8
lam = 0.2
ft = -fpc/30
Ets = 2*fpc / (epsc0 * 20)

# Confined Concrete
secType = "R"
fpc = -317.3 * kgfPercm2
Ec = 12000. * ((-fpc)**0.5) * MPa
epscu_type = '-epscu'
epscu_value = -0.03
nu = '-varUB'
L1 = 750.*mm
L2 = 500.*mm
phis = 9.5*mm           # Diameter of the hoop steel.
S = 95.*mm              # Spacing of the hoop steel.
fyh = 451.05* MPa       # Yield strength of the hoop steel.
Es0 = 200.* GPa         # Young's modulus of the hoop steel.
haRatio = 0.0           # hardening ratio of the hoop steel.
mu = 1000.0             # ductivity factor
phiLon = 15.9* mm       # Diameter of the longitudinal steel. (C307:#5, else: #7)
stRatio_type = "-stRatio"
stRatio_value = 0.85

config = {
    "units": "mm_N",
    "specimen": {
        "name": "C307",
        "materials": {
            "Steel02": {                # Longitudinal Steel
                "tag": 1,
                "Fy": Fy,
                "E0": E0,
                "b": b
            },
            "Concrete02": {             # Unconfined Concrete
                "tag": 2,
                "fpc": fpc,
                "fpcu": fpcu,
                "epsc0": epsc0,
                "epsU": epsU,
                "lam": lam,
                "ft": ft,
                "Ets": Ets
            },
            "ConfinedConcrete01": {     # Confined Concrete
                "tag": 3,
                "secType": secType,
                "fpc": fpc,
                "Ec": Ec,
                "epscu_type": epscu_type,
                "epscu_value": epscu_value,
                "nu": nu,
                "L1": L1,
                "L2": L2,
                "phis": phis,
                "S": S,
                "fyh": fyh,
                "Es0": Es0,
                "haRatio": haRatio,
                "mu": mu,
                "phiLon": phiLon,
                "stRatio_type": stRatio_type,
                "stRatio_value": stRatio_value
                
            }
        },
        "sections": [['section', 'Fiber', 1, '-GJ', 1000000.0],
                    ['patch', 'rect', 2, 1, 1, 250.0, 375.0, 226.0, -375.0],
                    ['patch', 'rect', 2, 1, 1, -226.0, 375.0, -250.0, -375.0],
                    ['patch', 'rect', 2, 18, 1, 226.0, 375.0, -226.0, 351.0],
                    ['patch', 'rect', 2, 18, 1, 226.0, -351.0, -226.0, -375.0],
                    ['patch', 'rect', 3, 18, 1, -226.0, 351.0, 226.0, -351.0],
                    ['layer', 'straight', 1, 2, 198.6, -205.0, -330.0, 205.0, -330.0],
                    ['layer', 'straight', 1, 2, 198.6, -205.0, -130.0, 205.0, -130.0],
                    ['layer', 'straight', 1, 2, 198.6, -205.0, 0.0, 205.0, 0.0],
                    ['layer', 'straight', 1, 2, 198.6, -205.0, 130.0, 205.0, 130.0],
                    ['layer', 'straight', 1, 2, 198.6, -205.0, 330.0, 205.0, 330.0],
                    ['layer', 'straight', 1, 2, 198.6, -65.0, -330.0, 65.0, -330.0],
                    ['layer', 'straight', 1, 2, 198.6, -65.0, 330.0, 65.0, 330.0]],        
        "H": 750 * mm,
        "W": 500 * mm,        
        "length": 1500 * mm,
        "with_constraint": False
    },
    "loadProtocol": {
        "Axial": 0.1*fpc*750*500*mm2,
        "Peak": [0.25, 0.375, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0], # Drift Ratio
        "Cycle": [3, 3, 3, 3, 3, 3, 3, 3, 2, 2, 2, 3],
        "dx": 0.01
    },
    "n_nodes": 4,
    "element": {
        "type": "dispBeamColumn",
        "integration": "Lobatto",
        "points": 4
    }
}

