# -*- coding: utf-8 -*-
"""Cubic SQS check for the four parents whose light-cell ΔE_PF sits within ±20 meV.

Fluorite cells and the 2- and 3-RE pyrochlore fragments are cubic
sqsgenerator cells. A 5-RE cubic pyrochlore is 11000 atoms and does not
fit in 16 GB, so those four parent pyrochlores are 5x2x2 (1760 atoms),
the cell that already relaxed for LaSmGdYLu.

MACE medium-mpa-0, float32, full-cell relaxation. Does not write
outputs/a2b2o7_hafnate/energies.json and does not stop ComfyUI.

    conda run -n matterchat_5080 python -u scripts/a2b2o7_hafnate_tie4_cubic.py
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pymatgen.core import Structure
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.io.cif import CifWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from a2b2o7_hafnate import (  # noqa: E402
    A_PLACEHOLDER,
    DEFAULT_DATA,
    _oxygen_cn,
    load_element_props,
    pyrochlore_conventional,
)
from a2b2o7_hafnate_dual import frag_name, parent_splits, vegard_ab  # noqa: E402
from a2b2o7_hafnate_screen import B_ION, combo_name  # noqa: E402
from a2b2o7_hafnate_sqsgen import counts_of, decorate, optimize_sublattices, parse_parent  # noqa: E402
from he_ceramic_compete_sqs import stable_seed  # noqa: E402
from he_ceramic_fluorite_sqs import get_mace, resolve_device  # noqa: E402

OUT = ROOT / "outputs" / "a2b2o7_subtask11" / "tie4_cubic"
LIGHT = ROOT / "outputs" / "a2b2o7_subtask11" / "batch22_mace" / "ranked_dual_phase.csv"
FIG = ROOT / "outputs" / "a2b2o7_subtask11" / "figures" / "fig4_tie4_cubic_dE.png"
PARENTS = ("YHoErTmLu", "LaSmErTmLu", "YLaGdTmLu", "YLaSmTmLu")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--iterations", type=int, default=100_000)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--fmax", type=float, default=0.05)
    p.add_argument("--max-steps", type=int, default=400)
    p.add_argument("--device", type=str, default="cuda", choices=("auto", "cuda", "cpu"))
    p.add_argument("--figure-only", action="store_true")
    return p.parse_args()


def log(path: Path, text: str) -> None:
    print(text, flush=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(text + "\n")


def save_json(path: Path, payload) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def pyro_522(job: dict, props: dict, iterations: int, seed: int) -> tuple[Structure, dict]:
    """5x2x2 pyrochlore. Cubic 5x5x5 is 11000 atoms and does not fit in 16 GB."""
    a_metals = job["A"]
    b_ion = job["B"]
    if len(a_metals) != 5:
        raise RuntimeError(f"{job['cell']} is not a 5-RE pyrochlore")
    a_p = 2.0 * vegard_ab(a_metals, b_ion, props)
    host = pyrochlore_conventional(a_p, A_PLACEHOLDER, b_ion)
    host.make_supercell([5, 2, 2])
    n_each = counts_of(host, A_PLACEHOLDER) // 5
    composition = [{"sites": A_PLACEHOLDER, **{m: n_each for m in a_metals}}]
    structure, objective = optimize_sublattices(
        host, composition, iterations, [stable_seed(seed, job["cell"], "A")]
    )
    symbols = [site.specie.symbol for site in structure]
    n_b = symbols.count(b_ion)
    n_o = symbols.count("O")
    n_a = len(symbols) - n_o - n_b
    if n_a != n_b or abs(n_o / (n_a + n_b) - 1.75) > 1e-8:
        raise RuntimeError(f"{job['cell']} stoichiometry A{n_a} {b_ion}{n_b} O{n_o}")
    cn_a = {m: _oxygen_cn(structure, m) for m in a_metals}
    cn_b = _oxygen_cn(structure, b_ion)
    if set(cn_a.values()) != {8} or cn_b != 6:
        raise RuntimeError(f"{job['cell']} coordination A{cn_a} {b_ion}{cn_b}")
    info = {
        "geometry": "5x2x2",
        "sqs_objective": objective,
        "n_cations": n_a + n_b,
        "n_oxygen": n_o,
        "n_atoms": len(structure),
        "iterations": iterations,
    }
    return structure, info


def make_structure(job: dict, props: dict, iterations: int, seed: int) -> tuple[Structure, dict]:
    if job["kind"] == "pyrochlore" and len(job["A"]) == 5:
        return pyro_522(job, props, iterations, seed)
    structure, info = decorate(job, props, iterations, seed)
    info = {
        "geometry": f"cubic_{info['supercell_n']}",
        "sqs_objective": info["sqs_objective"],
        "n_cations": info["n_cations"],
        "n_oxygen": info["n_oxygen"],
        "n_atoms": info["n_atoms"],
        "iterations": iterations,
    }
    return structure, info


def build_queue(props: dict) -> tuple[list[dict], list[dict]]:
    jobs: dict[str, dict] = {}
    splits = []
    for key in PARENTS:
        metals = parse_parent(key)
        meta = combo_name(metals)
        name = meta["name"]
        if name != key:
            raise RuntimeError(f"{key} resolved to {name}")
        for kind in ("fluorite", "pyrochlore"):
            cell = f"{name}_{kind}"
            jobs[cell] = {
                "cell": cell,
                "name": name,
                "kind": kind,
                "A": metals,
                "B": B_ION,
                "role": "parent",
            }
        for sp in parent_splits(metals, props):
            large, small = sp["large"], sp["small"]
            splits.append(
                {
                    "parent": name,
                    "formula": meta["formula"],
                    "split": sp["split"],
                    "large": large,
                    "small": small,
                    "x_large": sp["x_large"],
                    "large_name": frag_name(large),
                    "small_name": frag_name(small),
                }
            )
            for frag, kind in ((large, "pyrochlore"), (small, "fluorite")):
                fname = frag_name(frag)
                cell = f"{fname}_{kind}"
                jobs.setdefault(
                    cell,
                    {
                        "cell": cell,
                        "name": fname,
                        "kind": kind,
                        "A": frag,
                        "B": B_ION,
                        "role": "fragment",
                    },
                )
    order = {"fluorite": 0, "pyrochlore": 1}

    def sort_key(job: dict) -> tuple:
        n = len(job["A"])
        if job["kind"] == "fluorite" and n <= 3:
            band = 0
        elif job["kind"] == "pyrochlore" and n == 2:
            band = 1
        elif job["kind"] == "fluorite":
            band = 2
        elif n == 5:
            band = 3
        else:
            band = 4
        return (band, order[job["kind"]], job["cell"])

    return sorted(jobs.values(), key=sort_key), splits


def relax(structure: Structure, calc, tag: str, fmax: float, max_steps: int, log_path: Path):
    from ase.filters import FrechetCellFilter
    from ase.optimize import LBFGS

    atoms = AseAtomsAdaptor.get_atoms(structure)
    atoms.calc = calc
    wrapped = FrechetCellFilter(atoms, hydrostatic_strain=False)
    opt = LBFGS(wrapped, logfile=None)
    n_cat = sum(atom.symbol != "O" for atom in atoms)

    def report():
        energy = atoms.get_potential_energy()
        forces = atoms.get_forces()
        atomic = float(np.max(np.linalg.norm(forces, axis=1)))
        log(
            log_path,
            f"{tag} step {opt.nsteps:4d}  {energy / n_cat:.6f} eV/cation  atomic fmax {atomic:.3f}",
        )

    opt.attach(report, interval=10)
    opt.run(fmax=fmax, steps=max_steps)
    energy = float(atoms.get_potential_energy())
    forces = atoms.get_forces()
    atomic = float(np.max(np.linalg.norm(forces, axis=1)))
    relaxed = AseAtomsAdaptor.get_structure(atoms)
    return energy, relaxed, int(opt.nsteps), atomic, bool(opt.converged())


def score(splits: list[dict], cache: dict) -> pd.DataFrame:
    rows = []
    for sp in splits:
        def energy(name: str, kind: str):
            hit = cache.get(f"{name}_{kind}")
            if not hit or hit.get("error") or "e_per_cation_eV" not in hit:
                return None
            return float(hit["e_per_cation_eV"])

        e_f = energy(sp["parent"], "fluorite")
        e_p = energy(sp["parent"], "pyrochlore")
        e_lp = energy(sp["large_name"], "pyrochlore")
        e_sf = energy(sp["small_name"], "fluorite")
        x = float(sp["x_large"])
        e_mix = None if e_lp is None or e_sf is None else x * e_lp + (1.0 - x) * e_sf
        e_single = None if e_f is None or e_p is None else min(e_f, e_p)
        d_e = None if e_single is None or e_mix is None else 1000.0 * (e_single - e_mix)
        rows.append(
            {
                "parent": sp["parent"],
                "formula": sp["formula"],
                "split": sp["split"],
                "large": "-".join(sp["large"]),
                "small": "-".join(sp["small"]),
                "x_large": x,
                "e_parent_F_eV": e_f,
                "e_parent_P_eV": e_p,
                "e_large_P_eV": e_lp,
                "e_small_F_eV": e_sf,
                "e_mix_PF_eV": e_mix,
                "e_single_min_eV": e_single,
                "dE_PF_meV": d_e,
            }
        )
    return pd.DataFrame(rows)


def draw(best: pd.DataFrame, path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams.update(
        {
            "font.sans-serif": ["Microsoft YaHei", "SimHei"],
            "axes.unicode_minus": False,
            "font.size": 10,
            "axes.linewidth": 0.8,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
        }
    )
    blue = "#3D5A80"
    clay = "#B85C38"
    ink = "#1F1F1F"
    plot = best.sort_values("dE_light_meV", ascending=False)
    y = np.arange(len(plot))
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    ax.barh(y + 0.18, plot["dE_light_meV"], height=0.34, color=blue, label="110 原子胞")
    ax.barh(y - 0.18, plot["dE_cubic_meV"], height=0.34, color=clay, label="大胞核对")
    ax.axvline(0, color=ink, lw=0.8)
    ax.axvline(20, color=clay, lw=0.7, ls="--")
    ax.axvline(-20, color=clay, lw=0.7, ls="--")
    ax.set_yticks(y, plot["parent"])
    ax.invert_yaxis()
    ax.set_xlabel("ΔE_PF / (meV/阳离子)")
    ax.legend(frameon=False, loc="lower left")
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    vals = np.concatenate([plot["dE_light_meV"].to_numpy(), plot["dE_cubic_meV"].to_numpy()])
    pad = 12
    ax.set_xlim(min(float(vals.min()), -20) - pad, max(float(vals.max()), 20) + pad)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=200)
    plt.close()


def write_results(out: Path, splits: list[dict], cache: dict, log_path: Path) -> None:
    frame = score(splits, cache)
    frame.to_csv(out / "ranked_dual_phase.csv", index=False)
    done = frame.dropna(subset=["dE_PF_meV"])
    for _, row in done.iterrows():
        log(log_path, f"{row['parent']} {row['split']}: dE_PF={row['dE_PF_meV']:+.1f} meV/cation")
    if done["parent"].nunique() < len(PARENTS) or len(done) < 2 * len(PARENTS):
        log(log_path, f"incomplete: {len(done)} of {2 * len(PARENTS)} splits have dE_PF")
        save_json(
            out / "summary.json",
            {
                "pipeline": "a2b2o7_hafnate_tie4_cubic",
                "n_done_splits": int(len(done)),
                "n_expected_splits": 2 * len(PARENTS),
            },
        )
        return
    best = (
        done.sort_values("dE_PF_meV", ascending=False)
        .drop_duplicates("parent")
        .loc[:, ["parent", "split", "dE_PF_meV"]]
        .rename(columns={"split": "split_cubic", "dE_PF_meV": "dE_cubic_meV"})
    )
    light = pd.read_csv(LIGHT)
    light_best = (
        light[light["parent"].isin(PARENTS)]
        .sort_values("dE_PF_meV", ascending=False)
        .drop_duplicates("parent")
        .loc[:, ["parent", "split", "dE_PF_meV"]]
        .rename(columns={"split": "split_light", "dE_PF_meV": "dE_light_meV"})
    )
    best = light_best.merge(best, on="parent")
    order = {name: i for i, name in enumerate(PARENTS)}
    best = best.sort_values("parent", key=lambda s: s.map(order))
    best.to_csv(out / "best_vs_light.csv", index=False)
    draw(best, FIG)
    save_json(
        out / "summary.json",
        {
            "pipeline": "a2b2o7_hafnate_tie4_cubic",
            "parents": list(PARENTS),
            "model": "mace-mpa-0-medium",
            "dtype": "float32",
            "parent_pyrochlore": "5x2x2",
            "other_cells": "cubic sqsgenerator",
            "note": "dE_PF uses the higher of 2+3 and 3+2. "
            "5-RE pyrochlore is 5x2x2 because the cubic 5x5x5 cell is 11000 atoms.",
            "best_vs_light": best.to_dict(orient="records"),
            "figure": str(FIG),
        },
    )
    log(log_path, f"Wrote {FIG}")


def main() -> None:
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:  # noqa: BLE001
        pass
    args = parse_args()
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    out = args.out if args.out.is_absolute() else (ROOT / args.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    cif_root = out / "cifs"
    cif_root.mkdir(exist_ok=True)
    log_path = out / "run.log"
    props = load_element_props(args.data)
    jobs, splits = build_queue(props)
    cache_path = out / "mace_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.is_file() else {}
    if args.figure_only:
        write_results(out, splits, cache, log_path)
        return

    pending = []
    for job in jobs:
        hit = cache.get(job["cell"])
        if hit and "e_per_cation_eV" in hit and not hit.get("error"):
            log(log_path, f"cache {job['cell']}: {1000 * hit['e_per_cation_eV']:.1f} meV/cation")
            continue
        pending.append(job)
    log(log_path, f"{len(jobs)} cells, {len(pending)} still to relax")

    calc = None
    if pending:
        device = resolve_device(args.device)
        log(log_path, f"Loading MACE medium-mpa-0 float32 on {device}")
        calc = get_mace(device, dtype="float32")

    for i, job in enumerate(pending, 1):
        cell = job["cell"]
        init = cif_root / f"{cell}_init.cif"
        meta_path = cif_root / f"{cell}_sqs.json"
        try:
            if init.is_file() and meta_path.is_file():
                structure = Structure.from_file(init)
                info = json.loads(meta_path.read_text(encoding="utf-8"))
            else:
                structure, info = make_structure(job, props, args.iterations, args.seed)
                CifWriter(structure).write_file(str(init))
                save_json(meta_path, info)
            log(
                log_path,
                f"[{i}/{len(pending)}] SQS {cell}: {info['n_atoms']} atoms  {info['geometry']}  "
                f"obj={info['sqs_objective']:.4f}",
            )
            energy, relaxed, steps, atomic, converged = relax(
                structure, calc, cell, args.fmax, args.max_steps, log_path
            )
        except Exception as exc:  # noqa: BLE001
            cache[cell] = {"error": str(exc), "cell": cell}
            save_json(cache_path, cache)
            log(log_path, f"[{i}/{len(pending)}] FAILED {cell}: {exc}")
            continue
        n_cat = int(info["n_cations"])
        relaxed_path = cif_root / f"{cell}_relaxed.cif"
        CifWriter(relaxed).write_file(str(relaxed_path))
        cache[cell] = {
            "cell": cell,
            "name": job["name"],
            "kind": job["kind"],
            "role": job["role"],
            "A": "-".join(job["A"]),
            "geometry": info["geometry"],
            "n_atoms": info["n_atoms"],
            "n_cations": n_cat,
            "sqs_objective": info["sqs_objective"],
            "energy_eV": energy,
            "e_per_cation_eV": energy / n_cat,
            "steps": steps,
            "atomic_fmax": atomic,
            "converged": converged,
            "fmax_target": args.fmax,
            "max_steps": args.max_steps,
            "dtype": "float32",
            "model": "mace-mpa-0-medium",
            "cif_relaxed": str(relaxed_path.relative_to(ROOT)).replace("\\", "/"),
        }
        save_json(cache_path, cache)
        log(
            log_path,
            f"[{i}/{len(pending)}] relaxed {cell}: {1000 * energy / n_cat:.1f} meV/cation  "
            f"steps {steps}  atomic fmax {atomic:.3f}  converged {converged}",
        )

    write_results(out, splits, cache, log_path)


if __name__ == "__main__":
    main()
