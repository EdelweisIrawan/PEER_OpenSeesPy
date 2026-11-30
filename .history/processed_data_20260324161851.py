import pandas as pd

df = pd.read_csv("/Data/home/vicky/PEER_OpenSeesPy/results/CyclicLoading/RS307/2026-03-24_15-43-01/RS307.csv")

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

new_df.to_csv("RS307.csv", index=False)