"""Relaxed energy of the two five-element parent SQS cells.

Same rigid-ion Buckingham model as the dual-phase figures.
Does not call MACE and does not write energies.json.

    python scripts/a2b2o7_hafnate_parent_energy.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from ase import Atoms
from ase.optimize import FIRE

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import a2b2o7_hafnate_wolff_figs as W
from a2b2o7_hafnate_supply import end_member, mixing
from a2b2o7_hafnate_wolff_dual import load_cif

CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff"
OUT = OUT_DIR / "parent_summary.json"
PARENTS = (
    ("fluorite", CIF_DIR / "LaSmGdYLu_fluorite_init.cif", 5, 1.0),
    ("pyrochlore", CIF_DIR / "LaSmGdYLu_pyrochlore_init.cif", 5, 2.0),
)
FRACTIONS = {"La": 0.1, "Sm": 0.1, "Gd": 0.1, "Y": 0.1, "Lu": 0.1, "Hf": 0.5}


class ForceSpike(Exception):
    pass


def min_cation_oxygen(symbols, pos, length):
    pos = np.asarray(pos, dtype=float)
    cat = pos[[i for i, s in enumerate(symbols) if s != "O"]]
    ox = pos[[i for i, s in enumerate(symbols) if s == "O"]]
    least = 99.0
    for start in range(0, len(cat), 40):
        delta = ox[None, :, :] - cat[start:start + 40, None, :]
        delta -= length * np.round(delta / length)
        least = min(least, float(np.linalg.norm(delta, axis=2).min()))
    return least


def relax_logged(symbols, positions, length, steps, tag):
    symbols, pos, charge, tid = W.arrays_of(symbols, positions)
    ncat = sum(s != "O" for s in symbols)
    atoms = Atoms(symbols=symbols, positions=pos, cell=[length, length, length], pbc=True)
    calc = W.PairCalc(charge, tid, length)
    from ase.calculators.calculator import Calculator

    class _Wrap(Calculator):
        implemented_properties = ["energy", "forces"]

        def calculate(self, atoms=None, properties=None, system_changes=None):
            Calculator.calculate(self, atoms, properties, system_changes)
            self.results["energy"] = calc.get_potential_energy(atoms)
            self.results["forces"] = calc.get_forces(atoms)

    atoms.calc = _Wrap()
    dyn = FIRE(atoms, logfile=None, maxstep=0.04)
    best = {"fmax": 1.0e99, "energy": None, "pos": None, "steps": 0}

    def report():
        energy = float(atoms.get_potential_energy())
        fmax = float(np.max(np.linalg.norm(atoms.get_forces(), axis=1)))
        if fmax < best["fmax"]:
            best["fmax"] = fmax
            best["energy"] = energy
            best["pos"] = atoms.get_positions().copy()
            best["steps"] = int(dyn.nsteps)
        if dyn.nsteps % 20 == 0:
            print(
                f"{tag} step {dyn.nsteps:4d}  {energy / ncat:.4f} eV/cation  fmax {fmax:.3f}",
                flush=True,
            )
        if fmax > 60.0:
            raise ForceSpike()

    dyn.attach(report, interval=5)
    try:
        dyn.run(fmax=0.08, steps=steps)
    except ForceSpike:
        print(
            f"{tag} stopped on a force spike. best step {best['steps']}  "
            f"fmax {best['fmax']:.3f}",
            flush=True,
        )
    atoms.set_positions(best["pos"])
    short = min_cation_oxygen(symbols, best["pos"], length)
    per = best["energy"] / ncat
    print(
        f"{tag} kept step {best['steps']}  {per:.4f} eV/cation  "
        f"fmax {best['fmax']:.3f}  min cat-O {short:.3f}",
        flush=True,
    )
    return per, best["fmax"], best["steps"], best["pos"], list(symbols), short


def main():
    print("compiling", flush=True)
    W.get_energy()
    rng = np.random.default_rng(7)
    cache = {}
    rows = {}
    for name, path, n_cell, pyro_factor in PARENTS:
        symbols, pos, length = load_cif(path)
        a_conv = length / n_cell / pyro_factor
        print(f"{name} atoms {len(symbols)} L {length:.4f} a {a_conv:.6f}", flush=True)
        per, fmax, nsteps, relaxed_pos, relaxed_sym, short = relax_logged(
            symbols, pos, length, steps=400, tag=name
        )
        np.savez_compressed(
            OUT_DIR / f"parent_{name}_relaxed.npz",
            symbols=np.array(relaxed_sym), positions=relaxed_pos, length=length,
        )
        key = f"{a_conv:.4f}"
        if key not in cache:
            ends = {"Hf": end_member("Hf", a_conv, 0, rng, 1)}
            for element in ("La", "Sm", "Gd", "Y", "Lu"):
                ends[element] = end_member(element, a_conv, 2, rng, 8)
            cache[key] = ends
        ends = cache[key]
        rows[name] = {
            "cif": path.name,
            "atoms": len(symbols),
            "length": length,
            "a_conv": a_conv,
            "eV_per_cation": per,
            "fmax": fmax,
            "steps": nsteps,
            "min_cation_oxygen": short,
            "converged": bool(fmax < 0.08),
            "mixing_kJ_per_cation": mixing(per, FRACTIONS, ends),
            "end_eV": ends,
        }
        print(f"{name} mixing {rows[name]['mixing_kJ_per_cation']:.1f} kJ/mol", flush=True)
        OUT.write_text(json.dumps(rows, indent=2), encoding="utf-8")
        print(f"wrote {OUT}", flush=True)


if __name__ == "__main__":
    main()
