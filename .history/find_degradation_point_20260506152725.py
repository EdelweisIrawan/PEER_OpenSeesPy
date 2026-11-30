"""
找到遲滯迴圈中強度折減20%的點，並提取對應的纖維應力應變。

使用方式：
    python find_degradation_point.py --result_dir results/CyclicLoading/R315/2024-01-01_00-00-00

需要的檔案（在 result_dir 中）：
    - args.json               : 分析參數
    - DispDOF1_c1.out          : 節點位移歷程
    - ReacDOF1_c1.out          : 節點反力歷程
    - corner_rebar_ss.out      : 角落鋼筋應力應變 (由修改後的分析產生)
    - core_concrete_ss.out     : 核心混凝土應力應變
    - cover_concrete_ss.out    : 保護層混凝土應力應變

以及實驗資料：
    - Peer/processed_csv/{id}.csv
"""

import os
import json
import argparse
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib import rcParams

# 中文字體設定
rcParams['font.sans-serif'] = ['Droid Sans Fallback'] + rcParams['font.sans-serif']
rcParams['axes.unicode_minus'] = False


def find_envelope_peaks(disp, force):
    """
    從遲滯迴圈中提取正向和負向的包絡線峰值點。
    回傳每個半圈的峰值索引。
    """
    pos_peak_indices = []
    neg_peak_indices = []

    # 找到每個半圈的峰值（位移方向反轉的點）
    sign_changes = np.diff(np.sign(np.diff(disp)))
    peak_indices = np.where(sign_changes != 0)[0] + 1

    for idx in peak_indices:
        if disp[idx] > 0:
            pos_peak_indices.append(idx)
        elif disp[idx] < 0:
            neg_peak_indices.append(idx)

    return np.array(pos_peak_indices), np.array(neg_peak_indices)


def find_degradation_point(disp, force, degradation_ratio=0.2):
    """
    找到正向和負向強度折減指定比例時的索引。

    回傳:
        pos_deg_idx: 正向強度折減點的索引 (在原始陣列中)
        neg_deg_idx: 負向強度折減點的索引
        info: dict 包含峰值力、目標力等資訊
    """
    pos_peaks, neg_peaks = find_envelope_peaks(disp, force)

    info = {}

    # === 正向 ===
    pos_deg_idx = None
    if len(pos_peaks) > 0:
        pos_forces = force[pos_peaks]
        F_max_pos = np.max(pos_forces)
        F_target_pos = F_max_pos * (1 - degradation_ratio)
        max_pos_loc = np.argmax(pos_forces)

        info['F_max_pos'] = F_max_pos
        info['F_target_pos'] = F_target_pos

        # 只在達到峰值之後搜尋
        for i in range(max_pos_loc + 1, len(pos_peaks)):
            if pos_forces[i] <= F_target_pos:
                pos_deg_idx = pos_peaks[i]
                break

        # 如果包絡線峰值沒有降到目標值，在峰值後的完整歷程中搜尋
        if pos_deg_idx is None:
            peak_global_idx = pos_peaks[max_pos_loc]
            for i in range(peak_global_idx, len(force)):
                if disp[i] > 0 and force[i] <= F_target_pos:
                    pos_deg_idx = i
                    break

    # === 負向 ===
    neg_deg_idx = None
    if len(neg_peaks) > 0:
        neg_forces = force[neg_peaks]
        F_min_neg = np.min(neg_forces)  # 最大負向力（絕對值最大）
        F_target_neg = F_min_neg * (1 - degradation_ratio)  # 折減後的目標（絕對值較小）
        min_neg_loc = np.argmin(neg_forces)

        info['F_max_neg'] = F_min_neg
        info['F_target_neg'] = F_target_neg

        for i in range(min_neg_loc + 1, len(neg_peaks)):
            if neg_forces[i] >= F_target_neg:  # 負向力絕對值變小
                neg_deg_idx = neg_peaks[i]
                break

        if neg_deg_idx is None:
            peak_global_idx = neg_peaks[min_neg_loc]
            for i in range(peak_global_idx, len(force)):
                if disp[i] < 0 and force[i] >= F_target_neg:
                    neg_deg_idx = i
                    break

    return pos_deg_idx, neg_deg_idx, info


def read_fiber_data(result_dir, filename):
    """讀取 fiber recorder 的輸出檔"""
    filepath = os.path.join(result_dir, filename)
    if not os.path.exists(filepath):
        print(f"  [警告] 找不到檔案: {filepath}")
        return None
    data = pd.read_table(filepath, sep=r"\s+", header=None)
    return data


def plot_hysteresis_with_degradation(disp_sim, force_sim, disp_exp, force_exp,
                                      sim_pos_idx, sim_neg_idx, sim_info,
                                      exp_pos_idx, exp_neg_idx, exp_info,
                                      L, specimen_id, save_path):
    """繪製遲滯迴圈並標記強度折減20%的點"""

    fig, axes = plt.subplots(1, 2, figsize=(16, 6))

    # --- 模擬結果 ---
    ax = axes[0]
    ax.plot(disp_sim, force_sim, color='tab:red', alpha=0.5, linewidth=0.8, label='Simulated')
    ax.set_title(f'Simulated - Specimen {specimen_id}')
    ax.set_xlabel('Displacement (mm)')
    ax.set_ylabel('Base Shear Force (kN)')
    ax.axhline(y=0, color='grey', linewidth=0.5)
    ax.axvline(x=0, color='grey', linewidth=0.5)

    if sim_pos_idx is not None:
        ax.plot(disp_sim[sim_pos_idx], force_sim[sim_pos_idx], 'rv', markersize=12,
                label=f'+20% deg: ({disp_sim[sim_pos_idx]:.1f}mm, {force_sim[sim_pos_idx]:.1f}kN)')
        ax.axhline(y=sim_info.get('F_max_pos', 0), color='red', linestyle=':', alpha=0.4, label=f'F_max+ = {sim_info["F_max_pos"]:.1f} kN')
        ax.axhline(y=sim_info.get('F_target_pos', 0), color='red', linestyle='--', alpha=0.4, label=f'0.8×F_max+ = {sim_info["F_target_pos"]:.1f} kN')

    if sim_neg_idx is not None:
        ax.plot(disp_sim[sim_neg_idx], force_sim[sim_neg_idx], 'b^', markersize=12,
                label=f'-20% deg: ({disp_sim[sim_neg_idx]:.1f}mm, {force_sim[sim_neg_idx]:.1f}kN)')
        ax.axhline(y=sim_info.get('F_max_neg', 0), color='blue', linestyle=':', alpha=0.4, label=f'F_max- = {sim_info["F_max_neg"]:.1f} kN')
        ax.axhline(y=sim_info.get('F_target_neg', 0), color='blue', linestyle='--', alpha=0.4, label=f'0.8×F_max- = {sim_info["F_target_neg"]:.1f} kN')

    ax.legend(fontsize=7, loc='lower left')

    # --- 實驗結果 ---
    ax = axes[1]
    ax.plot(disp_exp, force_exp, color='tab:blue', alpha=0.5, linewidth=0.8, label='Experiment')
    ax.set_title(f'Experiment - Specimen {specimen_id}')
    ax.set_xlabel('Displacement (mm)')
    ax.set_ylabel('Base Shear Force (kN)')
    ax.axhline(y=0, color='grey', linewidth=0.5)
    ax.axvline(x=0, color='grey', linewidth=0.5)

    if exp_pos_idx is not None:
        ax.plot(disp_exp[exp_pos_idx], force_exp[exp_pos_idx], 'rv', markersize=12,
                label=f'+20% deg: ({disp_exp[exp_pos_idx]:.1f}mm, {force_exp[exp_pos_idx]:.1f}kN)')
        ax.axhline(y=exp_info.get('F_max_pos', 0), color='red', linestyle=':', alpha=0.4, label=f'F_max+ = {exp_info["F_max_pos"]:.1f} kN')
        ax.axhline(y=exp_info.get('F_target_pos', 0), color='red', linestyle='--', alpha=0.4, label=f'0.8×F_max+ = {exp_info["F_target_pos"]:.1f} kN')

    if exp_neg_idx is not None:
        ax.plot(disp_exp[exp_neg_idx], force_exp[exp_neg_idx], 'b^', markersize=12,
                label=f'-20% deg: ({disp_exp[exp_neg_idx]:.1f}mm, {force_exp[exp_neg_idx]:.1f}kN)')
        ax.axhline(y=exp_info.get('F_max_neg', 0), color='blue', linestyle=':', alpha=0.4, label=f'F_max- = {exp_info["F_max_neg"]:.1f} kN')
        ax.axhline(y=exp_info.get('F_target_neg', 0), color='blue', linestyle='--', alpha=0.4, label=f'0.8×F_max- = {exp_info["F_target_neg"]:.1f} kN')

    ax.legend(fontsize=7, loc='lower left')

    plt.tight_layout()
    plt.savefig(save_path, dpi=200, bbox_inches='tight')
    plt.close()
    print(f"  遲滯迴圈圖已儲存: {save_path}")


def plot_fiber_at_degradation(result_dir, sim_pos_idx, sim_neg_idx, specimen_id):
    """
    讀取 fiber recorder 資料，並提取強度折減點的應力應變值。
    """
    fiber_files = {
        'corner_rebar':    ('corner_rebar_ss.out',    '角落鋼筋'),
        'core_concrete':   ('core_concrete_ss.out',   '核心混凝土(圍束)'),
        'cover_concrete':  ('cover_concrete_ss.out',  '保護層混凝土(未圍束)'),
    }

    results = {}

    for key, (filename, label) in fiber_files.items():
        data = read_fiber_data(result_dir, filename)
        if data is None:
            continue

        # 格式: col0=Time, col1=stress, col2=strain
        time_arr = data.iloc[:, 0].values
        stress = data.iloc[:, 1].values
        strain = data.iloc[:, 2].values

        result_entry = {'label': label, 'stress_history': stress, 'strain_history': strain}

        if sim_pos_idx is not None and sim_pos_idx < len(stress):
            result_entry['pos_deg_stress'] = stress[sim_pos_idx]
            result_entry['pos_deg_strain'] = strain[sim_pos_idx]

        if sim_neg_idx is not None and sim_neg_idx < len(stress):
            result_entry['neg_deg_stress'] = stress[sim_neg_idx]
            result_entry['neg_deg_strain'] = strain[sim_neg_idx]

        results[key] = result_entry

    # 繪製應力-應變歷程圖，並標記折減點
    if results:
        fig, axes = plt.subplots(1, len(results), figsize=(6 * len(results), 5))
        if len(results) == 1:
            axes = [axes]

        for ax, (key, res) in zip(axes, results.items()):
            ax.plot(res['strain_history'], res['stress_history'],
                    color='grey', alpha=0.5, linewidth=0.6, label='History')

            if 'pos_deg_strain' in res:
                ax.plot(res['pos_deg_strain'], res['pos_deg_stress'], 'rv', markersize=10,
                        label=f'+deg: σ={res["pos_deg_stress"]:.2f}, ε={res["pos_deg_strain"]:.6f}')

            if 'neg_deg_strain' in res:
                ax.plot(res['neg_deg_strain'], res['neg_deg_stress'], 'b^', markersize=10,
                        label=f'-deg: σ={res["neg_deg_stress"]:.2f}, ε={res["neg_deg_strain"]:.6f}')

            ax.set_title(res['label'])
            ax.set_xlabel('Strain')
            ax.set_ylabel('Stress (MPa)')
            ax.legend(fontsize=7)
            ax.axhline(y=0, color='grey', linewidth=0.5)
            ax.axvline(x=0, color='grey', linewidth=0.5)

        plt.tight_layout()
        save_path = os.path.join(result_dir, 'fiber_stress_strain_at_degradation.png')
        plt.savefig(save_path, dpi=200, bbox_inches='tight')
        plt.close()
        print(f"  纖維應力應變圖已儲存: {save_path}")

    return results


def main():
    parser = argparse.ArgumentParser(description="找到強度折減20%的點並提取纖維應力應變")
    parser.add_argument('--result_dir', type=str, required=True, help='分析結果目錄')
    parser.add_argument('--data_root', type=str, default='./Peer', help='實驗資料根目錄')
    parser.add_argument('--degradation', type=float, default=0.2, help='強度折減比例 (預設 0.2 = 20%%)')
    args = parser.parse_args()

    result_dir = args.result_dir
    data_root = args.data_root
    deg_ratio = args.degradation

    # 讀取分析參數
    args_path = os.path.join(result_dir, 'args.json')
    if not os.path.exists(args_path):
        print(f"找不到 {args_path}")
        return

    with open(args_path, 'r') as f:
        config = json.load(f)

    specimen_id = config['id']
    L = float(config['lMeasured'])
    P_kN = float(config['axialLoad'])  # already in kN in the config

    print(f"Specimen: {specimen_id}, L = {L} mm, 強度折減比例 = {deg_ratio*100:.0f}%")
    print("=" * 60)

    # === 讀取模擬結果 ===
    sim_disp_df = pd.read_table(os.path.join(result_dir, 'DispDOF1_c1.out'),
                                 sep=r"\s+", names=["Time", "x", "y", "z"])
    sim_reac_df = pd.read_table(os.path.join(result_dir, 'ReacDOF1_c1.out'),
                                 sep=r"\s+", names=["Time", "x", "y", "z"])
    disp_sim = sim_disp_df["x"].values
    force_sim_raw = -sim_reac_df["x"].values / 1000  # N -> kN, 反號

    # === P-delta 修正 ===
    # Corotational 變換的反力包含 P-delta 效應
    # 實驗報告的力通常已扣除 P*delta/L
    # 優先使用已存在的 P-delta 修正 CSV，否則即時計算
    pdelta_csv = os.path.join(result_dir, f'{specimen_id}_pdelta.csv')
    force_sim = None
    if os.path.exists(pdelta_csv):
        try:
            pdelta_df = pd.read_csv(pdelta_csv)
            if "Force_pdelta_corrected(kN)" in pdelta_df.columns:
                force_sim = pdelta_df["Force_pdelta_corrected(kN)"].values
                print(f"  [P-delta] 使用已計算的修正資料: {pdelta_csv}")
        except Exception:
            pass

    if force_sim is None:
        # 即時計算 P-delta 修正: V_corrected = V_raw + P * delta / L
        force_sim = force_sim_raw + P_kN * disp_sim / L
        print(f"  [P-delta] 即時計算修正: P={P_kN:.1f} kN, L={L:.0f} mm")

    # === 讀取實驗結果 ===
    exp_data = pd.read_csv(os.path.join(data_root, "processed_csv", f"{specimen_id}.csv"))
    disp_exp = exp_data["Displacement(mm)"].values
    force_exp = exp_data["Force(kN)"].values

    # === 找強度折減點 ===
    print("\n--- 模擬結果 (P-delta 修正後) ---")
    sim_pos_idx, sim_neg_idx, sim_info = find_degradation_point(disp_sim, force_sim, deg_ratio)

    if sim_pos_idx is not None:
        print(f"  正向折減點: step={sim_pos_idx}, disp={disp_sim[sim_pos_idx]:.2f} mm, "
              f"drift={disp_sim[sim_pos_idx]/L*100:.2f}%, force={force_sim[sim_pos_idx]:.2f} kN")
    else:
        print("  正向: 未達到強度折減目標")

    if sim_neg_idx is not None:
        print(f"  負向折減點: step={sim_neg_idx}, disp={disp_sim[sim_neg_idx]:.2f} mm, "
              f"drift={disp_sim[sim_neg_idx]/L*100:.2f}%, force={force_sim[sim_neg_idx]:.2f} kN")
    else:
        print("  負向: 未達到強度折減目標")

    print("\n--- 實驗結果 ---")
    exp_pos_idx, exp_neg_idx, exp_info = find_degradation_point(disp_exp, force_exp, deg_ratio)

    if exp_pos_idx is not None:
        print(f"  正向折減點: step={exp_pos_idx}, disp={disp_exp[exp_pos_idx]:.2f} mm, "
              f"drift={disp_exp[exp_pos_idx]/L*100:.2f}%, force={force_exp[exp_pos_idx]:.2f} kN")
    else:
        print("  正向: 未達到強度折減目標")

    if exp_neg_idx is not None:
        print(f"  負向折減點: step={exp_neg_idx}, disp={disp_exp[exp_neg_idx]:.2f} mm, "
              f"drift={disp_exp[exp_neg_idx]/L*100:.2f}%, force={force_exp[exp_neg_idx]:.2f} kN")
    else:
        print("  負向: 未達到強度折減目標")

    # === 繪製遲滯迴圈 + 折減點 ===
    plot_hysteresis_with_degradation(
        disp_sim, force_sim, disp_exp, force_exp,
        sim_pos_idx, sim_neg_idx, sim_info,
        exp_pos_idx, exp_neg_idx, exp_info,
        L, specimen_id,
        save_path=os.path.join(result_dir, 'hysteresis_degradation_20pct.png')
    )

    # === 提取纖維應力應變 ===
    print("\n--- 纖維應力應變 (模擬結果在折減點) ---")
    fiber_results = plot_fiber_at_degradation(result_dir, sim_pos_idx, sim_neg_idx, specimen_id)

    if fiber_results:
        for key, res in fiber_results.items():
            print(f"\n  [{res['label']}]")
            if 'pos_deg_stress' in res:
                print(f"    正向折減點: stress = {res['pos_deg_stress']:.4f} MPa, "
                      f"strain = {res['pos_deg_strain']:.6f}")
            if 'neg_deg_stress' in res:
                print(f"    負向折減點: stress = {res['neg_deg_stress']:.4f} MPa, "
                      f"strain = {res['neg_deg_strain']:.6f}")
    else:
        print("  [提示] 找不到 fiber recorder 的輸出檔。")
        print("  請確認已在分析中加入 fiber recorder（見下方修改說明）。")

    # === 匯出摘要 CSV ===
    summary_rows = []
    for direction, sim_idx, exp_idx in [('positive', sim_pos_idx, exp_pos_idx),
                                         ('negative', sim_neg_idx, exp_neg_idx)]:
        row = {'direction': direction, 'specimen_id': specimen_id}

        if sim_idx is not None:
            row['sim_disp_mm'] = disp_sim[sim_idx]
            row['sim_drift_pct'] = disp_sim[sim_idx] / L * 100
            row['sim_force_kN'] = force_sim[sim_idx]
            row['sim_step'] = sim_idx

        if exp_idx is not None:
            row['exp_disp_mm'] = disp_exp[exp_idx]
            row['exp_drift_pct'] = disp_exp[exp_idx] / L * 100
            row['exp_force_kN'] = force_exp[exp_idx]
            row['exp_step'] = exp_idx

        if fiber_results:
            for key, res in fiber_results.items():
                prefix = key
                if direction == 'positive' and 'pos_deg_stress' in res:
                    row[f'{prefix}_stress'] = res['pos_deg_stress']
                    row[f'{prefix}_strain'] = res['pos_deg_strain']
                elif direction == 'negative' and 'neg_deg_stress' in res:
                    row[f'{prefix}_stress'] = res['neg_deg_stress']
                    row[f'{prefix}_strain'] = res['neg_deg_strain']

        summary_rows.append(row)

    summary_df = pd.DataFrame(summary_rows)
    summary_path = os.path.join(result_dir, 'degradation_summary.csv')
    summary_df.to_csv(summary_path, index=False)
    print(f"\n摘要已儲存: {summary_path}")


if __name__ == '__main__':
    main()