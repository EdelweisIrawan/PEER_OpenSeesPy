import os
import copy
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


def get_material_config_for_concrete(config):
    """
    material.py 的 defineConcrete 內部直接把 config.fcc/epscc/fcu/epscu/concreteStrength
    當作 Concrete02 的 fpc/epsc0/fpcu/epsU 傳入，但這些欄位在資料庫裡存的是正值，
    跟 Concrete02「壓應力/壓應變一律用負值」的慣例相反。

    因為不想修改 material.py 本身，這裡改成在呼叫 defineConcrete 之前，
    先產生一份 config 的副本，把這幾個混凝土相關欄位轉成負值再傳進去，
    這樣 material.py 內部算出來的 fpc/epsc0/fpcu/epsU 就會自動變成正確的負值，
    而 material.py 裡 `-0.04*fcc` 這種寫法也會因為 fcc 變負值而自動修正成正值的 ft。

    注意：eps0=0.002、epss=0.005 這兩個未圍束混凝土的應變參數是寫死在 material.py
    內部的常數，不是從 config 讀取，這個函式沒辦法修正到它們的正負號，
    這代表未圍束混凝土(matTag=2)的 epsc0/epsU 傳入 Concrete02 時仍然是正值，
    這部分的行為修正必須改 material.py 本身才能完全處理。
    """
    config_mat = copy.deepcopy(config)
    config_mat["concreteStrength"] = -abs(config["concreteStrength"])
    config_mat["fcc"] = -abs(config["fcc"])
    config_mat["epscc"] = -abs(config["epscc"])
    config_mat["fcu"] = -abs(config["fcu"])
    config_mat["epscu"] = -abs(config["epscu"])
    return config_mat


def get_key_fiber_locations(config, transposed=False):
    """
    重現 defineSection 的座標計算，回傳關鍵 fiber 的 (y, z, matTag)
    用於配合 get_fiber_stress_strain 依座標篩選對應fiber (角隅鋼筋用)。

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
        cover_perpendicular = config.parallel_clearCover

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
    用於角隅鋼筋 (座標明確、不易與其他材料混淆)。
    """
    raw = np.array(op.eleResponse(eleId, 'section', secNum, 'fiberData'))

    if n_cols is None:
        for candidate in (5, 4, 6):
            if raw.size % candidate == 0:
                n_cols = candidate
                break
        if n_cols is None:
            raise ValueError(
                f"無法判斷 fiberData 欄位數，raw.size={raw.size}，"
                f"請手動印出 raw 內容確認格式後指定 n_cols"
            )

    fibers = raw.reshape(-1, n_cols)
    dists = np.sqrt((fibers[:, 0] - target_y) ** 2 + (fibers[:, 1] - target_z) ** 2)
    idx = np.argmin(dists)

    stress = fibers[idx, -2]
    strain = fibers[idx, -1]
    return stress, strain


def get_fiber_stress_strain_by_region(eleId, secNum, config, target_material, transposed=False, n_cols=None):
    """
    透過 fiberData 撈出該積分點所有fiber，依照斷面幾何範圍（而非距離最近）
    判斷每根fiber屬於哪個材料區域，取該材料範圍內的代表fiber。
    用於核心混凝土 / 保護層混凝土 (避免跟鄰近材料混淆)。

    target_material: "core_conc" / "cover_conc"
    n_cols: 若已知欄位數可直接傳入，避免每次呼叫都重新猜測（效能考量）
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
        cover_perpendicular = config.parallel_clearCover

    hoopDiameter = config.transverse_diameter

    Bo = width / 2.0
    Do = depth / 2.0
    bs = width - 2.0 * cover_perpendicular - hoopDiameter
    ds = depth - 2.0 * cover_parallel - hoopDiameter
    Bi = bs / 2.0
    Di = ds / 2.0

    raw = np.array(op.eleResponse(eleId, 'section', secNum, 'fiberData'))

    if n_cols is None:
        n_cols = None
        for candidate in (5, 4, 6, 3):
            if raw.size % candidate != 0:
                continue
            test = raw.reshape(-1, candidate)
            y_col, z_col = test[:, 0], test[:, 1]
            if np.all(np.abs(y_col) <= Do + 1e-6) and np.all(np.abs(z_col) <= Bo + 1e-6):
                n_cols = candidate
                break
        if n_cols is None:
            raise ValueError(
                f"無法用任何候選欄位數讓座標落在斷面範圍內, raw.size={raw.size}, "
                f"Do={Do}, Bo={Bo}, 請把 raw[:20] 貼出來人工檢查: {raw[:20]}"
            )

    fibers = raw.reshape(-1, n_cols)
    y_col, z_col = fibers[:, 0], fibers[:, 1]
    stress_col, strain_col = fibers[:, -2], fibers[:, -1]

    is_core_region = (np.abs(y_col) <= Di) & (np.abs(z_col) <= Bi)

    if target_material == "core_conc":
        idx_pool = np.where(is_core_region)[0]
        if len(idx_pool) == 0:
            raise ValueError("找不到落在核心區域內的fiber，請檢查Di/Bi計算")
        dists = y_col[idx_pool] ** 2 + z_col[idx_pool] ** 2
        idx = idx_pool[np.argmin(dists)]

    elif target_material == "cover_conc":
        idx_pool = np.where(~is_core_region)[0]
        if len(idx_pool) == 0:
            raise ValueError("找不到落在保護層區域內的fiber")
        candidate_z = np.abs(z_col[idx_pool] - Bo)
        idx = idx_pool[np.argmin(candidate_z)]

    else:
        raise ValueError(f"未支援的 target_material: {target_material}")

    return stress_col[idx], strain_col[idx]


def run_cyclic_loading_anaylsis(config, drift_ratios=None, cycles_per_drift=None, transposed=False):
    """
    跑反覆側向載重分析，記錄柱底(塑鉸位置)的：
    位移、力、角隅鋼筋應力/應變、核心混凝土應力/應變、未圍束混凝土應力/應變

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
    # 混凝土：不修改 material.py 本身，改成先把 config 裡的混凝土參數轉成負值再傳入，
    # 修正 Concrete02 的壓應力/壓應變正負號慣例問題
    config_for_concrete = get_material_config_for_concrete(config)
    defineConcrete(config_for_concrete)
    defineSteel(config)

    # Define the sections
    fibSec = defineSection(config, transposed=transposed)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Deinfe Element and integration
    defineElements(config.noEle, config.eleType, eleTag, nodeTags, config.numIntPts)
    
    # Define the boundary conditions
    op.fix(nodeTags[0], 1, 1, 1)
    
    # Define the gravity load analysis
    tsTag = 1
    patternTag = 1
    op.timeSeries('Linear', tsTag)
    op.pattern('Plain', patternTag, tsTag)
    op.load(nodeTags[-1], 0.0, -config.axialLoad*1000.0, 0.0)

    op.constraints('Plain')
    op.numberer('Plain')
    op.system('BandGeneral')
    op.test('NormDispIncr', 1.0e-5, 10)

    op.algorithm('Newton')
    
    # Run the gravity load analysis
    numSteps = 10
    dt = 1 / numSteps
    op.integrator('LoadControl', dt)
    op.analysis('Static')

    ok = op.analyze(numSteps)
    if ok == 0:
        print("Gravity Analysis Successful!!")
    else:
        print("Gravity Analysis Failed!!")
    
    op.loadConst('-time', 0.0) # hold gravity constant and restart time
    
    # Define the recorders
    op.recorder('Node', '-file', f'{config.result_dir}/ReacDOF1_c1.out', '-time', '-node', nodeTags[0], '-dof', 1, 2, 3, 'reaction')
    op.recorder('Node', '-file', f'{config.result_dir}/DispDOF1_c1.out', '-time', '-node', nodeTags[-1], '-dof', 1, 2, 3, 'disp')
    
    # Define the cyclic load analysis
    patternTag = 2
    op.loadConst('-time', 0.0)
    op.pattern('Plain', patternTag, tsTag)
    op.load(nodeTags[-1], 1.0, 0.0, 0.0)
    op.wipeAnalysis()
    op.constraints('Plain')
    op.numberer('Plain')
    op.system('BandGeneral')
    op.test('NormDispIncr', 1.0e-10, 50)
    op.algorithm('NewtonLineSearch')
    
    
    # Loading profile —— 自行生成，不再讀取 Peer/processed_csv/{id}.csv
    dofLatLoad = 1

    if drift_ratios is None:
        drift_ratios = [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]
    if cycles_per_drift is None:
        cycles_per_drift = [1] * len(drift_ratios)

    dispIncrProfile = generate_displacement_protocol(
        config.lMeasured, drift_ratios, cycles_per_drift
    )
    
    # ---- 關鍵 fiber 座標與材料標籤 ----
    fiber_loc = get_key_fiber_locations(config, transposed=transposed)
    corner_y, corner_z, corner_mat = fiber_loc["corner_rebar"]

    secNum = 1        # Lobatto積分第1點 = 柱底(塑鉸位置)
    eleId = eleTag[0] # noEle=1時只有一個元素

    # ---- 先確定一次 fiberData 欄位數，避免每步都重新猜測、拖慢速度 ----
    _raw_probe = np.array(op.eleResponse(eleId, 'section', secNum, 'fiberData'))
    _n_cols_confirmed = None
    for candidate in (5, 4, 6, 3):
        if _raw_probe.size % candidate == 0:
            _n_cols_confirmed = candidate
            break
    print(f"[診斷] fiberData 總長度={_raw_probe.size}, 猜測 n_cols={_n_cols_confirmed}, 前20個值={_raw_probe[:20]}")

    # list of displacement, reaction, and 7 physical features
    disp_hist = []
    reac_hist = []
    time_hist = []

    corner_stress_hist, corner_strain_hist = [], []
    core_stress_hist, core_strain_hist = [], []
    cover_stress_hist, cover_strain_hist = [], []
    
    d0  = 0.0
    status = 0
    # Run the cyclic load analysis
    for i in tqdm(range(len(dispIncrProfile)), desc="Cyclic Lateral Load Analysis"):
        d1 = dispIncrProfile[i]
        du = d1 - d0
        numberSteps = 1
        dt = du / numberSteps
        op.integrator('DisplacementControl', nodeTags[-1], dofLatLoad, dt)
        op.analysis('Static')
        status = op.analyze(numberSteps)

        disp_hist.append(op.nodeDisp(nodeTags[-1], 1))
        reac_hist.append(-op.nodeReaction(nodeTags[0], 1)/1000.)
        time_hist.append(op.getTime())

        # ---- 角隅鋼筋應力/應變 (座標最近法) ----
        corner_stress, corner_strain = get_fiber_stress_strain(
            eleId, secNum, corner_y, corner_z, n_cols=_n_cols_confirmed
        )
        corner_strain_hist.append(corner_strain)
        corner_stress_hist.append(corner_stress)

        # ---- 核心混凝土應力/應變 (區域判斷法) ----
        core_stress, core_strain = get_fiber_stress_strain_by_region(
            eleId, secNum, config, "core_conc", transposed=transposed, n_cols=_n_cols_confirmed
        )
        core_strain_hist.append(core_strain)
        core_stress_hist.append(core_stress)

        # ---- 未圍束混凝土應力/應變 (區域判斷法) ----
        cover_stress, cover_strain = get_fiber_stress_strain_by_region(
            eleId, secNum, config, "cover_conc", transposed=transposed, n_cols=_n_cols_confirmed
        )
        cover_strain_hist.append(cover_strain)
        cover_stress_hist.append(cover_stress)

        if status < 0:
            break
        else:
            d0 = d1

    # Save the simulation results into csv (含7個物理量)
    if len(disp_hist) == len(dispIncrProfile):
        df = pd.DataFrame({
            "Time(s)": time_hist,
            "Displacement(mm)": disp_hist,
            "Force(kN)": reac_hist,
            "CornerRebarStress(MPa)": corner_stress_hist,
            "CornerRebarStrain": corner_strain_hist,
            "CoreConcStress(MPa)": core_stress_hist,
            "CoreConcStrain": core_strain_hist,
            "CoverConcStress(MPa)": cover_stress_hist,
            "CoverConcStrain": cover_strain_hist,
        })
        df.to_csv(f"./{config.result_dir}/{config.id}_7features.csv", index=False)
    else:
        print("Simulation Failed!!")
    
    # 不再有實驗 ground truth 可比對
    disp_gt, reac_gt = None, None

    if status != 0:
        disp_hist = np.zeros(len(dispIncrProfile))
        reac_hist = np.zeros(len(dispIncrProfile))
        
    
    
    return disp_hist, reac_hist, disp_gt, reac_gt, status


def visualize_section_and_component(result_dir, config):
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', config.nDim, '-ndf', config.nDof)

    # Define the nodes and elements
    eleTag, nodeTags = defineNodes(config.lMeasured, config.noEle, config.nDim)
    
    # Transformation
    geomTransfTag = 1
    op.geomTransf('Corotational', geomTransfTag)
    
    # Define the materials
    config_for_concrete = get_material_config_for_concrete(config)
    defineConcrete(config_for_concrete)
    defineSteel(config)

    # Define the sections
    fibSec = defineSection(config)
    osv.fib_sec_list_to_cmds(fibSec)
    
    # Define shear force-deformation relationship   
    defineShearSection(config) 
    
    # Draw
    # plt.style.use('dark_background')
    matcolor = ['lightgrey', 'gold', 'r', "w"]
    osv.plot_fiber_section(fibSec, matcolor=matcolor)
    # Draw the lines and rectangle for legend
    legend_elements = [Rectangle((0, 0), 1, 1, color="lightgrey", label='Confined Concrete'), 
                        Rectangle((0, 0), 1, 1, color="gold", label='Unconfined Concrete'), 
                        Line2D([0], [0], linestyle="none", marker="o", markeredgecolor="k", markerfacecolor="r", label='Corner Rebars'),
                        Line2D([0], [0], linestyle="none", marker="o", markeredgecolor="k", markerfacecolor="w", label='Intermediate Rebars'),
                        ]
    
    plt.axis("equal")
    # plt.axis("off")
    plt.title(f"Section of Specimen {config.id}")
    plt.legend(handles=legend_elements, loc="lower center", ncol=4, fancybox=True, shadow=True, bbox_to_anchor=(0.5, -0.25))
    plt.savefig(f"{result_dir}/section.svg", bbox_inches="tight")
    
    
    # Deinfe Element and integration
    defineElements(config.noEle, config.eleType, eleTag, nodeTags, config.numIntPts)
    
    # Draw
    osv.plot_model(fig_wi_he=(5, 15))
    plt.xlabel("Length")
    plt.ylabel("Height")
    plt.title("Undeformed Model")
    plt.savefig(os.path.join(result_dir, "undeformed_model.png"), bbox_inches="tight")