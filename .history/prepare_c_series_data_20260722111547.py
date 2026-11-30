import pandas as pd
from src.utils import protocolProfile

protocol = [0.25, 0.375, 0.5, 0.75, 1, 1.5, 2, 3, 4, 5, 6, 7, 8]
cycle_single = [1]*13
cycle_multi  = [15,10,10,7,7,5,5,3,2,2,2,2,2]
specs = {
    "c1s": (cycle_single, 2500.0),
    "c1t": (cycle_single, 3900.0),
    "c2s": (cycle_multi,  2500.0),
    "c2t": (cycle_multi,  3900.0),
}
for sid, (cycle, length) in specs.items():
    disp = protocolProfile(protocol, cycle, length=length, incr=0.1)
    df = pd.DataFrame({
        "Displacement(mm)": disp,
        "Force(kN)": [0.0]*len(disp)
    })
    df.to_csv(f"Peer/processed_csv/{sid}.csv", index=False)