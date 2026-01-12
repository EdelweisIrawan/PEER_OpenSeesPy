# Cyclic Loading Analysis Using Openseespy

This repository performs cyclic loading analysis on Reinforced Concrete (RC) columns using **OpenSeesPy**. The simulation process serves as the foundation for the study described in ["Physics-guided GAN-based prognostic framework for seismic hysteresis loop and damage pattern in RC bridge columns."](https://www.sciencedirect.com/science/article/pii/S0141029625000586)

For a detailed explanation of the simulation setup and physics-guided approach, please refer to the published article.

## Setup

1. **Clone the Repository**: Clone this repository to your local destination.
   ```bash
   git clone <repository-url>
   cd PEER_OpenSeesPy
   ```
2. **Install Dependencies**: Ensure you have the required Python packages installed. You can use the provided `environment.yml` to set up your environment.
   ```bash
    conda env create -f environment.yml
    conda activate opensees
   ```


## Running the Analysis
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


## Results
The results of the analysis will be saved in the `results/CyclicLoading/<specimen-id> `directory, with a timestamp. The results include:

* Displacement and reaction data.
* Visualizations of the loading loops.


## Simulation Details
This repository utilizes OpenSeesPy, an open-source Python module for the OpenSees finite element framework, to simulate the hysteresis behavior of RC columns.

![model](model.jpg)

* **Model Architecture**
   * **Element Type:** The column is modeled using four beam–column element objects.
   * **Integration:** Deformations are solved using Gaussian-Lobatto integration points.
   * **Section Discretization:** Each integration point utilizes a fiber section to model the axial and flexural behavior through discretization.

* **Section Setting**
   The column cross-section is modeled as a fiber section, allowing for the distributed plasticity analysis of the RC column. The section definition logic is handled dynamically within the `defineSection` function in `src/section.py`, which automates the mesh generation for concrete patches and reinforcement bars.

   ![section](section.jpg)
   * `width`: Sets the cross-section width ($W$).
   * `depth`: Sets the cross-section depth ($D$).
   * `parallel_numberIntermediateBars`: Defines the number of intermediate bars along the vertical edges (depth side). The total number of bars on this face is calculated as $N_{parallel} + 2$ (including corners).
   * `perpendicular_numberIntermediateBars`: Defines the number of intermediate bars along the horizontal edges (width side). The total number of bars on this face is calculated as $N_{perp} + 2$ (including corners).
   * `cornerDiameter`: Sets the diameter for the four corner bars, allowing them to be modeled with distinct properties from the rest of the reinforcement.
   * `intermediateDiameter`: Sets the diameter for all intermediate longitudinal bars distributed between the corners.
   * `cover_parallel`: Specifies the clear cover thickness along the depth axis. This value is used to calculate the core depth: $d_{core} = D - 2 \times \text{cover\_parallel}$.
   * `cover_perpendicular`: Specifies the clear cover thickness along the width axis. This value is used to calculate the core width: $w_{core} = W - 2 \times \text{cover\_perpendicular}$.

* **Material Constitutive Models**
   Uniaxial constitutive models are employed to capture the cyclic behavior of the materials:
   * **Unconfined and Confined Concrete (Concrete02):** 
   Used to depict the behavior of concrete with linear tension softening. It is defined by 7 parameters:
      * Compressive strength ($f'_{pc}$)
      * Strain at maximum strength ($\epsilon_{c0}$)
      * Crushing strength ($f'_{pcu}$)
      * Strain at crushing strength ($\epsilon_{u}$)
      * Ratio between unloading slope at $\epsilon_{u}$ and initial slope ($\lambda$)
      * Tensile strength ($f_{t}$)
      * Tension softening stiffness ($E_{ts}$)

      | Concrete Type | $f'_{pc}$ (kN) | $\epsilon_{c0}$ | $f'_{pcu}$ (kN) | $\epsilon_{u}$ | $\lambda$ | $f_{t}$ (kN) | $E_{ts}$ (MPa) |
      | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
      | **Unconfined** | $f'_{co}$ | 0.002 | 0.0 | 0.005 | 0.1 | $-0.04 f'_{co}$ | $0.02 E_{c}$ |
      | **Confined** | $f'_{cc}$ | $\epsilon_{cc}$ | $f'_{cu}$ | $\epsilon_{cu}$ | 0.1 | $-0.04 f'_{cc}$ | $0.02 E_{c}$ |

      **Variable Definitions:**
      * $f'_{co}$: Maximum strength of unconfined concrete. (from compression test)
      * $f'_{cc}$: Maximum strength of confined concrete. (from mander model)
      * $\epsilon_{cc}$: The strain at $f'_{cc}$. (from mander model)
      * $f'_{cu}$: Ultimate strength of confined concrete when the transverse steel fractures. (from mander model)
      * $\epsilon_{cu}$: The strain at $f'_{cu}$. (from mander model)
      * $E_{c}$: The elastic modulus defined by the expression $12000\sqrt{f'_{cc}}$.


   * **Steel (Steel02):** 
   Used to depict the behavior of reinforcement bars. It is defined by 6 parameters:
      * Yielding strength ($F_{y}$)
      * Initial elastic tangent ($E_{0}$)
      * Strain-hardening ratio ($b$)
      * Transition control parameters ($cR_{0}$, $cR_{1}$, and $cR_{2}$)

      | Steel Type | $F_{y}$ (kN) | $E_{0}$ (MPa) | $b$ | $cR_{0}$ | $cR_{1}$ | $cR_{2}$ |
      | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
      | **Corner** | $f_{ys}$ | 210000 | 0.025 | 18.0 | 0.925 | 0.15 |
      | **Intermediate** | $f_{yi}$ | 210000 | 0.025 | 18.0 | 0.925 | 0.15 |

   The input parameters for unconfined concrete, confined concrete, and longitudinal rebars are derived from material features in the hysteresis database.

* **Shear Model**
In addition to flexural behavior, the shear force–deformation relationship is explicitly defined for each section using:
   * Nominal shear capacity ($V_{n}$)
   * Shear stiffness ($V_{st}$)


**Feel free to reach out if you have any questions or need further assistance!**