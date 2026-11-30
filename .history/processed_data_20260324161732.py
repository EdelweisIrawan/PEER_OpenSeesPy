import pandas as pd

df = pd.read_csv("/Data/home/vicky/PEER_OpenSeesPy/results/CyclicLoading/R307/2026-03-24_15-46-02/R307.csv")

# 假設欄位名稱
disp = df["Displacement(mm)"]
force = df["Force(kN))"]

# baseline correction
disp = disp - disp.iloc[0]
force = force - force.iloc[0]

new_df = pd.DataFrame({
    "Displacement(mm)": disp,
    "Force(kN)": force
})

new_df.to_csv("clean.csv", index=False)