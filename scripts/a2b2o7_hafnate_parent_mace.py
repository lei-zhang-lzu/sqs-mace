"""MACE medium-mpa-0 on the two corrected cubic parent SQS cells.

Decides which single-phase lattice is lower for (LaSmGdYLu)2Hf2O7.
Full-cell relaxation, same FrechetCellFilter path as a2b2o7_hafnate.py.
Does not write outputs/a2b2o7_hafnate/energies.json and does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_parent_mace.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.io.cif import CifWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from he_ceramic_fluorite_sqs import get_mace, resolve_device  # noqa: E402

CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "parent_mace"
FMAX = 0.05
MAX_STEPS = 400


def make_pyrochlore_522() -> Path:
    """5x5x5 pyrochlore is 11000 atoms and does not fit in 16 GB.

    5x2x2 is the smallest supercell that still places five rare earths
    equally and is not a single row of conventional cells. 1760 atoms.
    """
    import a2b2o7_hafnate as haf
    from a2b2o7_hafnate_sqsgen import A_PLACEHOLDER, optimize_sublattices

    path = OUT_DIR / "LaSmGdYLu_pyrochlore_5x2x2_init.cif"
    if path.exists():
        return path
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    a_conv = 10.73317244434282
    host = haf.pyrochlore_conventional(a_conv, A_PLACEHOLDER, "Hf")
    host.make_supercell([5, 2, 2])
    n_a = sum(site.specie.symbol == A_PLACEHOLDER for site in host)
    each = n_a // 5
    composition = [{"sites": A_PLACEHOLDER, "La": each, "Sm": each, "Gd": each, "Y": each, "Lu": each}]
    print(f"sqs pyrochlore 5x2x2  A sites {n_a}  each {each}", flush=True)
    structure, objective = optimize_sublattices(host, composition, 100000, [1])
    CifWriter(structure).write_file(str(path))
    print(f"wrote {path}  objective {objective}", flush=True)
    return path


def oxygen_cn(structure: Structure, symbol: str, cutoff: float = 2.9) -> float:
    sites = [i for i, site in enumerate(structure) if site.specie.symbol == symbol]
    counts = []
    for i in sites[:8]:
        counts.append(
            sum(1 for n in structure.get_neighbors(structure[i], cutoff) if n.specie.symbol == "O")
        )
    return float(np.mean(counts)) if counts else float("nan")


def relax(structure: Structure, calc, tag: str):
    from ase.filters import FrechetCellFilter
    from ase.optimize import LBFGS

    atoms = AseAtomsAdaptor.get_atoms(structure)
    atoms.calc = calc
    wrapped = FrechetCellFilter(atoms, hydrostatic_strain=False)
    opt = LBFGS(wrapped, logfile=None)
    ncat = sum(atom.symbol != "O" for atom in atoms)

    def report():
        energy = atoms.get_potential_energy()
        fmax = float(np.max(np.linalg.norm(atoms.get_forces(), axis=1)))
        print(
            f"{tag} step {opt.nsteps:4d}  {energy / ncat:.6f} eV/cation  "
            f"atomic fmax {fmax:.3f}",
            flush=True,
        )

    opt.attach(report, interval=5)
    opt.run(fmax=FMAX, steps=MAX_STEPS)
    energy = float(atoms.get_potential_energy())
    fmax = float(np.max(np.linalg.norm(atoms.get_forces(), axis=1)))
    relaxed = AseAtomsAdaptor.get_structure(atoms)
    print(
        f"{tag} done steps {opt.nsteps}  {energy / ncat:.6f} eV/cation  "
        f"atomic fmax {fmax:.3f}  converged {bool(opt.converged())}",
        flush=True,
    )
    return energy, energy / ncat, fmax, int(opt.nsteps), bool(opt.converged()), relaxed


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    device = resolve_device("cuda")
    print(f"Loading MACE medium-mpa-0 on {device}", flush=True)
    # float64 geometry steps are extremely slow on this 5080 and filled the 16 GB card
    # on the 1375-atom cell. float32 is the dtype that can finish both parents.
    calc = get_mace(device, dtype="float32")
    fluorite_done = OUT_DIR / "LaSmGdYLu_fluorite_mace.cif"
    fluorite_cif = fluorite_done if fluorite_done.exists() else CIF_DIR / "LaSmGdYLu_fluorite_init.cif"
    cells = (
        ("fluorite", fluorite_cif, "5x5x5 cubic, continued from the previous MACE cell"),
        ("pyrochlore", make_pyrochlore_522(), "5x2x2; the 5x5x5 cell is 11000 atoms and does not fit in 16 GB"),
    )
    rows = {}
    for name, path, note in cells:
        structure = Structure.from_file(path)
        cn = {symbol: oxygen_cn(structure, symbol) for symbol in ("Hf", "La", "Y")}
        print(f"{name} atoms {len(structure)}  O-CN {cn}", flush=True)
        if name == "pyrochlore" and cn["Hf"] > cn["La"]:
            raise RuntimeError(f"pyrochlore coordination is inverted: {cn}")
        energy, per, fmax, steps, converged, relaxed = relax(structure, calc, name)
        cif_path = OUT_DIR / f"LaSmGdYLu_{name}_mace.cif"
        CifWriter(relaxed).write_file(str(cif_path))
        rows[name] = {
            "cif_init": str(path.relative_to(ROOT)).replace("\\", "/"),
            "cif_relaxed": str(cif_path.relative_to(ROOT)).replace("\\", "/"),
            "atoms": len(structure),
            "n_cations": sum(site.specie.symbol != "O" for site in structure),
            "oxygen_cn": cn,
            "eV": energy,
            "eV_per_cation": per,
            "atomic_fmax": fmax,
            "steps": steps,
            "converged": converged,
            "fmax_target": FMAX,
            "model": "mace-mpa-0-medium",
            "dtype": "float32",
            "cell_relaxation": "FrechetCellFilter",
            "cell_note": note,
        }
        out = OUT_DIR / "parent_mace.json"
        out.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"wrote {out}", flush=True)
    if "fluorite" in rows and "pyrochlore" in rows:
        diff_mev = 1000.0 * (
            rows["fluorite"]["eV_per_cation"] - rows["pyrochlore"]["eV_per_cation"]
        )
        lower = "fluorite" if diff_mev < 0 else "pyrochlore"
        print(f"E(fluorite)-E(pyrochlore) = {diff_mev:.1f} meV/cation  lower = {lower}", flush=True)


if __name__ == "__main__":
    main()
