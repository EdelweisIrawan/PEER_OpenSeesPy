#!/usr/bin/env python3
"""
找出 RC 橋柱在強度折減 20% 時，各材料（角落鋼筋、核心混凝土、保護層混凝土）的應力與應變。

使用方式:
    python find_degradation.py /path/to/result_folder
    python find_degradation.py /path/to/result_folder --force-source raw
    python find_degradation.py /path/to/result_folder --degradation 0.3
    python find_degradation.py folder1 folder2 folder3 --output results.csv

資料夾內需包含:
    - DispDOF1_c1.out          (節點位移)
    - ReacDOF1_c1.out          (節點反力)
    - {id}_pdelta.csv          (P-delta 修正後的力, 預設使用)
    - corner_rebar_ss.out      (角落鋼筋 stress-strain)
    - core_concrete_ss.out     (核心混凝土 stress-strain)
    - cover_concrete_ss.out    (保護層混凝土 stress-strain)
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

def load_out(path):
    """載入空白分隔的 .out 檔 (Time, col1, col2, ...)"""
    return np.loadtxt(path)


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
    _, sid = find_pdelta_csv(folder)
    if sid:
        return sid
    for f in glob.glob(os.path.join(folder, "*.csv")):
        bn = os.path.basename(f)
        if "_pdelta" not in bn:
            return bn.replace(".csv", "")
    return os.path.basename(folder.rstrip("/"))


def load_force(folder, source="pdelta"):
    """
    載入位移與力的歷時。
    source = "pdelta": 用 P-delta 修正後的力 (推薦)
    source = "raw":    用原始反力 (-ReacDOF1 / 1000)
    回傳 (displacement, force)，單位 mm / kN。
    """
    disp_data = load_out(os.path.join(folder, "DispDOF1_c1.out"))
    displacement = disp_data[:, 1]

    if source == "pdelta":
        pdelta_path, _ = find_pdelta_csv(folder)
        if pdelta_path is None:
            print("[警告] 找不到 *_pdelta.csv，改用原始反力。")
            return load_force(folder, source="raw")
        df = pd.read_csv(pdelta_path)
        force = df["Force_PdeltaCorrected(kN)"].values
    else:
        reac_data = load_out(os.path.join(folder, "ReacDOF1_c1.out"))
        force = -reac_data[:, 1] / 1000.0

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


def load_material(folder, filename):
    """載入材料 stress-strain: [Time, Stress, Strain]"""
    path = os.path.join(folder, filename)
    if not os.path.exists(path):
        return None
    return load_out(path)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

MATERIALS = [
    ("corner_rebar_ss.out",      "角落鋼筋"),
    ("core_concrete_ss.out",     "核心混凝土(圍束)"),
    ("cover_concrete_ss.out",    "保護層混凝土(未圍束)"),
]


def analyze(folder, force_source="pdelta", degradation_ratio=0.2):
    """分析單一試體，回傳結果 dict list"""
    specimen_id = find_specimen_id(folder)
    displacement, force = load_force(folder, source=force_source)

    mat_data = {}
    for fname, label in MATERIALS:
        data = load_material(folder, fname)
        if data is not None:
            mat_data[label] = data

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
            for label, data in mat_data.items():
                row[f"{label} σ (MPa)"] = data[idx, 1]
                row[f"{label} ε"] = data[idx, 2]
        else:
            row["Degradation Step"] = "N/A"
            row["Displacement (mm)"] = "N/A"
            row["Force (kN)"] = "N/A"
            for label in mat_data:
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
        for fname, label in MATERIALS:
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
        help="結果資料夾路徑（可指定多個）",
    )
    parser.add_argument(
        "--force-source",
        choices=["pdelta", "raw"],
        default="pdelta",
        help="力的來源: pdelta (P-Δ修正, 預設) 或 raw (原始反力)",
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
        default=None,
        help="輸出 CSV 檔路徑（可選）",
    )
    args = parser.parse_args()

    all_results = []

    for folder in args.folders:
        if not os.path.isdir(folder):
            print(f"[錯誤] 路徑不存在或不是資料夾: {folder}")
            continue

        required = ["DispDOF1_c1.out"]
        if args.force_source == "raw":
            required.append("ReacDOF1_c1.out")
        missing = [f for f in required if not os.path.exists(os.path.join(folder, f))]
        if missing:
            print(f"[錯誤] {folder} 缺少必要檔案: {', '.join(missing)}")
            continue

        results = analyze(folder, args.force_source, args.degradation)
        all_results.extend(results)
        print_results(results, args.degradation)

    if args.output and all_results:
        df = pd.DataFrame(all_results)
        df.to_csv(args.output, index=False, encoding="utf-8-sig")
        print(f"\n結果已儲存至: {args.output}")


if __name__ == "__main__":
    main()