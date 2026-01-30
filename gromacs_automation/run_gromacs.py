import subprocess
import argparse
import os
import sys

def run_command(command, input_text=None, dry_run=False):
    """
    Executes a shell command.
    command: list of strings
    input_text: string to pass to stdin
    """
    cmd_str = " ".join(command)
    if input_text:
        print(f"[INFO] Running command: echo '{input_text.strip()}' | {cmd_str}")
    else:
        print(f"[INFO] Running command: {cmd_str}")

    if dry_run:
        return True

    try:
        result = subprocess.run(
            command,
            input=input_text,
            check=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        # print(result.stdout) # Optional: print stdout
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] Command failed with return code {e.returncode}")
        print(f"[ERROR] STDERR: {e.stderr}")
        return False
    except FileNotFoundError:
        print(f"[ERROR] Command not found: {command[0]}")
        return False

def check_file(filepath, dry_run=False):
    if dry_run:
        return True
    if not os.path.exists(filepath):
        print(f"[ERROR] File not found: {filepath}")
        return False
    return True

def run_workflow(pdb_file, mdp_dir, sol_group, dry_run=False):
    """
    Runs the Gromacs workflow.
    """
    base_name = os.path.splitext(os.path.basename(pdb_file))[0]

    # 1. Generate topology
    # Added -ff oplsaa to avoid interactive prompt
    print("\n--- Step 1: Generate Topology (pdb2gmx) ---")
    cmd = ["gmx", "pdb2gmx", "-f", pdb_file, "-o", f"{base_name}_processed.gro", "-water", "spce", "-ff", "oplsaa"]
    if not run_command(cmd, dry_run=dry_run): return

    # 2. Define box
    print("\n--- Step 2: Define Box (editconf) ---")
    cmd = ["gmx", "editconf", "-f", f"{base_name}_processed.gro", "-o", f"{base_name}_newbox.gro", "-c", "-d", "1.0", "-bt", "cubic"]
    if not run_command(cmd, dry_run=dry_run): return

    # 3. Solvate
    print("\n--- Step 3: Solvate (solvate) ---")
    cmd = ["gmx", "solvate", "-cp", f"{base_name}_newbox.gro", "-cs", "spc216.gro", "-o", f"{base_name}_solv.gro", "-p", "topol.top"]
    if not run_command(cmd, dry_run=dry_run): return

    # 4. Add Ions
    print("\n--- Step 4: Add Ions (genion) ---")
    ions_mdp = os.path.join(mdp_dir, "ions.mdp")
    if not check_file(ions_mdp, dry_run): return

    cmd = ["gmx", "grompp", "-f", ions_mdp, "-c", f"{base_name}_solv.gro", "-p", "topol.top", "-o", "ions.tpr"]
    if not run_command(cmd, dry_run=dry_run): return

    # Use input_text to pipe selection of SOL group.
    cmd = ["gmx", "genion", "-s", "ions.tpr", "-o", f"{base_name}_solv_ions.gro", "-p", "topol.top", "-pname", "NA", "-nname", "CL", "-neutral"]
    if not run_command(cmd, input_text=f"{sol_group}\n", dry_run=dry_run): return

    # 5. Energy Minimization
    print("\n--- Step 5: Energy Minimization ---")
    minim_mdp = os.path.join(mdp_dir, "minim.mdp")
    if not check_file(minim_mdp, dry_run): return

    cmd = ["gmx", "grompp", "-f", minim_mdp, "-c", f"{base_name}_solv_ions.gro", "-p", "topol.top", "-o", "em.tpr"]
    if not run_command(cmd, dry_run=dry_run): return

    cmd = ["gmx", "mdrun", "-v", "-deffnm", "em"]
    if not run_command(cmd, dry_run=dry_run): return

    # 6. Equilibration - NVT
    print("\n--- Step 6: Equilibration (NVT) ---")
    nvt_mdp = os.path.join(mdp_dir, "nvt.mdp")
    if not check_file(nvt_mdp, dry_run): return

    cmd = ["gmx", "grompp", "-f", nvt_mdp, "-c", "em.gro", "-r", "em.gro", "-p", "topol.top", "-o", "nvt.tpr"]
    if not run_command(cmd, dry_run=dry_run): return

    cmd = ["gmx", "mdrun", "-v", "-deffnm", "nvt"]
    if not run_command(cmd, dry_run=dry_run): return

    # 7. Equilibration - NPT
    print("\n--- Step 7: Equilibration (NPT) ---")
    npt_mdp = os.path.join(mdp_dir, "npt.mdp")
    if not check_file(npt_mdp, dry_run): return

    cmd = ["gmx", "grompp", "-f", npt_mdp, "-c", "nvt.gro", "-r", "nvt.gro", "-t", "nvt.cpt", "-p", "topol.top", "-o", "npt.tpr"]
    if not run_command(cmd, dry_run=dry_run): return

    cmd = ["gmx", "mdrun", "-v", "-deffnm", "npt"]
    if not run_command(cmd, dry_run=dry_run): return

    # 8. Production MD
    print("\n--- Step 8: Production MD ---")
    md_mdp = os.path.join(mdp_dir, "md.mdp")
    if not check_file(md_mdp, dry_run): return

    cmd = ["gmx", "grompp", "-f", md_mdp, "-c", "npt.gro", "-t", "npt.cpt", "-p", "topol.top", "-o", "md_0_1.tpr"]
    if not run_command(cmd, dry_run=dry_run): return

    cmd = ["gmx", "mdrun", "-v", "-deffnm", "md_0_1"]
    if not run_command(cmd, dry_run=dry_run): return

    print("\n[SUCCESS] Workflow completed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Automate Gromacs MD Workflow")
    parser.add_argument("pdb_file", help="Input PDB file")

    # Resolve default mdp_dir relative to the script location
    script_dir = os.path.dirname(os.path.abspath(__file__))
    default_mdp_dir = os.path.join(script_dir, "mdp")

    parser.add_argument("--mdp_dir", default=default_mdp_dir, help="Directory containing .mdp files")
    parser.add_argument("--dry-run", action="store_true", help="Print commands without executing")
    parser.add_argument("--sol_group", default="13", help="Gromacs group number for solvent (default: 13)")

    args = parser.parse_args()

    if not args.dry_run:
        if not os.path.exists(args.pdb_file):
            print(f"Error: File {args.pdb_file} not found.")
            sys.exit(1)
        if not os.path.exists(args.mdp_dir):
             print(f"Error: Directory {args.mdp_dir} not found.")
             sys.exit(1)

    run_workflow(args.pdb_file, args.mdp_dir, args.sol_group, args.dry_run)
