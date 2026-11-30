import os
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from tqdm import tqdm

from src.element import defineNodes, defineElements
from src.material import defineConcrete, defineSteel
from src.section import defineSection, defineShearSection

from src.unit import *

# Import patches and lines from matplotlib
from matplotlib.patches import Rectangle
from matplotlib.lines import Line2D


def generate_displacement_protocol(L, drift_ratios, cycles_per_drift):
    """
    產生位移控制分析用的位移歷程，取代原本從實驗csv讀取的 dispIncrProfile。

    Parameters
    ----------
    L : float
        config.lMeasured，柱淨高 (mm)，用來把 drift ratio 換算成實際位移。
    drift_ratios : list[float]
        位移比排程，單位 %，例如 [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]。
    cycles_per_drift : list[int]
        對應每個 drift ratio 要跑幾圈的迴圈數排程，長度需與 drift_ratios 一致。

    Returns
    -------
    np.ndarray
        位移序列 (mm)，每一圈為 0 -> +target -> 0 -> -target -> 0 的形式。
    """
    assert len(drift_ratios) == len(cycles_per_drift), \
        "drift_ratios 和 cycles_per_drift 長度必須一致"

    disp_profile = []
    for dr, n_cycle in zip(drift_ratios, cycles_per_drift):
        target_disp = dr / 100.0 * L
        for _ in range(n_cycle):
            disp_profile += [target_disp, 0.0, -target_disp, 0.0]
    return np.array(disp_profile)


def run_cyclic_loading_anaylsis(config, drift_ratios=None, cycles_per_drift=None):
    """
    跑反覆側向載重分析，只產生模擬結果，不再讀取/比對實驗數據。

    drift_ratios, cycles_per_drift 若不指定，預設用單迴圈排程
    (0.25% ~ 8%，每個位移比跑1圈)。若要模擬多迴圈試體（例如C2S/C2T），
    請呼叫時自行帶入對應排程。
    """
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', config.nDim, '-ndf', config.nDof)

    # Define the nodes and elements
    eleTag, nodeTags = defineNodes(config.lMeasured, config.noEle, config.nDim)
    
    # Transformation
    geomTransfTag = 1
    op.geomTransf('Corotational', geomTransfTag)
    
    # Define the materials
    defineConcrete(config)
    defineSteel(config) 

    # Define the sections
    fibSec = defineSection(config)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Deinfe Element and integration
    defineElements(config.noEle, config.eleType, eleTag, nodeTags, config.numIntPts)
    
    # Define the boundary conditions