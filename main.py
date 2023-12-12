import os, json
import openseespy.opensees as op
import opsvis as osv
import pandas as pd
from datetime import datetime

from unit import *
from utils import list2Namespace

eleType = 1 # force-based = 1; displacement-based = 2


if __name__ == '__main__':
    # Read specimen configuration
    config = json.load(open('Peer/rectangle.json', 'r'))
    config = list2Namespace(config)
    
    config = config[-5]
    
    # Define the model
    op.wipe()
    op.model('basic', '-ndm', 2, '-ndf', 3)
    
    # Create result directory
    result_dir = os.path.join(f"results/ID_{config.id}", datetime.now().strftime("%Y-%m-%d_%H-%M-%S"))
    if not os.path.exists(result_dir):
        os.makedirs(result_dir)

    # Define the nodes 
    
    
    # Define the materials
    
    # Define the sections
    
    # Define the elements
    
    # Define the boundary conditions
    
    # Define the recorders
    
    # Define the gravity load analysis
    
    # Run the gravity load analysis
    
    # Define the cyclic load analysis
    
    # Run the cyclic load analysis
    
    # Plot the results