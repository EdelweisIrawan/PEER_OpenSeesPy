#!/usr/bin/env python3
"""
找出 RC 橋柱在強度折減 20% 時，各材料（角落鋼筋、核心混凝土、保護層混凝土）的應力與應變。

使用方式:
    python find_degradation.py /path/to/result_folder
    python find_degradation.py /path/to/result_folder --force-source raw
    python find_degradation.py /path/to/result_folder --degradation 0.3
    python find_degradation.py folder1 folder2 folder3 --output results.csv

資料夾內需包含:
    - {id}_7features.csv       (Displacement, Force, 各材料應力應變全部在同一檔案內)
    - {id}_pdelta.csv          (可選, P-delta 修正後的力；若要用 --force-source pdelta 才需要)
"""

import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def find_features_csv(folder):
    """自動找到 *_7features.csv，回傳路徑與試體 ID"""
    pattern = os.path.join(folder, "*_7features.csv")
    matches = glob.glob(pattern)
    if len(matches) == 0:
        return None, None
    path = matches[0]
    basename = os.path.basename(path)
    specimen_id = basename.replace("_7features.csv", "")
    return path, specimen_id


def find_pdelta_csv(folder):
    """自動找到 *_pdelta.csv，回傳路徑與試體 ID"""
    pattern = os.path.join(folder, "*_pdelta.csv")
    matches = glob.glob(pattern)
    if len(matches) == 0:
        return None, None
    path = matches[0]
    basename = os.path.basename(path)
    specimen_id = basename.replace("_pdelta.csv", "")
    return path, specimen_id


def find_specimen_id(folder):
    """從資料夾裡的 csv 檔名推斷試體 ID"""
    _, sid = find_features_csv(folder)
    if sid:
        return sid
    _, sid = find_pdelta_csv(folder)
    if sid:
        return sid
    return os.path.basename(folder.rstrip("/"))


def load_features_df(folder):
    """載入 {id}_7features.csv，回傳整個 DataFrame"""
    path, _ = find_features_csv(folder)
    if path is None:
        raise FileNotFoundError(f"在 {folder} 找不到 *_7features.csv")
    return pd.read_csv(path)


def load_force(folder, features_df, source="raw"):
    """
    載入位移與力的歷時。
    source = "raw":    用 7features.csv 裡的 Force(kN) 欄位 (推薦，預設)
    source = "pdelta": 用 P-delta 修正後的力 (若有另外產生 *_pdelta.csv)
    回傳 (displacement, force)，單位 mm / kN。
    """
    displacement = features_df["Displacement(mm)"].values

    if source == "pdelta":
        pdelta_path, _ = find_pdelta_csv(folder)
        if pdelta_path is None:
            print("[警告] 找不到 *_pdelta.csv，改用 7features.csv 內的原始力。")
            force = features_df["Force(kN)"].values
        else:
            df = pd.read_csv(pdelta_path)
            force = df["Force_PdeltaCorrected(kN)"].values
    else:
        force = features_df["Force(kN)"].values

    return displacement, force


def find_degradation_index(force, displacement, degradation_ratio, direction):
    """
    找到強度折減點的 index。
    direction: "pos" 或 "neg"
    degradation_ratio: 折減比例，例如 0.2 代表降到 0.8×F_max

    邏輯：在達到峰值之後，於同方向位移的半迴圈中，
    力首次降至 (1 - degradation_ratio) × F_max 的步數。
    """
    retain = 1.0 - degradation_ratio

    if direction == "pos":
        f_peak = np.max(force)
        idx_peak = np.argmax(force)
        threshold = retain * f_peak
        mask = (force[idx_peak:] <= threshold) & (displacement[idx_peak:] > 0)
    else:
        f_peak = np.min(force)
        idx_peak = np.argmin(force)
        threshold = retain * f_peak
        mask = (force[idx_peak:] >= threshold) & (displacement[idx_peak:] < 0)

    candidates = np.where(mask)[0]
    if len(candidates) == 0:
        return None, f_peak, threshold
    return candidates[0] + idx_peak, f_peak, threshold


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

# 對應 7features.csv 裡的欄位名稱 -> 顯示用中文標籤
MATERIALS = [
    ("CornerRebarStress(MPa)", "CornerRebarStrain",  "角落鋼筋"),
    ("CoreConcStress(MPa)",    "CoreConcStrain",      "核心混凝土(圍束)"),
    ("CoverConcStress(MPa)",   "CoverConcStrain",     "保護層混凝土(未圍束)"),
]


def analyze(folder, force_source="raw", degradation_ratio=0.2):
    """分析單一試體，回傳結果 dict list"""
    features_df = load_features_df(folder)
    specimen_id = find_specimen_id(folder)
    displacement, force = load_force(folder, features_df, source=force_source)

    results = []

    for dir_label, direction in [("正向(+)", "pos"), ("負向(-)", "neg")]:
        idx, f_peak, threshold = find_degradation_index(
            force, displacement, degradation_ratio, direction
        )

        row = {
            "Specimen": specimen_id,
            "Direction": dir_label,
            "F_max (kN)": f_peak,
            f"{1-degradation_ratio:.0%}×F_max (kN)": threshold,
        }

        if idx is not None:
            row["Degradation Step"] = idx
            row["Displacement (mm)"] = displacement[idx]
            row["Force (kN)"] = force[idx]
            for stress_col, strain_col, label in MATERIALS:
                if stress_col in features_df.columns:
                    row[f"{label} σ (MPa)"] = features_df[stress_col].iloc[idx]
                    row[f"{label} ε"] = features_df[strain_col].iloc[idx]
                else:
                    row[f"{label} σ (MPa)"] = "N/A"
                    row[f"{label} ε"] = "N/A"
        else:
            row["Degradation Step"] = "N/A"
            row["Displacement (mm)"] = "N/A"
            row["Force (kN)"] = "N/A"
            for _, _, label in MATERIALS:
                row[f"{label} σ (MPa)"] = "N/A"
                row[f"{label} ε"] = "N/A"

        results.append(row)

    return results


def print_results(results, degradation_ratio):
    """印出結果"""
    for r in results:
        specimen = r["Specimen"]
        direction = r["Direction"]
        print(f"\n{'='*60}")
        print(f"  試體: {specimen}  |  方向: {direction}")
        print(f"{'='*60}")
        print(f"  F_max             = {r['F_max (kN)']:>10.2f} kN")
        retain_key = f"{1-degradation_ratio:.0%}×F_max (kN)"
        print(f"  {1-degradation_ratio:.0%}×F_max          = {r[retain_key]:>10.2f} kN")

        if r["Degradation Step"] == "N/A":
            print(f"  ** 未達到 {degradation_ratio:.0%} 強度折減 **")
            continue

        print(f"  折減點步數        = {r['Degradation Step']}")
        print(f"  位移              = {r['Displacement (mm)']:>10.2f} mm")
        print(f"  剪力              = {r['Force (kN)']:>10.2f} kN")
        print(f"  {'─'*56}")
        print(f"  {'材料':<20s} {'σ (MPa)':>12s} {'ε':>14s}")
        print(f"  {'─'*56}")
        for _, _, label in MATERIALS:
            s_key = f"{label} σ (MPa)"
            e_key = f"{label} ε"
            if s_key in r and r[s_key] != "N/A":
                print(f"  {label:<20s} {r[s_key]:>12.2f} {r[e_key]:>14.6f}")


def main():
    parser = argparse.ArgumentParser(
        description="找出 RC 橋柱強度折減時各材料的應力與應變",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    parser.add_argument(
        "folders",
        nargs="+",
        help="結果資料夾路徑（可指定多個，例如四個試體的資料夾）",
    )
    parser.add_argument(
        "--force-source",
        choices=["raw", "pdelta"],
        default="raw",
        help="力的來源: raw (7features.csv 內的 Force(kN), 預設) 或 pdelta (P-Δ修正CSV)",
    )
    parser.add_argument(
        "--degradation",
        type=float,
        default=0.2,
        help="強度折減比例 (預設 0.2 = 20%%)",
    )
    parser.add_argument(
        "--output",
        type=str,
        default="degradation_results.csv",   # 改成有預設檔名，不用每次都手動指定
        help="輸出 CSV 檔路徑 (預設 degradation_results.csv)",
    )
    args = parser.parse_args()

    all_results = []
    failed_folders = []

    for folder in args.folders:
        if not os.path.isdir(folder):
            print(f"[錯誤] 路徑不存在或不是資料夾: {folder}")
            failed_folders.append(folder)
            continue

        features_path, _ = find_features_csv(folder)
        if features_path is None:
            print(f"[錯誤] {folder} 找不到 *_7features.csv")
            failed_folders.append(folder)
            continue

        try:
            results = analyze(folder, args.force_source, args.degradation)
        except Exception as e:
            print(f"[錯誤] 分析 {folder} 時發生問題: {e}")
            failed_folders.append(folder)
            continue

        all_results.extend(results)
        print_results(results, args.degradation)

    if all_results:
        df = pd.DataFrame(all_results)
        df.to_csv(args.output, index=False, encoding="utf-8-sig")
        print(f"\n{'='*60}")
        print(f"共 {len(args.folders) - len(failed_folders)}/{len(args.folders)} 個試體分析成功")
        print(f"結果已合併儲存至: {args.output}")
        print(f"{'='*60}")
    else:
        print("\n[錯誤] 沒有任何試體分析成功，未產生輸出檔案。")

    if failed_folders:
        print(f"\n以下資料夾分析失敗: {failed_folders}")

if __name__ == "__main__":
    main()