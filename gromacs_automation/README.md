# Gromacs Automation Script

This script automates the standard Molecular Dynamics (MD) simulation workflow using Gromacs.

## Prerequisites

- **Gromacs** must be installed and the `gmx` command must be available in your system's PATH.
- **Python 3** is required to run the script.

## Directory Structure

- `run_gromacs.py`: The main Python script.
- `mdp/`: Directory containing the Molecular Dynamics Parameter (.mdp) files used for different stages of the simulation.
    - `ions.mdp`: For ion generation.
    - `minim.mdp`: For energy minimization.
    - `nvt.mdp`: For NVT equilibration.
    - `npt.mdp`: For NPT equilibration.
    - `md.mdp`: For production MD.

## Usage

Run the script by providing the path to your starting PDB file:

```bash
python3 gromacs_automation/run_gromacs.py your_protein.pdb
```

### Options

- `--dry-run`: Prints the Gromacs commands that would be executed without actually running them. Useful for verifying the workflow.
- `--mdp_dir`: Specify a custom directory for `.mdp` files (default is `mdp/` relative to the script).
- `--sol_group`: Specify the Gromacs group number for solvent to be replaced by ions (default is 13).

```bash
python3 gromacs_automation/run_gromacs.py your_protein.pdb --dry-run
```

## Workflow Steps

1.  **Topology Generation**: `gmx pdb2gmx -ff oplsaa -water spce`
2.  **Box Definition**: `gmx editconf`
3.  **Solvation**: `gmx solvate`
4.  **Ion Addition**: `gmx genion` (Replaces solvent molecules with ions to neutralize the system).
5.  **Energy Minimization**: `gmx grompp` & `gmx mdrun` (Steepest descent).
6.  **NVT Equilibration**: `gmx grompp` & `gmx mdrun` (Temperature coupling).
7.  **NPT Equilibration**: `gmx grompp` & `gmx mdrun` (Pressure coupling).
8.  **Production MD**: `gmx grompp` & `gmx mdrun`.

## customization

You can modify the `.mdp` files in the `mdp/` directory to change simulation parameters (e.g., temperature, pressure, duration, time step).
