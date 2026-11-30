"""
診斷腳本：檢查 P-delta 效應對強度退化的影響
用法：python diagnose_pdelta.py --result_dir results/CyclicLoading/RS615/2026-05-06_15-12-20
"""
import os, json, argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib import rcParams

rcParams['font.sans-serif'] = ['Droid Sans Fallback'] + rcParams['font.sans-serif']
rcParams['axes.unicode_minus'] = False

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--result_dir', type=str, required=True)
    parser.add_argument('--data_root', type=str, default='./Peer')
    args = parser.parse_args()

    result_dir = args.result_dir

    # 讀取參數
    with open(os.path.join(result_dir, 'args.json'), 'r') as f:
        config = json.load(f)

    specimen_id = config['id']
    L = float(config['lMeasured'])
    P = float(config['axialLoad']) * 1000.0  # kN -> N
    width = float(config['width'])
    depth = float(config['depth'])

    print(f"Specimen: {specimen_id}")
    print(f"L = {L:.0f} mm")
    print(f"Axial Load P = {P:.0f} N = {P/1000:.1f} kN")
    print(f"Section: {width:.0f} x {depth:.0f} mm")
    print(f"Aspect ratio L/D = {L/max(width,depth):.1f}")
    print(f"Axial load ratio P/(fc*Ag) = {P/(float(config['concreteStrength'])*width*depth)*100:.2f}%")
    print("=" * 60)

    # 讀取模擬結果
    sim_disp = pd.read_table(os.path.join(result_dir, 'DispDOF1_c1.out'),
                              sep=r"\s+", names=["Time", "x", "y", "z"])
    sim_reac = pd.read_table(os.path.join(result_dir, 'ReacDOF1_c1.out'),
                              sep=r"\s+", names=["Time", "x", "y", "z"])

    disp = sim_disp["x"].values
    force_raw = -sim_reac["x"].values / 1000  # N -> kN

    # P-delta 修正：V_corrected = V_raw + P * delta / L
    # 當使用 Corotational transformation 時，反力已包含 P-delta 效應
    # 實驗中通常會報告修正後的力（扣除 P-delta 分量）
    P_kN = P / 1000.0
    force_pdelta_corrected = force_raw + P_kN * disp / L

    print(f"\n--- P-delta 效應分析 ---")
    print(f"在 disp = 125 mm (drift 2.8%) 時:")
    idx_125 = np.argmin(np.abs(disp - 125))
    pdelta_at_125 = P_kN * 125 / L
    print(f"  P-delta 分量 = P*delta/L = {P_kN:.1f} * 125 / {L:.0f} = {pdelta_at_125:.1f} kN")
    print(f"  原始反力 = {force_raw[idx_125]:.1f} kN")
    print(f"  修正後反力 = {force_pdelta_corrected[idx_125]:.1f} kN")

    print(f"\n在 disp = 350 mm (drift 7.8%) 時:")
    idx_350 = np.argmin(np.abs(disp - 350))
    pdelta_at_350 = P_kN * 350 / L
    print(f"  P-delta 分量 = P*delta/L = {P_kN:.1f} * 350 / {L:.0f} = {pdelta_at_350:.1f} kN")
    print(f"  原始反力 = {force_raw[idx_350]:.1f} kN")
    print(f"  修正後反力 = {force_pdelta_corrected[idx_350]:.1f} kN")

    # 讀取實驗結果
    exp_data = pd.read_csv(os.path.join(args.data_root, "processed_csv", f"{specimen_id}.csv"))
    disp_exp = exp_data["Displacement(mm)"].values
    force_exp = exp_data["Force(kN)"].values

    # 繪圖比較
    fig, axes = plt.subplots(1, 3, figsize=(20, 6))

    # 1. 原始模擬 vs 實驗
    ax = axes[0]
    ax.plot(disp, force_raw, color='tab:red', alpha=0.5, linewidth=0.8, label='Simulated (raw)')
    ax.plot(disp_exp, force_exp, color='tab:blue', alpha=0.5, linewidth=0.8, label='Experiment')
    ax.set_title('原始反力 vs 實驗')
    ax.set_xlabel('Displacement (mm)')
    ax.set_ylabel('Base Shear Force (kN)')
    ax.legend(fontsize=8)
    ax.axhline(y=0, color='grey', linewidth=0.5)

    # 2. P-delta 修正後 vs 實驗
    ax = axes[1]
    ax.plot(disp, force_pdelta_corrected, color='tab:green', alpha=0.5, linewidth=0.8, label='Simulated (P-delta corrected)')
    ax.plot(disp_exp, force_exp, color='tab:blue', alpha=0.5, linewidth=0.8, label='Experiment')
    ax.set_title('P-delta 修正後 vs 實驗')
    ax.set_xlabel('Displacement (mm)')
    ax.set_ylabel('Base Shear Force (kN)')
    ax.legend(fontsize=8)
    ax.axhline(y=0, color='grey', linewidth=0.5)

    # 3. P-delta 分量
    ax = axes[2]
    pdelta_component = P_kN * disp / L
    ax.plot(disp, pdelta_component, color='tab:orange', linewidth=1, label='P-delta component (P*δ/L)')
    ax.plot(disp, force_raw, color='tab:red', alpha=0.3, linewidth=0.8, label='Raw reaction')
    ax.set_title('P-delta 分量大小')
    ax.set_xlabel('Displacement (mm)')
    ax.set_ylabel('Force (kN)')
    ax.legend(fontsize=8)
    ax.axhline(y=0, color='grey', linewidth=0.5)

    plt.tight_layout()
    save_path = os.path.join(result_dir, 'pdelta_diagnosis.png')
    plt.savefig(save_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"\n圖已儲存: {save_path}")

    # 用修正後的力重新找折減點
    from find_degradation_point import find_degradation_point

    print("\n--- 使用 P-delta 修正後的力重新計算折減點 ---")
    pos_idx, neg_idx, info = find_degradation_point(disp, force_pdelta_corrected, 0.2)
    if pos_idx is not None:
        print(f"  正向折減點: disp={disp[pos_idx]:.1f} mm, drift={disp[pos_idx]/L*100:.2f}%, force={force_pdelta_corrected[pos_idx]:.1f} kN")
    else:
        print(f"  正向: 修正後未達到 20% 強度折減！")
    if neg_idx is not None:
        print(f"  負向折減點: disp={disp[neg_idx]:.1f} mm, drift={disp[neg_idx]/L*100:.2f}%, force={force_pdelta_corrected[neg_idx]:.1f} kN")
    else:
        print(f"  負向: 修正後未達到 20% 強度折減！")

    # 儲存修正後的結果
    df_corrected = pd.DataFrame({
        "Displacement(mm)": disp,
        "Force_raw(kN)": force_raw,
        "Force_pdelta_corrected(kN)": force_pdelta_corrected,
        "Pdelta_component(kN)": P_kN * disp / L
    })
    csv_path = os.path.join(result_dir, f'{specimen_id}_pdelta.csv')
    df_corrected.to_csv(csv_path, index=False)
    print(f"\nP-delta 修正資料已儲存: {csv_path}")


if __name__ == '__main__':
    main()