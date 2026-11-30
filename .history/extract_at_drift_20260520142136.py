"""
extract_at_drift.py

從模擬結果中提取指定 drift ratio 時的所有狀態值：
  Displacement(mm), Force(kN),
  角落鋼筋 σ (MPa), 角落鋼筋 ε,
  核心混凝土(圍束) σ (MPa), 核心混凝土(圍束) ε,
  保護層混凝土(未圍束) σ (MPa), 保護層混凝土(未圍束) ε

用法:
    python extract_at_drift.py \
        --result_dir results/CyclicLoading/RS307/2024-01-01_00-00-00 \
        --L 2250 \
        --target_dr 4.94 \
        --specimen_id RS307

    # 多個 DR 一次提取：
    python extract_at_drift.py \
        --result_dir results/CyclicLoading/RS307/2024-01-01_00-00-00 \
        --L 2250 \
        --target_dr 4.94 3.0 2.0 1.0 \
        --specimen_id RS307
"""

import argparse
import numpy as np
import pandas as pd
import os


def load_out_file(filepath):
    """讀取 OpenSees recorder 的 .out 檔案"""
    if not os.path.exists(filepath):
        return None
    try:
        return pd.read_table(filepath, sep=r"\s+", header=None).values
    except Exception as e:
        print(f"  Warning: 無法讀取 {filepath}: {e}")
        return None


def interp(values, idx, alpha):
    """在 step idx-1 和 idx 之間做線性內插"""
    if idx == 0 or alpha is None:
        return values[idx]
    return values[idx - 1] + alpha * (values[idx] - values[idx - 1])


def find_crossings(disp_array, target_disp):
    """
    找出位移歷時中所有經過 target_disp 的步驟。
    回傳 list of (step_index, alpha)。
    """
    crossings = []
    for i in range(1, len(disp_array)):
        d0, d1 = disp_array[i - 1], disp_array[i]
        if (d0 <= target_disp <= d1) or (d1 <= target_disp <= d0):
            denom = d1 - d0
            alpha = (target_disp - d0) / denom if abs(denom) > 1e-12 else 0.5
            crossings.append((i, np.clip(alpha, 0.0, 1.0)))
    return crossings


def extract_at_drift(result_dir, L, target_dr, specimen_id=""):
    """
    從模擬結果目錄提取指定 drift ratio 的所有狀態。
    """
    target_pos = target_dr / 100.0 * L
    target_neg = -target_pos

    # --- 節點層級 ---
    disp_raw = load_out_file(os.path.join(result_dir, "DispDOF1_c1.out"))
    reac_raw = load_out_file(os.path.join(result_dir, "ReacDOF1_c1.out"))

    if disp_raw is None or reac_raw is None:
        raise FileNotFoundError(f"找不到 DispDOF1_c1.out 或 ReacDOF1_c1.out: {result_dir}")

    sim_disp  = disp_raw[:, 1]
    sim_force = -reac_raw[:, 1] / 1000.0

    # --- Fiber 層級（對應 cyclic_loading.py 的輸出檔名）---
    corner_raw = load_out_file(os.path.join(result_dir, "corner_rebar_ss.out"))
    core_raw   = load_out_file(os.path.join(result_dir, "core_concrete_ss.out"))
    cover_raw  = load_out_file(os.path.join(result_dir, "cover_concrete_ss.out"))

    has_fiber = corner_raw is not None and core_raw is not None and cover_raw is not None

    if has_fiber:
        corner_stress = corner_raw[:, 1]
        corner_strain = corner_raw[:, 2]
        core_stress   = core_raw[:, 1]
        core_strain   = core_raw[:, 2]
        cover_stress  = cover_raw[:, 1]
        cover_strain  = cover_raw[:, 2]
    else:
        print("  ⚠ Fiber recorder 檔案不完整，只輸出位移和力量。")
        print("    預期檔案: corner_rebar_ss.out, core_concrete_ss.out, cover_concrete_ss.out")

    # --- 搜尋交叉點 ---
    rows = []

    for direction, target_d in [("+", target_pos), ("−", target_neg)]:
        crossings = find_crossings(sim_disp, target_d)

        if not crossings:
            print(f"  找不到 DR = {direction}{target_dr}% 的交叉點 (disp = {target_d:.2f} mm)")
            continue

        for pass_num, (step, alpha) in enumerate(crossings, start=1):
            row = {
                "Specimen":          specimen_id,
                "Direction":         direction,
                "Pass":              pass_num,
                "Step":              step,
                "Displacement(mm)":  round(interp(sim_disp, step, alpha), 4),
                "DriftRatio(%)":     round(interp(sim_disp, step, alpha) / L * 100, 6),
                "Force(kN)":         round(interp(sim_force, step, alpha), 4),
            }

            if has_fiber and step < len(corner_stress):
                row["角落鋼筋 σ (MPa)"]           = round(interp(corner_stress, step, alpha), 4)
                row["角落鋼筋 ε"]                  = round(interp(corner_strain, step, alpha), 8)
                row["核心混凝土(圍束) σ (MPa)"]     = round(interp(core_stress, step, alpha), 4)
                row["核心混凝土(圍束) ε"]            = round(interp(core_strain, step, alpha), 8)
                row["保護層混凝土(未圍束) σ (MPa)"]  = round(interp(cover_stress, step, alpha), 4)
                row["保護層混凝土(未圍束) ε"]         = round(interp(cover_strain, step, alpha), 8)

            rows.append(row)

    return pd.DataFrame(rows)


def print_summary(df, target_dr, L):
    """印出摘要表格"""
    if df.empty:
        print("  沒有找到任何結果。")
        return

    for direction in ["+", "−"]:
        sub = df[df["Direction"] == direction]
        if sub.empty:
            continue

        print(f"\n  方向: {direction}  (共 {len(sub)} 次經過 DR = {target_dr}%)")
        print(f"  {'─' * 120}")

        display_cols = ["Pass", "Step", "Displacement(mm)", "DriftRatio(%)", "Force(kN)"]
        fiber_cols = [c for c in df.columns if "σ" in c or "ε" in c]
        display_cols += fiber_cols
        available = [c for c in display_cols if c in sub.columns]

        with pd.option_context('display.max_columns', None, 'display.width', 200,
                               'display.float_format', lambda x: f'{x:.6f}'):
            print(sub[available].to_string(index=False))

        if len(sub) > 1:
            f_first = sub.iloc[0]["Force(kN)"]
            f_last  = sub.iloc[-1]["Force(kN)"]
            if abs(f_first) > 1e-6:
                deg = (1 - abs(f_last) / abs(f_first)) * 100
                print(f"\n  → 第 1 次: {f_first:.2f} kN → 第 {len(sub)} 次: {f_last:.2f} kN")
                print(f"  → 強度退化: {deg:.1f}%")

        if len(sub) > 0:
            f_max = sub["Force(kN)"].abs().max()
            f_80 = 0.8 * f_max
            degraded = sub[sub["Force(kN)"].abs() <= f_80]
            if not degraded.empty:
                first_deg = degraded.iloc[0]
                print(f"\n  → F_max = {f_max:.2f} kN, 80%×F_max = {f_80:.2f} kN")
                print(f"  → 首次降至 80%: Pass {int(first_deg['Pass'])}, "
                      f"Force = {first_deg['Force(kN)']:.2f} kN")


def main():
    parser = argparse.ArgumentParser(description="從模擬結果提取指定 drift ratio 的狀態")
    parser.add_argument("--result_dir", type=str, required=True, help="模擬結果目錄")
    parser.add_argument("--L", type=float, required=True, help="柱高 (mm)")
    parser.add_argument("--target_dr", type=float, nargs="+", required=True,
                        help="目標 drift ratio (%%), 可輸入多個")
    parser.add_argument("--specimen_id", type=str, default="", help="試體編號")
    parser.add_argument("--output", type=str, default=None, help="輸出 CSV 路徑")
    args = parser.parse_args()

    print(f"{'=' * 80}")
    print(f"  Specimen: {args.specimen_id}  |  L = {args.L} mm")
    print(f"  Result dir: {args.result_dir}")
    print(f"{'=' * 80}")

    all_dfs = []

    for dr in args.target_dr:
        print(f"\n{'─' * 80}")
        print(f"  Target DR = {dr}%  →  displacement = ±{dr / 100 * args.L:.2f} mm")
        print(f"{'─' * 80}")

        df = extract_at_drift(args.result_dir, args.L, dr, args.specimen_id)
        print_summary(df, dr, args.L)
        all_dfs.append(df)

    result = pd.concat(all_dfs, ignore_index=True)

    if args.output is None:
        dr_str = "_".join([str(d) for d in args.target_dr])
        args.output = os.path.join(args.result_dir, f"state_at_DR_{dr_str}.csv")

    result.to_csv(args.output, index=False, encoding="utf-8-sig")
    print(f"\n  ✓ 已儲存: {args.output}")
    print(f"  ✓ 共 {len(result)} 筆資料")


if __name__ == "__main__":
    main()