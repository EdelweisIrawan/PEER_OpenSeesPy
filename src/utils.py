import importlib, glob, json, os
import argparse
import pandas as pd
from argparse import Namespace
import numpy as np

class NumpyEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, np.integer):
            return int(obj)
        if isinstance(obj, np.floating):
            return float(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NumpyEncoder, self).default(obj)

def dispProfileWithHist(displacementHist, incr=0.1):
    peakHist = np.array([0.0])
    peak = np.diff(np.sign(np.diff(displacementHist))).nonzero()[0] + 1    
    peakHist = np.append(peakHist, displacementHist[peak])
    peakHist = np.append(peakHist, np.array([0.0]))
    return dispProfile(peakHist, incr)

def dispProfile(dispPeakHist, incr=0.1):
    dispIncHist = np.array([])
    for i in range(dispPeakHist.shape[0]-1):
        if dispPeakHist[i+1] > dispPeakHist[i]:
            incrModified = incr
        else:
            incrModified = -incr
        
        IncrHist = np.arange(dispPeakHist[i], dispPeakHist[i+1], incrModified)
        dispIncHist = np.append(dispIncHist, IncrHist)
    
    dispIncHist = np.append(dispIncHist, np.array([0.0]))
    return dispIncHist

def protocolProfile(protocol, cycle, length, incr=0.1):
    dispPeakHist = np.array([0.0])
    for l, c in zip(protocol, cycle):
        for i in range(c):
            dispPeakHist = np.append(dispPeakHist, np.array([l, -l])/100*length)

    dispPeakHist = np.append(dispPeakHist, np.array([0.0]))
    print("The displacement history: \n", dispPeakHist)
    dispIncHist = dispProfile(dispPeakHist, incr)
        
    return dispIncHist

def load_config(path):
    config = importlib.import_module(f'config.{path}').config
    return dict2Namespace(config)

def dict2Namespace(d):
    for k, v in d.items():
        if isinstance(v, dict):
            d[k] = dict2Namespace(v)
    return argparse.Namespace(**d)

def list2Namespace(l):
    new = []
    for i in l:
        new.append(dict2Namespace(i))
    return new

def listNamespace2dict(l):
    l = list2Namespace(l)
    new = {}
    for i in l:
        new[i.id] = i
    return new

def Namespace2dict(n):
    new = Namespace(**vars(n))
    for k in new.__dict__:
        if new.__dict__[k] is not None and isinstance(new.__dict__[k], Namespace):
            new.__dict__[k] = Namespace2dict(new.__dict__[k])
            
    return vars(new)


def read_loop_withGT(result_dir):
    args = json.load(open(f'{result_dir}/args.json', 'r'))
    idx = args["config"]["id"]
    test_data = pd.read_csv(os.path.join("Peer", "csv", f"{idx}.csv"))
    test_disp = test_data["Displacement(mm)"].values
    test_shear = test_data["Force(kN)"].values
    L = args["config"]["geometry"]["lMeasured"]
    
    disp = pd.read_csv(f'{result_dir}/DispDOF1_c1.out', sep=" ", names=["Time", "x", "y", "z"])
    reac = pd.read_csv(f'{result_dir}/ReacDOF1_c1.out', sep=" ", names=["Time", "x", "y", "z"])
    return disp["x"], reac["x"], test_disp, test_shear, L