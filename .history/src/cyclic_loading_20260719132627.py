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


def generate_displacement_protocol(L, drift_ratios, cycles_per_drift, steps_per_half_cycle=20):
    """
    產生位移控制分析用的位移歷程，每個轉折點之間切分成多個小步，
    避免 DisplacementControl 一次跳太大導致不收斂。
    """
    assert len(drift_ratios) == len(cycles_per_drift), \
        "drift_ratios 和 cycles_per_drift 長度必須一致"

    disp_profile = []
    prev = 0.0
    for dr, n_cycle in zip(drift_ratios, cycles_per_drift):
        target_disp = dr / 100.0 * L
        for _ in range(n_cycle):
            for target in [target_disp, 0.0, -target_disp, 0.0]:
                steps = np.linspace(prev, target, steps_per_half_cycle + 1)[1:]
                disp_profile.extend(steps.tolist())
                prev = target
    return np.array(disp_profile)


def get_key_fiber_locations(config, transposed=False):
    """
    重現 defineSection 的座標計算，回傳關鍵 fiber 的 (y, z, matTag)
    用於配合 get_fiber_stress_strain 依座標篩選對應fiber。

    Material Tag -> 1: ConfinedConcrete, 2: UnConfinedConcrete, 3: Corner Steel, 4: Intermediate Steel
    """
    if transposed:
        width = config.depth
        depth = config.width
        cover_parallel = config.perpendicular_clearCover
        cover_perpendicular = config.parallel_clearCover
    else:
        width = config.width
        depth = config.depth
        cover_parallel = config.parallel_clearCover
        cover_perpendicular = config.perpendicular_clearCover

    hoopDiameter = config.transverse_diameter
    cornerDiameter = config.longitudinal_corner_diameter

    # --- 角隅鋼筋座標 (取左上角那一根為代表) ---
    corner_y = cover_parallel + hoopDiameter + cornerDiameter / 2.0 - depth / 2.0
    corner_z = cover_perpendicular + hoopDiameter + cornerDiameter / 2.0 - width / 2.0

    # --- 核心混凝土 (圍束) 座標: 斷面形心 ---
    core_y, core_z = 0.0, 0.0

    # --- 保護層混凝土 (未圍束) 座標: 取"側面"cover區塊中點 ---
    Bo = width / 2.0
    bs = width - 2.0 * cover_perpendicular - hoopDiameter
    Bi = bs / 2.0
    cover_y = 0.0
    cover_z = (Bi + Bo) / 2.0   # 落在 Left cover patch 內

    return {
        "corner_rebar": (corner_y, corner_z, 3),
        "core_conc":    (core_y, core_z, 1),
        "cover_conc":   (cover_y, cover_z, 2),
    }


def get_fiber_stress_strain(eleId, secNum, target_y, target_z, n_cols=None):
    """
    透過 fiberData 撈出該積分點所有fiber的原始資料，
    篩選出座標離目標點最近的那一根，回傳 (stress, strain)。

    fiberData 回傳格式是攤平陣列，每根fiber佔 n_cols 欄，常見為:
        [y, z, stress, strain]  (n_cols=4)
    或
        [y, z, area, stress, strain]  (n_cols=5)
    如果不確定，先呼叫一次不指定 n_cols，會印出診斷資訊幫助判斷。
    """
    raw = np.array(op.eleResponse(eleId, 'section', secNum, 'fiberData'))

    if n_cols is None:
        # 嘗試 4 或 5 欄，取能整除長度的那個
        for candidate in (5, 4, 6):
            if raw.size % candidate == 0:
                n_cols = candidate
                break
        if n_cols is None:
            raise ValueError(
                f"無法判斷 fiberData