import numpy as np
from .units.mm_N import *

# Steel
Fy = 420.* MPa
E0 = 200.* GPa
b = 0.01

# Unconfined Concrete
fpc = -317.3 * kgfPercm2
fpcu = fpc*0.1
epsc0 = -0.002
epsU = epsc0*8
lam = 0.2
ft = -fpc/30
Ets = 2*fpc / (epsc0 * 20)



config = {
    "units": "mm_N",
    "specimen": {
        "name": "C307",
        "materials": [
            {
                "Steel02": {                # Longitudinal Steel
                    "tag": 1,
                    "Fy": Fy,   
                    "E0": E0,
                    "b": b
                    }
            },
            {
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
            }
        ],
        "sections": [['section', 'Fiber', 1, '-GJ', 1000000.0], 
                    ['patch', 'rect', 2, 20, 1, 250.0, 375.0, -250.0, -375.0], 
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
        "type": "nonlinearBeamColumn",
        "nips": 10, 
        "integration": "Lobatto",
    }
}

