import csv
import sys

def convert(input_path, output_path, lMeasured):
    """
    將 OpenSees 模擬輸出 (Time(s), Displacement(mm), Force(kN))
    轉成 Displacement(mm), Force(kN), Drift(%), Force(MN) 格式
    """
    rows = []
    with open(input_path, 'r') as f:
        reader = csv.DictReader(f)
        for row in reader:
            disp = float(row['Displacement(mm)'])
            force_kn = float(row['Force(kN)'])
            drift = disp / lMeasured * 100
            force_mn = force_kn / 1000.0
            rows.append([disp, force_kn, drift, force_mn])

    with open(output_path, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(['Displacement(mm)', 'Force(kN)', 'Drift(%)', 'Force(MN)'])
        writer.writerows(rows)

    print(f"Converted {len(rows)} rows -> {output_path}")


if __name__ == '__main__':
    # 依你CSV資料庫裡的 lMeasured 欄位設定：
    # c1s: 2500, c1t: 3900, c2s: 2500, c2t: 3900
    specimens = {
        "c1s": ("/Data/home/vicky/PEER_OpenSeesPy/c1s.csv", "c1s_shear_disp.csv", 2500.0),
        "c1t": ("/Data/home/vicky/PEER_OpenSeesPy/c1t.csv", "c1t_shear_disp.csv", 3900.0),
        "c2s": ("/Data/home/vicky/PEER_OpenSeesPy/c2s.csv", "c2s_shear_disp.csv", 2500.0),
        "c2t": ("/Data/home/vicky/PEER_OpenSeesPy/c2t.csv", "c2t_shear_disp.csv", 3900.0),
    }

    for name, (infile, outfile, L) in specimens.items():
        try:
            convert(infile, outfile, L)
        except FileNotFoundError:
            print(f"[跳過] 找不到 {infile}，請確認檔案是否存在")