# Cyclic Loading Analysis Using Openseespy

This repository conducts cyclic loading analysis on RC columns based on Openseespy.

### Setup

1. **Clone the Repository**: Clone this repository to your local destination.
   ```bash
   git clone <repository-url>
   cd PEER_OpenSeesPy
   ```
2. **Install Dependencies**: Ensure you have the required Python packages installed. You can use the provided environment.yml to set up your environment.
   ```bash
    conda env create -f environment.yml
    conda activate opensees
   ```


### Running the Analysis
To run the cyclic lateral load analysis, use the `run_analysis.py` script. You need to provide a specimen ID as an argument. Please refer to the `Label_Progree.xlsx` to check the available ID.

**Command**
```python run_analysis.py --id <specimen-id>```
**Example**
```python run_analysis.py --id R315```

This command will:

* Read the specimen configuration from `rectangular_w_mander.csv`.
* Create a results directory for the specified specimen.
* Run the cyclic loading analysis.
* Visualize the section and components.


### Results
The results of the analysis will be saved in the `results/CyclicLoading/<specimen-id> `directory, with a timestamp. The results include:

* Displacement and reaction data.
* Visualizations of the loading loops.


### Simulation Details


### Error Handling
If the analysis fails, an error log will be created in the root directory. Check `error.log` for details on what went wrong.


**Feel free to reach out if you have any questions or need further assistance!**