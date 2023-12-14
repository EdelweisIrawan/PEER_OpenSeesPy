import os
import shutil
import copy
import json
import importlib
import argparse

from argparse import Namespace
import numpy as np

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

def Namespace2dict(n):
    for k in n.__dict__:
        if n.__dict__[k] is not None and isinstance(n.__dict__[k], Namespace):
            n.__dict__[k] = Namespace2dict(n.__dict__[k])
            
    return vars(n)