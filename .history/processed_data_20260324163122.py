import pandas as pd

df = pd.read_csv("/Data/home/vicky/PEER_OpenSeesPy/Peer/processed_csv/RS615.csv")

# 假設欄位名稱
disp = df["Displacement(mm)"]
force = df["Force(kN)"]

# # baseline correction
# disp = disp - disp.iloc[0]
# force = force - force.iloc[0]

H = 4500

drift = disp / H * 100        # 變成 %
force_MN = force / 1000

new_df = pd.DataFrame({
    "Displacement(mm)": disp,
    "Force(kN)": force,
    "Drift(%)": drift,
    "Force(MN)": force_MN
})

new_df.to_csv("RS615.csv", index=False)