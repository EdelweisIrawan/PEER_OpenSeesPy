import os, json, pygad
import openseespy.opensees as op
import opsvis as osv
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
from datetime import datetime
from tqdm import tqdm

from src.element import defineNodes, defineElements
from src.material import defineConcrete, defineSteel
from src.section import defineSection, defineShearSection

from src.unit import *
from src.utils import listNamespace2dict, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from cyclic_loading import run_cyclic_loading_anaylsis, visualize_section_and_component

# args
args = {
    "eleType": 1, # force-based = 1; displacement-based = 2
    "bond_slip": False,
    "b": 0.025, 
    "cR0": 10.0,
    "cR1": 0.95,
    "cR2": 0.15,
    "nDim": 2,
    "nDof": 3,
    "noEle": 1, # Displacement-based element: 1; Force-based element: 4
    "numIntPts": 5, # Displacement-based element: 5; Force-based element: 3
    
    "num_generations": 100, 
    "num_parents_mating": 10,
    "sol_per_pop": 20,
    "num_genes": 4, # b, cR0, cR1, cR2
    "crossover_type": "single_point",
    "mutation_percent_genes": 10,
    "mutation_type": "random",
    "gene_space": [
        {"low": 0.0, "high": 0.1}, # b
        {"low": 10.0, "high": 20.0}, # cR0
        {"low": 0.0, "high": 1.0}, # cR1
        {"low": 0.0, "high": 1.0}, # cR2
    ],
}

# root 
root = "Peer"
# id
idx = "R307"

# Read specimen configuration
config = json.load(open(os.path.join(root, 'rectangle.json'), 'r'))
config = listNamespace2dict(config)

config = config[idx]

    
def mean_squared_error(y_true, y_pred):
    return np.mean((y_true - y_pred)**2)

def on_generation(ga):
    print("Generation", ga.generations_completed)
    print(ga.population)

def fitness_func(ga_instance, solution, solution_idx):
    args.b = solution[0]
    args.cR0 = solution[1]
    args.cR1 = solution[2]
    args.cR2 = solution[3]
    
    disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    fitness = - mean_squared_error(reac_gt, reac_sim)
    
    return fitness


if __name__ == '__main__':    
    # Create result directory
    result_dir = os.path.join(f"results/CyclicLoading/ID_{config.id}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)
        
    # Save args
    args["config"] = Namespace2dict(config)
    args["result_dir"] = result_dir
    with open(os.path.join(result_dir, "args.json"), 'w') as f:
        json.dump(args, f, indent=2)
    
    # Change to namespace
    args = dict2Namespace(args)
    
    # Visualize the section and component
    visualize_section_and_component(args, result_dir, config)
    
    
    # disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    
    # # Run genetic algorithm
    # ga_instance = pygad.GA(num_generations=args.num_generations,
    #                     num_parents_mating=args.num_parents_mating,
    #                     sol_per_pop=args.sol_per_pop,
    #                     num_genes=args.num_genes,
    #                     crossover_type = args.crossover_type,
    #                     mutation_percent_genes=args.mutation_percent_genes,
    #                     mutation_type = args.mutation_type,
    #                     gene_space=args.gene_space,
    #                     fitness_func=fitness_func,
    #                     gene_type=[float, 3],)

    # ga_instance.run()
    # ga_instance.plot_fitness()
    # plt.savefig(f"{result_dir}/fitness.png", dpi=300)
    
    # solution, solution_fitness, solution_idx = ga_instance.best_solution(ga_instance.last_generation_fitness)
    # print(f"Parameters of the best solution : {solution}")
    # print(f"Fitness value of the best solution = {solution_fitness}")
    
    # args.b = solution[0]
    # args.cR0 = solution[1]
    # args.cR1 = solution[2]
    # args.cR2 = solution[3]
    
    disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    
    # Plot the results
    draw_loop(config, root, result_dir)
    