import pandas as pd

df = pd.read_csv("/Data/home/vicky/PEER_OpenSeesPy/results/CyclicLoading/RS315/2026-03-24_15-43-09/RS315.csv")

# 假設欄位名稱
disp = df["Displacement(mm)"]
force = df["Force(kN)"]

# baseline correction
disp = disp - disp.iloc[0]
force = force - force.iloc[0]

new_df = pd.DataFrame({
    "Displacement(mm)": disp,
    "Force(kN)": force
})

new_df.to_csv("RS315.csv", index=False)