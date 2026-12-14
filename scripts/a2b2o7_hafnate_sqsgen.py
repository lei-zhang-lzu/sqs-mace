"""Hafnate dual-phase SQS with sqsgenerator.

Default target: (LaSmGdYLu)2Hf2O7. Splits follow a2b2o7_hafnate_dual:
larger rare-earth ions on the Fd-3m pyrochlore A site, smaller ones on the
defective-fluorite cation sublattice. Each split is two separate cells.

Pyrochlore: rearrange A only; B = Hf; oxygen fixed.
Fluorite: rearrange cations (RE + Hf) and oxygen vacancies together.
sqsgenerator marks a vacancy as species ``0``; those sites are deleted
before the CIF is written so O/M = 1.75.

Cell shape follows Wolff-Goodrich, Hanken, Solomon and Asta, Modelling
Simul. Mater. Sci. Eng. 23 (2015) 055001. The disordered fluorite SQS
that converged there is the cubic 3x3x3 conventional cell (324 sites).
The cubic 2x2x2 cell (96 sites) does not. N is therefore the smallest
integer >= 3 for which the cation count 4*N^3 divides an equimolar
A2B2O7 (half Hf, the rare earths equal). That is N=3 for 2 or 3 rare
earths and N=5 for 5 rare earths (1500 sites, 500 cations).

The pyrochlore cell stays the cubic conventional cell. Its edge is at
least two conventional pyrochlore cells, equal to four fluorite cells,
so it is past the 2x2x2 fluorite cell rejected in that paper. The
smallest such N with 16*N^3 A sites divisible by the number of rare
earths is N=2, 3 and 5 for 2, 3 and 5 rare earths.

Does not call MACE, does not write outputs/a2b2o7_hafnate/energies.json,
and does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_sqsgen.py
    python scripts/a2b2o7_hafnate_sqsgen.py --parent LaSmGdYLu --iterations 100000
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd
from pymatgen.core import Structure
from pymatgen.io.cif import CifWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from a2b2o7_hafnate import (  # noqa: E402
    A_PLACEHOLDER,
    DEFAULT_DATA,
    DELTA,
    _oxygen_cn,
    load_element_props,
    pyrochlore_conventional,
)
from a2b2o7_hafnate_dual import (  # noqa: E402
    frag_name,
    parent_splits,
    pool_order,
    vegard_ab,
)
from a2b2o7_hafnate_screen import A_POOL, B_ION, combo_name  # noqa: E402
from he_ceramic_compete_sqs import n_vac_for_delta, stable_seed  # noqa: E402
from he_ceramic_fluorite_sqs import fluorite_conventional  # noqa: E402

DEFAULT_OUT = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic"
DEFAULT_PARENT = "LaSmGdYLu"
SHELL_WEIGHTS = {1: 1.0, 2: 0.5, 3: 0.25}


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    p.add_argument(
        "--parent",
        type=str,
        default=DEFAULT_PARENT,
        help="A-site set, e.g. LaSmGdYLu or La-Sm-Gd-Y-Lu",
    )
    p.add_argument("--iterations", type=int, default=100_000)
    p.add_argument("--seed", type=int, default=0)
    return p.parse_args()


def parse_parent(text: str) -> tuple[str, ...]:
    raw = text.strip()
    if "-" in raw or "," in raw:
        parts = [p.strip() for p in raw.replace(",", "-").split("-") if p.strip()]
    else:
        symbols = sorted(A_POOL, key=len, reverse=True)
        rest = raw
        parts = []
        while rest:
            for sym in symbols:
                if rest.startswith(sym):
                    parts.append(sym)
                    rest = rest[len(sym) :]
                    break
            else:
                raise SystemExit(f"cannot parse A-site elements from {text!r}, stuck at {rest!r}")
    unknown = [m for m in parts if m not in A_POOL]
    if unknown:
        raise SystemExit(f"A-site elements outside the hafnate pool: {unknown}")
    if len(parts) != len(set(parts)):
        raise SystemExit(f"repeated A-site elements: {parts}")
    if not 2 <= len(parts) <= 5:
        raise SystemExit(f"need 2-5 A-site elements, got {len(parts)}")
    return pool_order(tuple(parts))


def structure_config(structure: Structure) -> dict:
    return {
        "lattice": structure.lattice.matrix.tolist(),
        "coords": structure.frac_coords.tolist(),
        "species": [site.specie.symbol for site in structure],
    }


def raise_if_parse_error(parsed) -> None:
    if type(parsed).__name__ != "ParseError":
        return
    key = getattr(parsed, "key", "")
    msg = getattr(parsed, "msg", "")
    raise RuntimeError(f"sqsgenerator config error [{key}]: {msg}")


def optimize_sublattices(
    structure: Structure,
    composition: list[dict],
    iterations: int,
    seeds: list[int],
):
    import sqsgenerator as sqs

    if len(seeds) != len(composition):
        raise ValueError(f"{len(seeds)} seeds for {len(composition)} sublattices")
    cfg = {
        "iterations": int(iterations),
        "sublattice_mode": "split",
        "structure": structure_config(structure),
        "composition": composition,
        "shell_weights": dict(SHELL_WEIGHTS),
        "max_results_per_objective": 1,
        "seed": [int(s) for s in seeds],
        "thread_config": [1],
    }
    parsed = sqs.parse_config(cfg)
    raise_if_parse_error(parsed)
    pack = sqs.optimize(parsed)
    best = pack.best()
    bare = best.structure().without_vacancies()
    out = sqs.to_pymatgen(bare)
    if not isinstance(out, Structure):
        raise TypeError(f"sqsgenerator did not return a Structure: {type(out)}")
    return out, float(best.objective)


def counts_of(structure: Structure, symbol: str) -> int:
    return sum(1 for site in structure if site.specie.symbol == symbol)


def cubic_n(sites_per_cell: int, divisor: int, n_min: int) -> int:
    """Smallest cubic repeat N >= n_min whose site count divides divisor."""
    for n in range(n_min, 13):
        if (sites_per_cell * n * n * n) % divisor == 0:
            return n
    raise RuntimeError(f"no cubic supercell with at least {n_min} repeats divides {divisor}")


def pyrochlore_host(a_metals: tuple[str, ...], b_ion: str, a_lat: float) -> tuple[Structure, int]:
    n = cubic_n(16, len(a_metals), 2)
    host = pyrochlore_conventional(a_lat, A_PLACEHOLDER, b_ion)
    host.make_supercell([n, n, n])
    n_a = counts_of(host, A_PLACEHOLDER)
    n_b = counts_of(host, b_ion)
    if n_a % len(a_metals) or n_a != n_b:
        raise RuntimeError(f"pyrochlore A/B = {n_a}/{n_b} cannot tile {a_metals}")
    abc = host.lattice.abc
    angles = host.lattice.angles
    if max(abc) - min(abc) > 1e-6 or max(abs(x - 90.0) for x in angles) > 1e-6:
        raise RuntimeError(f"pyrochlore supercell is not cubic: {abc} {angles}")
    return host, n


def fluorite_host(a_metals: tuple[str, ...], b_ion: str, a_lat: float) -> tuple[Structure, int]:
    n = cubic_n(4, 2 * len(a_metals), 3)
    host = fluorite_conventional(a_lat, b_ion)
    host.make_supercell([n, n, n])
    n_cat = counts_of(host, b_ion)
    n_o = counts_of(host, "O")
    if n_cat % (2 * len(a_metals)) or n_o != 2 * n_cat:
        raise RuntimeError(f"fluorite cations/oxygen = {n_cat}/{n_o} cannot make A2B2O7")
    abc = host.lattice.abc
    angles = host.lattice.angles
    if max(abc) - min(abc) > 1e-6 or max(abs(x - 90.0) for x in angles) > 1e-6:
        raise RuntimeError(f"fluorite supercell is not cubic: {abc} {angles}")
    return host, n


def decorate(job: dict, props: dict, iterations: int, seed: int) -> tuple[Structure, dict]:
    a_metals = job["A"]
    b_ion = job["B"]
    a_f = vegard_ab(a_metals, b_ion, props)
    if job["kind"] == "pyrochlore":
        host, n_sc = pyrochlore_host(a_metals, b_ion, 2.0 * a_f)
        n_sites = len(host)
        n_each = counts_of(host, A_PLACEHOLDER) // len(a_metals)
        composition = [{"sites": A_PLACEHOLDER, **{m: n_each for m in a_metals}}]
        seeds = [stable_seed(seed, job["cell"], "A")]
        lattice_a = 2.0 * a_f
    else:
        host, n_sc = fluorite_host(a_metals, b_ion, a_f)
        n_sites = len(host)
        n_cat = counts_of(host, b_ion)
        n_each = n_cat // (2 * len(a_metals))
        n_b = n_cat // 2
        n_vac = n_vac_for_delta(n_cat, DELTA)
        n_o = counts_of(host, "O") - n_vac
        composition = [
            {"sites": b_ion, **{m: n_each for m in a_metals}, b_ion: n_b},
            {"sites": "O", "O": n_o, "0": n_vac},
        ]
        seeds = [
            stable_seed(seed, job["cell"], "cation"),
            stable_seed(seed, job["cell"], "oxygen"),
        ]
        lattice_a = a_f
    structure, objective = optimize_sublattices(host, composition, iterations, seeds)
    shells = structure.get_all_neighbors(3.5)
    dmin = min(nn.nn_distance for shell in shells for nn in shell)
    if dmin < 1.6:
        raise RuntimeError(f"{job['cell']} dmin={dmin:.3f} A")
    symbols = [site.specie.symbol for site in structure]
    if "0" in symbols or A_PLACEHOLDER in symbols:
        raise RuntimeError(f"{job['cell']} still contains a placeholder or vacancy species")
    n_o = symbols.count("O")
    n_b = symbols.count(b_ion)
    n_a = len(symbols) - n_o - n_b
    if n_a != n_b or abs(n_o / (n_a + n_b) - 1.75) > 1e-8:
        raise RuntimeError(f"{job['cell']} stoichiometry A{n_a} {b_ion}{n_b} O{n_o} is not A2B2O7")
    if job["kind"] == "pyrochlore":
        cn_a = {m: _oxygen_cn(structure, m) for m in a_metals}
        cn_b = _oxygen_cn(structure, b_ion)
        if set(cn_a.values()) != {8} or cn_b != 6:
            raise RuntimeError(f"{job['cell']} coordination A{cn_a} {b_ion}{cn_b}")
    cation_counts = {m: symbols.count(m) for m in a_metals}
    cation_counts[b_ion] = n_b
    info = {
        "generator": "sqsgenerator",
        "a_init_A": lattice_a,
        "supercell_n": n_sc,
        "n_lattice_sites": n_sites,
        "cell_a_A": structure.lattice.a,
        "cell_angles_deg": [round(x, 6) for x in structure.lattice.angles],
        "n_cations": n_a + n_b,
        "n_oxygen": n_o,
        "n_atoms": len(structure),
        "o_per_cation": n_o / (n_a + n_b),
        "delta_O": DELTA,
        "dmin_A": dmin,
        "sqs_objective": objective,
        "iterations": iterations,
        "cation_counts": cation_counts,
    }
    return structure, info


def build_jobs(parent: tuple[str, ...], props: dict) -> list[dict]:
    meta = combo_name(parent)
    a_metals = tuple(meta["A"])
    jobs = []
    for kind in ("pyrochlore", "fluorite"):
        jobs.append(
            {
                "parent": meta["name"],
                "formula": meta["formula"],
                "split": "single",
                "role": "parent",
                "kind": kind,
                "A": a_metals,
                "B": B_ION,
                "cell": f"{meta['name']}_{kind}",
            }
        )
    for sp in parent_splits(a_metals, props):
        pieces = (
            ("large_P", "pyrochlore", sp["large"]),
            ("small_F", "fluorite", sp["small"]),
        )
        for role, kind, metals in pieces:
            jobs.append(
                {
                    "parent": meta["name"],
                    "formula": meta["formula"],
                    "split": sp["split"],
                    "x_large": sp["x_large"],
                    "role": role,
                    "kind": kind,
                    "A": metals,
                    "B": B_ION,
                    "cell": f"{meta['name']}_{sp['split'].replace('+', 'p')}_{frag_name(metals)}_{kind}",
                }
            )
    return jobs


def main() -> None:
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:  # noqa: BLE001
        pass
    args = parse_args()
    if args.iterations < 1:
        raise SystemExit("--iterations must be at least 1")
    props = load_element_props(args.data)
    parent = parse_parent(args.parent)
    out = args.out if args.out.is_absolute() else (ROOT / args.out).resolve()
    cif_root = out / "cifs"
    cif_root.mkdir(parents=True, exist_ok=True)

    rows = []
    for job in build_jobs(parent, props):
        structure, info = decorate(job, props, args.iterations, args.seed)
        cif_path = cif_root / f"{job['cell']}_init.cif"
        CifWriter(structure).write_file(str(cif_path))
        row = {
            "parent": job["parent"],
            "formula": job["formula"],
            "split": job["split"],
            "x_large": job.get("x_large", ""),
            "role": job["role"],
            "kind": job["kind"],
            "A": "-".join(job["A"]),
            "B": job["B"],
            "cell": job["cell"],
            "cif": str(cif_path.relative_to(ROOT)).replace("\\", "/"),
            **{k: v for k, v in info.items() if k != "cation_counts"},
            "cation_counts": json.dumps(info["cation_counts"], sort_keys=True),
        }
        rows.append(row)
        print(
            f"{job['cell']}: {info['n_cations']} cat + {info['n_oxygen']} O "
            f"obj={info['sqs_objective']:.4f} dmin={info['dmin_A']:.3f} A",
            flush=True,
        )

    df = pd.DataFrame(rows)
    df.to_csv(out / "structures.csv", index=False)
    summary = {
        "pipeline": "a2b2o7_hafnate_sqsgen",
        "parent": rows[0]["parent"],
        "formula": rows[0]["formula"],
        "generator": "sqsgenerator",
        "sublattice_mode": "split",
        "shell_weights": {str(k): v for k, v in SHELL_WEIGHTS.items()},
        "iterations": args.iterations,
        "n_cells": len(rows),
        "note": (
            "Cubic conventional supercells. Fluorite N>=3 and pyrochlore N>=2, "
            "the smallest N whose site count is equimolar. "
            "Dual phase is two cells: large-RE pyrochlore plus small-RE defective fluorite. "
            "Vacancies are removed after SQS. No MACE energy."
        ),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {len(rows)} cells -> {out}", flush=True)


if __name__ == "__main__":
    main()
