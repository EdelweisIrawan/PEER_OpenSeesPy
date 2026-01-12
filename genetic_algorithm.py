import os, json, pygad
import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime

from src.unit import *
from src.utils import listNamespace2dict, Namespace2dict, dict2Namespace

from src.visualize import draw_loop

from src.cyclic_loading import run_cyclic_loading_anaylsis, visualize_section_and_component

# root 
root = "Peer"
# id
idx = "R307"

# Read specimen configuration
config = json.load(open(os.path.join(root, 'rectangle.json'), 'r'))
config = listNamespace2dict(config)

config = config[idx]

# args
args = {
    "eleType": 1, # force-based = 1; displacement-based = 2
    "bond_slip": False,
    
    # Concrete model parameters
    "fc": config.materialProperties.concreteStrength,
    "fcc": config.materialProperties.confinedConcrete.fcc,
    "epscc": config.materialProperties.confinedConcrete.epscc,
    "fcu": config.materialProperties.confinedConcrete.fcu,
    "epscu": config.materialProperties.confinedConcrete.epscu,
    
    # Steel model parameters
    "corner_fy": config.materialProperties.longitudinalSteel.corner.yieldStress,
    "intermediate_fy": config.materialProperties.longitudinalSteel.intermediate.yieldStress,
    "b": 0.025, 
    "cR0": 10.0,
    "cR1": 0.95,
    "cR2": 0.15,
    
    # Model setting
    "nDim": 2,
    "nDof": 3,
    "noEle": 1, # Displacement-based element: 1; Force-based element: 4
    "numIntPts": 5, # Displacement-based element: 5; Force-based element: 3
    
    # Genetic Algorithm setting
    "num_generations": 100, 
    "num_parents_mating": 10,
    "sol_per_pop": 10,
    "num_genes": 11, 
    "crossover_type": "two_points",
    "mutation_type": None,
    "gene_space": [
        {"low": config.materialProperties.concreteStrength-10.0, "high": config.materialProperties.concreteStrength+10.0}, # fc
        {"low": config.materialProperties.confinedConcrete.fcc-10.0, "high": config.materialProperties.confinedConcrete.fcc+10.0}, # fcc
        {"low": config.materialProperties.confinedConcrete.epscc-0.001, "high": config.materialProperties.confinedConcrete.epscc+0.001}, # epscc
        {"low": config.materialProperties.confinedConcrete.fcu-10.0, "high": config.materialProperties.confinedConcrete.fcu+10.0}, # fcu
        {"low": config.materialProperties.confinedConcrete.epscc-0.01, "high": config.materialProperties.confinedConcrete.epscc+0.01}, # epscu
        
        {"low": config.materialProperties.longitudinalSteel.corner.yieldStress-100.0, "high": config.materialProperties.longitudinalSteel.corner.yieldStress+100.0}, # corner_fy
        {"low": config.materialProperties.longitudinalSteel.intermediate.yieldStress-100.0, "high": config.materialProperties.longitudinalSteel.intermediate.yieldStress+100.0}, # internediate_fy
        {"low": 0.0, "high": 0.1}, # b
        {"low": 10.0, "high": 20.0}, # cR0
        {"low": 0.0, "high": 1.0}, # cR1
        {"low": 0.0, "high": 1.0}, # cR2
    ],
}

    
def mean_squared_error(y_true, y_pred):
    return np.mean((y_true - y_pred)**2)

def on_generation(ga):
    print("Generation", ga.generations_completed)
    print(ga.population)

def fitness_func(ga_instance, solution, solution_idx):
    # Update the concrete model parameters
    args.fc = solution[0]
    args.fcc = solution[1]
    args.epscc = solution[2]
    args.fcu = solution[3]
    args.epscu = solution[4]
    
    # Update the steel model parameters
    args.corner_fy = solution[5]
    args.intermediate_fy = solution[6]
    args.b = solution[7]
    args.cR0 = solution[8]
    args.cR1 = solution[9]
    args.cR2 = solution[10]
    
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
    with open(os.path.join(result_dir, "args_init.json"), 'w') as f:
        json.dump(args, f, indent=2)
    
    # Change to namespace
    args = dict2Namespace(args)
    
    # Visualize the section and component
    visualize_section_and_component(args, result_dir, config)
    
    
    # disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    
    # Run genetic algorithm
    ga_instance = pygad.GA(num_generations=args.num_generations,
                        num_parents_mating=args.num_parents_mating,
                        sol_per_pop=args.sol_per_pop,
                        num_genes=args.num_genes,
                        crossover_type = args.crossover_type,
                        mutation_type = args.mutation_type,
                        gene_space=args.gene_space,
                        fitness_func=fitness_func,
                        gene_type=[float, 5],)

    ga_instance.run()
    ga_instance.plot_fitness()
    plt.savefig(f"{result_dir}/fitness.png", dpi=300)
    
    solution, solution_fitness, solution_idx = ga_instance.best_solution(ga_instance.last_generation_fitness)
    print(f"Parameters of the best solution : {solution}")
    print(f"Fitness value of the best solution = {solution_fitness}")
    
    # Update the concrete model parameters
    args.fc = solution[0]
    args.fcc = solution[1]
    args.epscc = solution[2]
    args.fcu = solution[3]
    args.epscu = solution[4]
    
    # Update the steel model parameters
    args.corner_fy = solution[5]
    args.intermediate_fy = solution[6]
    args.b = solution[7]
    args.cR0 = solution[8]
    args.cR1 = solution[9]
    args.cR2 = solution[10]
    
    disp_sim, reac_sim, disp_gt, reac_gt = run_cyclic_loading_anaylsis(args, config)
    
    # Plot the results
    draw_loop(config, root, result_dir)
    
    
    # Save final args
    args = Namespace2dict(args)
    with open(os.path.join(result_dir, "args_final.json"), 'w') as f:
        json.dump(args, f, indent=2)