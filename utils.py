import os
import shutil
import copy
import json
import importlib
import argparse

from argparse import Namespace

def load_config(path):
    config = importlib.import_module(f'config.{path}').config
    return dict2Namespace(config)

max_depth = 0

def dict2Namespace(d):
    global max_depth 
    max_depth += 1
    if max_depth < 2:
        for k, v in d.items():
            if isinstance(v, dict):
                d[k] = dict2Namespace(v)
    return argparse.Namespace(**d)

def Namespace2dict(n):
    for k in n.__dict__:
        if n.__dict__[k] is not None and isinstance(n.__dict__[k], Namespace):
            n.__dict__[k] = Namespace2dict(n.__dict__[k])
            
    return vars(n)

def save_fn(args, result_dir, config):
    c = copy.deepcopy(config)
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
        
    if not os.path.exists(os.path.join(result_dir, "out")):
        os.makedirs(os.path.join(result_dir, "out"))
        
    shutil.copy(f"config/{args.config}.py", os.path.join(result_dir, f"{args.config}.txt"))
        
    # Save args
    with open(os.path.join(result_dir, "args.json"), "w") as f:
        json.dump(vars(args), f, indent=4)
        
    # Save config with json
    with open(os.path.join(result_dir, "config.json"), "w") as f:
        json.dump(Namespace2dict(c), f, indent=4)