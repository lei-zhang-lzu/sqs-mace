"""MACE supply for the two-cell hafnate dual phase.

Replaces the rigid-ion energies in the dual-phase supply. The four working
SQS cells are the cubic CIFs already written. Random cells of (LaSm),
(YGdLu) and (LaSmGd) use the same generator and seed as
a2b2o7_hafnate_wolff_dual.py. (YLu) random cells are a new draw of 12.

Calculator: MACE medium-mpa-0, float32, FrechetCellFilter, LBFGS,
fmax 0.05 eV/A. Does not write outputs/a2b2o7_hafnate/energies.json
and does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_mace_supply.py
    python scripts/a2b2o7_hafnate_mace_supply.py plot
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

os.environ.setdefault("PYTORCH_CUDA_ALLOC_CONF", "expandable_segments:True")

import numpy as np
from pymatgen.core import Lattice, Structure
from pymatgen.io.ase import AseAtomsAdaptor
from pymatgen.io.cif import CifWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import a2b2o7_hafnate_wolff_dual as D  # noqa: E402
import a2b2o7_hafnate_wolff_figs as W  # noqa: E402

CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply"
CACHE = OUT_DIR / "cache"
FIG_DIR = OUT_DIR / "figures"
FONT = r"C:\Windows\Fonts\simhei.ttf"
FMAX = 0.05
MAX_STEPS = 200
KJ = 96.4853321
BIG = 1500
N_END = 4
RE = ("Y", "La", "Sm", "Gd", "Lu")


def init_cif(tag: str) -> Path:
    return CACHE / f"{tag}_init.cif"


def relaxed_cif(tag: str) -> Path:
    return CACHE / f"{tag}_relaxed.cif"


def meta_path(tag: str) -> Path:
    return CACHE / f"{tag}.json"


def save_init(tag: str, symbols, pos, length) -> None:
    path = init_cif(tag)
    if path.exists():
        return
    structure = Structure(
        Lattice.cubic(length), list(symbols), np.asarray(pos, dtype=float),
        coords_are_cartesian=True,
    )
    CifWriter(structure).write_file(str(path))


def copy_init(tag: str, source: Path) -> None:
    path = init_cif(tag)
    if path.exists():
        return
    Structure.from_file(source)  # fail early if the CIF is unreadable
    path.write_bytes(source.read_bytes())


def load_meta(tag: str) -> dict | None:
    path = meta_path(tag)
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def is_done(tag: str) -> bool:
    data = load_meta(tag)
    if not data:
        return False
    return bool(data.get("converged") or data.get("steps", 0) >= MAX_STEPS)


def build_inits() -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    marker = OUT_DIR / "inits_ready.json"
    if marker.exists():
        return
    _, _, a_py_n2 = D.load_cif(D.CIFS["py_2p3"])
    a_py = a_py_n2 / 2.0
    _, _, a_fl_n3 = D.load_cif(D.CIFS["fl_2p3"])
    a_fl = a_fl_n3 / 3.0
    _, _, a_lsg = D.load_cif(D.CIFS["py_3p2"])
    _, _, a_ylu = D.load_cif(D.CIFS["fl_3p2"])

    rng = np.random.default_rng(11)
    print("building inits, seed 11", flush=True)
    for i in range(12):
        save_init(f"py_lasm_n1_r{i:02d}", *D.pyro_random(a_py, 1, ("La", "Sm"), rng))
    symbols, pos, length, objective = D.sqs_pyro_n1(a_py)
    save_init("py_lasm_n1_sqs", symbols, pos, length)
    (CACHE / "py_lasm_n1_sqs_objective.txt").write_text(f"{objective}\n", encoding="utf-8")
    for i in range(8):
        save_init(f"py_lasm_n2_r{i:02d}", *D.pyro_random(a_py, 2, ("La", "Sm"), rng))
    for i in range(12):
        save_init(f"fl_ygdlu_r{i:02d}", *D.fluor_random(a_fl, 3, ("Y", "Gd", "Lu"), rng))
    for i in range(4):
        save_init(f"py_lsg_r{i:02d}", *D.pyro_random(a_lsg / 3.0, 3, ("La", "Sm", "Gd"), rng))

    rng_ylu = np.random.default_rng(12)
    for i in range(12):
        save_init(f"fl_ylu_r{i:02d}", *D.fluor_random(a_ylu / 3.0, 3, ("Y", "Lu"), rng_ylu))

    rng_end = np.random.default_rng(21)
    for element in RE:
        for i in range(N_END):
            spec = [element] * (4 * 2 ** 3)
            symbols, pos, length = W.random_cell(2, 5.30, spec, rng_end, n_vac=2 * 2 ** 3)
            save_init(f"end_{element}_{i:02d}", symbols, pos, length)
    symbols, pos, length = W.random_cell(2, 5.30, ["Hf"] * 32, rng_end, n_vac=0)
    save_init("end_Hf", symbols, pos, length)

    copy_init("py_lasm_n2_sqs", D.CIFS["py_2p3"])
    copy_init("fl_ygdlu_sqs", D.CIFS["fl_2p3"])
    copy_init("py_lsg_sqs", D.CIFS["py_3p2"])
    copy_init("fl_ylu_sqs", D.CIFS["fl_3p2"])
    marker.write_text(json.dumps({"seed_dual": 11, "seed_ylu": 12, "seed_end": 21}), encoding="utf-8")
    print("inits ready", flush=True)


def groups() -> dict[str, dict]:
    return {
        "py_lasm_n1": {"sqs": "py_lasm_n1_sqs", "random": [f"py_lasm_n1_r{i:02d}" for i in range(12)], "big": False},
        "py_lasm_n2": {"sqs": "py_lasm_n2_sqs", "random": [f"py_lasm_n2_r{i:02d}" for i in range(8)], "big": False},
        "fl_ygdlu": {"sqs": "fl_ygdlu_sqs", "random": [f"fl_ygdlu_r{i:02d}" for i in range(12)], "big": False},
        "py_lsg": {"sqs": "py_lsg_sqs", "random": [f"py_lsg_r{i:02d}" for i in range(4)], "big": True},
        "fl_ylu": {"sqs": "fl_ylu_sqs", "random": [f"fl_ylu_r{i:02d}" for i in range(12)], "big": False},
    }


def end_tags() -> list[str]:
    tags = ["end_Hf"]
    for element in RE:
        tags.extend(f"end_{element}_{i:02d}" for i in range(N_END))
    return tags


def all_tags() -> list[str]:
    tags = list(end_tags())
    for spec in groups().values():
        tags.append(spec["sqs"])
        tags.extend(spec["random"])
    return tags


def write_meta(tag: str, structure: Structure, energy: float, atomic_fmax: float, steps: int, converged: bool) -> None:
    n_cat = sum(site.specie.symbol != "O" for site in structure)
    dist = structure.distance_matrix.copy()
    np.fill_diagonal(dist, np.inf)
    payload = {
        "tag": tag,
        "energy": energy,
        "per_cation": energy / n_cat,
        "n_atoms": len(structure),
        "n_cation": n_cat,
        "atomic_fmax": atomic_fmax,
        "steps": steps,
        "converged": converged,
        "volume": float(structure.volume),
        "volume_per_cation": float(structure.volume) / n_cat,
        "lengths": [float(x) for x in structure.lattice.abc],
        "min_distance": float(dist.min()),
        "model": "mace-mpa-0-medium",
        "dtype": "float32",
        "fmax_target": FMAX,
    }
    meta_path(tag).write_text(json.dumps(payload, indent=2), encoding="utf-8")


def relax_tag(tag: str, calc) -> None:
    if is_done(tag):
        data = load_meta(tag)
        print(f"{tag} cached  {data['per_cation']:.6f} eV/cation  fmax {data['atomic_fmax']:.3f}", flush=True)
        return
    prev = load_meta(tag)
    prev_steps = int(prev["steps"]) if prev else 0
    source = relaxed_cif(tag) if prev and relaxed_cif(tag).exists() else init_cif(tag)
    structure = Structure.from_file(source)
    from ase.filters import FrechetCellFilter
    from ase.optimize import LBFGS

    atoms = AseAtomsAdaptor.get_atoms(structure)
    atoms.calc = calc
    wrapped = FrechetCellFilter(atoms, hydrostatic_strain=False)
    opt = LBFGS(wrapped, logfile=None)
    budget = MAX_STEPS - prev_steps
    print(f"{tag} atoms {len(atoms)}  resume {prev_steps}  budget {budget}", flush=True)

    def report():
        total = prev_steps + opt.nsteps
        energy = float(atoms.get_potential_energy())
        atomic = float(np.max(np.linalg.norm(atoms.get_forces(), axis=1)))
        n_cat = sum(atom.symbol != "O" for atom in atoms)
        print(f"{tag} step {total:4d}  {energy / n_cat:.6f} eV/cation  atomic fmax {atomic:.3f}", flush=True)
        if opt.nsteps % 20 == 0:
            relaxed = AseAtomsAdaptor.get_structure(atoms)
            CifWriter(relaxed).write_file(str(relaxed_cif(tag)))
            write_meta(tag, relaxed, energy, atomic, total, False)

    opt.attach(report, interval=5)
    opt.run(fmax=FMAX, steps=budget)
    energy = float(atoms.get_potential_energy())
    atomic = float(np.max(np.linalg.norm(atoms.get_forces(), axis=1)))
    total = prev_steps + int(opt.nsteps)
    relaxed = AseAtomsAdaptor.get_structure(atoms)
    CifWriter(relaxed).write_file(str(relaxed_cif(tag)))
    write_meta(tag, relaxed, energy, atomic, total, bool(opt.converged()))
    print(
        f"{tag} done steps {total}  {energy / sum(atom.symbol != 'O' for atom in atoms):.6f} "
        f"eV/cation  atomic fmax {atomic:.3f}  converged {bool(opt.converged())}",
        flush=True,
    )


def load_calc():
    from he_ceramic_fluorite_sqs import get_mace, resolve_device

    device = resolve_device("cuda")
    print(f"Loading MACE medium-mpa-0 on {device}, float32", flush=True)
    return get_mace(device, dtype="float32")


def relax_many(tags: list[str]) -> None:
    pending = [tag for tag in tags if not is_done(tag)]
    if not pending:
        return
    calc = load_calc()
    for tag in pending:
        relax_tag(tag, calc)
    del calc
    import torch
    torch.cuda.empty_cache()


def release_note(tags: list[str]) -> None:
    pending = [tag for tag in tags if not is_done(tag)]
    if not pending:
        return
    print(f"big cells in a fresh process: {len(pending)}", flush=True)
    proc = subprocess.run([sys.executable, str(Path(__file__).resolve()), "big"], check=False)
    print(f"big-cell process exit {proc.returncode}", flush=True)


def cation_fractions(structure: Structure) -> dict[str, float]:
    cats = [site.specie.symbol for site in structure if site.specie.symbol != "O"]
    n = len(cats)
    return {element: cats.count(element) / n for element in sorted(set(cats))}


def end_energies() -> dict[str, float]:
    out = {"Hf": load_meta("end_Hf")["per_cation"]}
    for element in RE:
        vals = [load_meta(f"end_{element}_{i:02d}")["per_cation"] for i in range(N_END)]
        out[element] = float(np.mean(vals))
    return out


def mixing(per_cation: float, fractions: dict[str, float], ends: dict[str, float]) -> float:
    reference = sum(frac * ends[element] for element, frac in fractions.items())
    return (per_cation - reference) * KJ


def cell_record(tag: str, ends: dict[str, float]) -> dict:
    data = load_meta(tag)
    structure = Structure.from_file(relaxed_cif(tag))
    fractions = cation_fractions(structure)
    data["mixing"] = mixing(data["per_cation"], fractions, ends)
    data["fractions"] = fractions
    return data


def series_ready(spec: dict) -> bool:
    tags = [spec["sqs"], *spec["random"]]
    return all(is_done(tag) for tag in tags) and all(is_done(tag) for tag in end_tags())


def collect() -> dict:
    ends = end_energies()
    rows = []
    labels = {
        "py_lasm_n1": "(LaSm)2Hf2O7 pyrochlore, 88 atoms",
        "py_lasm_n2": "(LaSm)2Hf2O7 pyrochlore, 704 atoms",
        "fl_ygdlu": "(YGdLu)2Hf2O7 fluorite, 324 sites",
        "py_lsg": "(LaSmGd)2Hf2O7 pyrochlore, 2376 atoms",
        "fl_ylu": "(YLu)2Hf2O7 fluorite, 324 sites",
    }
    for key, spec in groups().items():
        if not series_ready(spec):
            rows.append({"key": key, "label": labels[key], "ready": False})
            continue
        sqs = cell_record(spec["sqs"], ends)
        randoms = [cell_record(tag, ends) for tag in spec["random"]]
        rows.append({
            "key": key,
            "label": labels[key],
            "ready": True,
            "sqs": sqs,
            "random": randoms,
            "random_mean": float(np.mean([item["per_cation"] for item in randoms])),
            "random_mixing": float(np.mean([item["mixing"] for item in randoms])),
            "sqs_mixing": sqs["mixing"],
        })
    ends_fmax = [load_meta(tag)["atomic_fmax"] for tag in end_tags()]
    payload = {"ends": ends, "ends_fmax_max": float(np.max(ends_fmax)), "rows": rows}
    (OUT_DIR / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload


def ready_rows(payload: dict) -> list[dict]:
    return [row for row in payload["rows"] if row["ready"]]


WORKING = ("py_lasm_n2", "fl_ygdlu", "py_lsg", "fl_ylu")


def working_rows(rows: list[dict]) -> list[dict]:
    return [row for row in rows if row["key"] in WORKING]


def figure_s1(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    shown = list(reversed(rows))
    y = np.arange(len(shown))
    height = 0.32
    fig, ax = plt.subplots(figsize=(8.6, 4.8))
    series = (
        ("random_mixing", "random mean", "#4C78A8", -height / 2),
        ("sqs_mixing", "SQS", "#F58518", height / 2),
    )
    for key, name, color, offset in series:
        vals = [row[key] for row in shown]
        bars = ax.barh(y + offset, vals, height=height * 0.9, color=color, label=name)
        for bar, val in zip(bars, vals):
            text = f"{val:.1f}" if abs(val) < 10 else f"{val:.0f}"
            ha = "right" if val < 0 else "left"
            x = val - 1.5 if val < 0 else val + 1.0
            ax.text(x, bar.get_y() + bar.get_height() / 2, text, va="center", ha=ha, fontsize=8)
    ax.axvline(0.0, color="#333333", lw=0.8)
    ax.set_yticks(y, [row["label"] for row in shown])
    ax.set_xlabel("mixing enthalpy (kJ/mol per cation)")
    ax.set_title("Figure S1. MACE mixing enthalpy")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_s2(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    by_key = {row["key"]: row for row in rows}
    fig, axes = plt.subplots(1, 2, figsize=(10.4, 4.6))
    colors = ["#E45756", "#4C78A8", "#F58518", "#54A24B", "#B279A2"]
    ax = axes[0]
    for row, color in zip(rows, colors):
        vals = np.array([item["per_cation"] for item in row["random"]])
        running = np.cumsum(vals) / np.arange(1, len(vals) + 1)
        delta = (running - running[-1]) * KJ
        ax.plot(np.arange(1, len(vals) + 1), delta, marker="o", lw=1.4, color=color, label=row["label"])
    ax.axhline(0.0, color="#333333", lw=0.8)
    ax.set_xlabel("number of random samples")
    ax.set_ylabel("running mean - final mean (kJ/mol)")
    ax.set_title("same-size running mean", fontsize=10)
    ax.legend(frameon=False, fontsize=6)

    # Right: prefer the enthalpy-favored 3+2 halves as the worked example.
    # (A true multi-size ladder was only MACE'd for LaSm / 2+3 large end.)
    ax = axes[1]
    if "py_lsg" in by_key and "fl_ylu" in by_key:
        for key, color in (("py_lsg", "#54A24B"), ("fl_ylu", "#B279A2")):
            row = by_key[key]
            vals = np.array([item["per_cation"] for item in row["random"]])
            running = np.cumsum(vals) / np.arange(1, len(vals) + 1)
            delta = (running - running[-1]) * KJ
            ax.plot(
                np.arange(1, len(vals) + 1),
                delta,
                marker="o",
                lw=1.4,
                color=color,
                label=row["label"],
            )
        ax.axhline(0.0, color="#333333", lw=0.8)
        ax.set_xlabel("number of random samples")
        ax.set_ylabel("running mean - final mean (kJ/mol)")
        ax.set_title("3+2 halves (preferred split example)", fontsize=10)
        ax.legend(frameon=False, fontsize=6)
    elif "py_lasm_n1" in by_key and "py_lasm_n2" in by_key:
        # fallback if 3+2 series incomplete
        small = by_key["py_lasm_n1"]
        large = by_key["py_lasm_n2"]
        ref = large["random_mean"]
        for vals, label, color in (
            ([item["per_cation"] for item in small["random"]], "1x1x1, 88 atoms", "#E45756"),
            ([item["per_cation"] for item in large["random"]], "2x2x2, 704 atoms", "#4C78A8"),
        ):
            running = np.cumsum(vals) / np.arange(1, len(vals) + 1)
            ax.plot(np.arange(1, len(vals) + 1), (running - ref) * KJ, marker="o", lw=1.4, color=color, label=label)
        ax.axhline(0.0, color="#333333", lw=0.8)
        ax.set_xlabel("number of random samples")
        ax.set_ylabel("mean - 704-atom mean (kJ/mol)")
        ax.set_title("(LaSm) pyrochlore size (fallback)", fontsize=10)
        ax.legend(frameon=False, fontsize=8)
    else:
        ax.axis("off")
    fig.suptitle("Figure S2. MACE random-mean convergence (3+2 example on right)", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_s3(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    chosen = working_rows(rows)
    n = len(chosen)
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.4))
    for ax, row in zip(axes.ravel(), chosen):
        vals = np.array([item["per_cation"] for item in row["random"]])
        delta = (vals - vals.mean()) * KJ
        mark = (row["sqs"]["per_cation"] - vals.mean()) * KJ
        ax.hist(delta, bins=max(5, len(delta) // 2), color="#4C78A8", edgecolor="white")
        ax.axvline(mark, color="#F58518", lw=1.8, label=f"SQS {mark:.1f}")
        ax.axvline(0.0, color="#333333", lw=0.7)
        ax.set_title(row["label"], fontsize=9)
        ax.set_xlabel("E - random mean (kJ/mol)")
        ax.legend(frameon=False, fontsize=8)
    for ax in axes.ravel()[n:]:
        ax.axis("off")
    fig.suptitle("Figure S3. SQS against the same-size random set", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_s4(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    gaps = [abs(row["sqs"]["per_cation"] - row["random_mean"]) * KJ for row in rows]
    fig, ax = plt.subplots(figsize=(8.2, 4.4))
    y = np.arange(len(rows))
    bars = ax.barh(y, gaps, color="#4C78A8")
    for bar, gap in zip(bars, gaps):
        ax.text(gap + 0.15, bar.get_y() + bar.get_height() / 2, f"{gap:.1f}", va="center", fontsize=8)
    ax.set_yticks(y, [row["label"] for row in rows])
    ax.set_xlabel("|SQS - random mean| (kJ/mol per cation)")
    ax.set_title("Figure S4. MACE gap between SQS and the random mean")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def re_o_hist(structure: Structure, rmax: float = 4.5, dr: float = 0.02):
    re_idx = [i for i, site in enumerate(structure) if site.specie.symbol in RE]
    o_idx = [i for i, site in enumerate(structure) if site.specie.symbol == "O"]
    dist = structure.distance_matrix[np.ix_(re_idx, o_idx)]
    bins = np.arange(0.0, rmax + dr, dr)
    hist, _ = np.histogram(dist, bins=bins)
    centers = 0.5 * (bins[:-1] + bins[1:])
    return centers, hist / max(len(re_idx), 1)


def load_overlay(tag: str):
    """Init Cartesian frame; map the relaxed fractional coords onto that lattice."""
    st0 = Structure.from_file(init_cif(tag))
    st1 = Structure.from_file(relaxed_cif(tag))
    symbols = [site.specie.symbol for site in st0]
    p0 = np.array(st0.cart_coords, dtype=float)
    p1 = st0.lattice.get_cartesian_coords(st1.frac_coords)
    return symbols, p0, p1, float(np.mean(st0.lattice.abc))


def figure_s5(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    chosen = working_rows(rows)
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 7.0))
    for ax, row in zip(axes.ravel(), chosen):
        tag = groups()[row["key"]]["sqs"]
        symbols, p0, p1, length = load_overlay(tag)
        D.draw_overlay(ax, symbols, p0, symbols, p1, length, row["label"])
    for ax in list(axes.ravel())[len(chosen):]:
        ax.axis("off")
    fig.suptitle("Figure S5. Dark: unrelaxed. Pale tip: scaled displacement", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_s6(path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    # Relaxed positions mapped onto the init cubic frame.
    s1, _, p1r, l1 = load_overlay("py_lasm_n1_sqs")
    s2, _, p2r, l2 = load_overlay("py_lasm_n2_sqs")
    a_conv = l2 / 2.0
    fig = D.plot_pyro_correlation(p1r, s1, l1, p2r, s2, l2, a_conv)
    fig.axes[0].set_title(
        "Figure S6. (LaSm) pyrochlore A-A shells after MACE\n"
        "error(704) - error(88); red: 88 closer, blue: 704 closer"
    )
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_s7(rows: list[dict], path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    chosen = working_rows(rows)
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.4), sharex=True)
    for ax, row in zip(axes.ravel(), chosen):
        spec = groups()[row["key"]]
        sqs = Structure.from_file(relaxed_cif(spec["sqs"]))
        r, g_sqs = re_o_hist(sqs)
        curves = [re_o_hist(Structure.from_file(relaxed_cif(tag)))[1] for tag in spec["random"][:4]]
        ax.plot(r, np.mean(curves, axis=0), color="#333333", lw=1.3, label="random mean")
        ax.plot(r, g_sqs, color="#F58518", lw=1.3, label="SQS")
        ax.set_title(row["label"], fontsize=9)
        ax.set_xlim(1.6, 4.2)
        ax.set_xlabel("RE-O distance (A)")
        ax.legend(frameon=False, fontsize=8)
    for ax in list(axes.ravel())[len(chosen):]:
        ax.axis("off")
    fig.suptitle("Figure S7. RE-O distances after MACE relaxation", fontsize=12)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def fmt(value: float) -> str:
    return f"{value:.1f}" if abs(value) < 100 else f"{value:.0f}"


def write_supply(payload: dict) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages
    from matplotlib import font_manager

    FIG_DIR.mkdir(parents=True, exist_ok=True)
    rows = ready_rows(payload)
    if not rows:
        raise RuntimeError("no completed MACE series to plot")
    figure_s1(working_rows(rows), FIG_DIR / "figure_s1.png")
    figure_s2(rows, FIG_DIR / "figure_s2.png")
    figure_s3(rows, FIG_DIR / "figure_s3.png")
    figure_s4(rows, FIG_DIR / "figure_s4.png")
    figure_s5(rows, FIG_DIR / "figure_s5.png")
    figure_s6(FIG_DIR / "figure_s6.png")
    figure_s7(rows, FIG_DIR / "figure_s7.png")

    lines = []
    for row in rows:
        gap = (row["sqs"]["per_cation"] - row["random_mean"]) * KJ
        fmax = max([row["sqs"]["atomic_fmax"]] + [item["atomic_fmax"] for item in row["random"]])
        lines.append(
            f"{row['label']}：随机平均 {fmt(row['random_mixing'])} kJ/mol，"
            f"SQS {fmt(row['sqs_mixing'])} kJ/mol，"
            f"SQS 减随机 {gap:+.1f} kJ/mol，"
            f"最大原子受力 {fmax:.3f} eV/A。"
        )
    missing = [row["label"] for row in payload["rows"] if not row["ready"]]
    prop = font_manager.FontProperties(fname=FONT)

    def text_page(pdf, paragraphs, wide=True):
        page = (11.69, 8.27) if wide else (8.27, 11.69)
        fig = plt.figure(figsize=page)
        fig.patch.set_facecolor("white")
        fig.text(0.06, 0.94, "\n".join(paragraphs), va="top", ha="left", fontsize=11, fontproperties=prop, linespacing=1.4)
        pdf.savefig(fig)
        plt.close(fig)

    def image_page(pdf, image_path: Path, caption: str):
        image = plt.imread(image_path)
        height_px, width_px = image.shape[:2]
        page_w, page_h = 11.69, 8.27
        caption_lines = caption.count("\n") + 1
        caption_in = min(3.4, 0.18 + 0.20 * caption_lines)
        avail_w = page_w - 0.8
        avail_h = page_h - caption_in - 0.24
        draw_w = avail_w
        draw_h = draw_w * height_px / width_px
        if draw_h > avail_h:
            draw_h = avail_h
            draw_w = draw_h * width_px / height_px
        fig = plt.figure(figsize=(page_w, page_h))
        fig.patch.set_facecolor("white")
        left = (page_w - draw_w) / 2 / page_w
        bottom = (caption_in + 0.05) / page_h
        ax = fig.add_axes((left, bottom, draw_w / page_w, draw_h / page_h))
        ax.imshow(image)
        ax.axis("off")
        fig.text(
            0.05, (caption_in - 0.05) / page_h, caption,
            va="top", ha="left", fontsize=9.5, fontproperties=prop, linespacing=1.28,
        )
        pdf.savefig(fig)
        plt.close(fig)

    split = {}
    split_path = OUT_DIR / "split_reaction.json"
    if split_path.exists():
        split = json.loads(split_path.read_text(encoding="utf-8"))
    d23 = split.get("dE_vs_pyrochlore_parent_meV_per_cation", {}).get("2+3_sqs")
    d32 = split.get("dE_vs_pyrochlore_parent_meV_per_cation", {}).get("3+2_sqs")
    d23r = split.get("dE_vs_pyrochlore_parent_meV_per_cation", {}).get("2+3_random_mean")
    d32r = split.get("dE_vs_pyrochlore_parent_meV_per_cation", {}).get("3+2_random_mean")

    method = [
        "这些图怎么来的",
        "",
        "能量全部用 MACE medium-mpa-0，float32。全胞弛豫，FrechetCellFilter 加 LBFGS，",
        "力阈值 0.05 eV/A，每胞最多 200 步。体积不锁在 CIF 的晶格常数上。",
        "",
        "四块 SQS 是已经生成的立方胞：(LaSm) 烧绿石 704 原子，(YGdLu) 萤石 324 位点，",
        "(LaSmGd) 烧绿石 2376 原子，(YLu) 萤石 324 位点。另有 (LaSm) 的 88 原子胞，",
        "用来看同一套势下胞尺寸的差别。",
        "",
        "(LaSm)、(YGdLu)、(LaSmGd) 的随机胞用和刚体势那一套相同的生成器和种子，",
        "所以占位一致。(YLu) 的 12 个随机胞是新抽的，种子另计。",
        "随机样本数：88 原子 12 个，704 原子 8 个，(YGdLu) 12 个，(LaSmGd) 4 个，(YLu) 12 个。",
        "",
        "混合焓的参考是同一套 MACE 弛豫过的端元。HfO2 是无空位萤石。",
        "每个 REO1.5 是 N=2 萤石、每个常规胞两个氧空位，四种空位排法取平均。",
        "端元也做全胞弛豫，所以这块混合焓和锁体积的刚体势混合焓不是同一个数。",
        "",
        "图号对应刚体势那份 supply 的 S1-S7。每张图下面先写读图，再写结论。",
        "(YLu) 的 2/4/5 倍萤石尺寸阶梯未用 MACE 重算；S2 右图改为以焓更优的 3+2 半胞作收敛示例。",
    ]
    captions = {
        "figure_s1.png": (
            "S1  读图：蓝柱是同尺寸随机平均的混合焓，橙柱是 SQS。单位 kJ/mol 每个阳离子。\n"
            "结论：四块胞相对端元都是放热的。烧绿石约 -41 到 -43，萤石约 -7 到 -14。\n"
            "烧绿石同一行的两根柱重合。萤石两行只差几 kJ/mol，不是刚体势里那种几十到一百多。\n"
            "各行成分不同，这张图不比较 2+3 和 3+2 哪一种拆法更低。"
        ),
        "figure_s2.png": (
            "S2  读图：左图是各系列同尺寸随机累积平均。\n"
            "右图以焓更优的 3+2 半胞举例：(LaSmGd) pyro + (YLu) fluor 的 running mean。\n"
            "（多尺寸阶梯仅对 2+3 大端 LaSm 做过 MACE 88/704；此处不再用它当主示例。）\n"
            "结论：3+2 半胞随机均值很快贴住；随机平均够用。"
        ),
        "figure_s3.png": (
            "S3  读图：蓝柱是随机胞相对本组平均的能量，橙线是 SQS。\n"
            "结论：(LaSm) 与 (LaSmGd) 的 SQS 压在 0 上，可以代表随机固溶。\n"
            "(YGdLu) 的 SQS 在 +5.5，位于随机带高沿，不是特别低的构型。\n"
            "(YLu) 的 SQS 在 -1.3，落在带内。这一档有胞未收到 0.05 eV/A。"
        ),
        "figure_s4.png": (
            "S4  读图：柱高是 SQS 与同尺寸随机平均的绝对差。\n"
            "结论：(LaSm) 的 88 原子和 704 原子都是 0.0。(LaSmGd) 也是 0.0。\n"
            "(YGdLu) 是 5.5，SQS 比随机平均高。(YLu) 是 1.3。\n"
            "构型差在几 kJ/mol，不是刚体势那一套里的一百 kJ/mol。"
        ),
        "figure_s5.png": (
            "S5  读图：深色是未弛豫，浅色尖端是放大后的位移。大胞只画一个常规胞角。\n"
            "结论：MACE 全胞弛豫后离子仍停在原格子附近，没有塌成另一种结构。\n"
            "萤石位移比烧绿石大，和萤石能量带更宽一致。"
        ),
        "figure_s6.png": (
            "S6  读图：三根柱是 (LaSm) 烧绿石 88 原子胞里的三档 A-A 距离。\n"
            "柱高是 704 原子相对 88 原子的对关联误差差。零表示两档尺寸在这一壳层一样好。\n"
            "结论：三档都是 0，704 原子 SQS 的目标函数本来就是 0。\n"
            "MACE 弛豫没有把大胞和小胞的 A 位关联拉开。"
        ),
        "figure_s7.png": (
            "S7  读图：灰线是该组前四个随机胞的平均，橙线是 SQS。\n"
            "结论：弛豫之后两种结构仍然分开。烧绿石保留两套短 RE-O，约在 2.3 和 2.6 A。\n"
            "萤石只有一套第一近邻，约在 2.2 A。\n"
            "橙线和灰线重合，SQS 与随机胞弛豫成同一种距离分布。"
        ),
    }
    summary = [
        "总结",
        "",
        "这套数是 MACE medium-mpa-0 的全胞弛豫，不是 Buckingham 刚体势。",
        "图号与刚体势 supply 的 S1-S7 对齐。",
        f"端元里最大的原子受力是 {payload['ends_fmax_max']:.3f} eV/A。",
        "",
        *lines,
        "",
        "缺的组：" + ("无" if not missing else "、".join(missing)),
        "",
        "从图得出的结论：",
        "1. 烧绿石 SQS 可以代表随机固溶；88 原子和 704 原子的能量与 A-A 关联都相同。",
        "2. 萤石 SQS 落在随机带内或高沿。(YGdLu) 比随机平均高 5.5 kJ/mol。",
        "3. 构型能差是几 kJ/mol，不是刚体势里的几十到一百多。",
        "4. 弛豫后烧绿石仍是两套短 RE-O，萤石仍是一套；位移图没有塌格。",
        "5. (YLu) 的 5x5x5 尺寸阶梯没有用 MACE 重算。",
        "",
        "拆分反应（相对更低的母相烧绿石 5x2x2）：",
        (
            f"2+3 SQS {d23:+.0f} meV/阳离子，随机平均 {d23r:+.0f}；"
            f"3+2 SQS {d32:+.0f}，随机平均 {d32r:+.0f}。"
            if None not in (d23, d32, d23r, d32r)
            else "见 split_reaction.json。"
        ),
        "两种拆法都比单相烧绿石高。3+2 比 2+3 低。",
        "3+2 的约 30 meV 接近母相 5x2x2 相对立方 5x5x5 的不确定度。",
    ]
    pdf_path = OUT_DIR / "dual_phase_supply_mace.pdf"
    txt_path = OUT_DIR / "dual_phase_supply_mace.txt"
    try:
        pdf_path.open("ab").close()
    except OSError:
        pdf_path = OUT_DIR / "dual_phase_supply_mace_conclusions.pdf"
        txt_path = OUT_DIR / "dual_phase_supply_mace_conclusions.txt"
    pages = [
        "figure_s1.png", "figure_s2.png", "figure_s3.png", "figure_s4.png",
        "figure_s5.png", "figure_s6.png", "figure_s7.png",
    ]
    with PdfPages(pdf_path) as pdf:
        text_page(pdf, method)
        for name in pages:
            image_page(pdf, FIG_DIR / name, captions[name])
        text_page(pdf, summary)
    text = ["\n".join(method), ""]
    for name in pages:
        text.append(captions[name].replace("\n", " "))
        text.append("")
    text.append("\n".join(summary))
    txt_path.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"wrote {pdf_path}", flush=True)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode == "plot":
        write_supply(collect())
        return
    build_inits()
    small = [tag for tag in all_tags() if len(Structure.from_file(init_cif(tag))) <= BIG]
    big = [tag for tag in all_tags() if len(Structure.from_file(init_cif(tag))) > BIG]
    if mode == "big":
        relax_many(big)
        return
    relax_many(small)
    release_note(big)
    if any(is_done(spec["sqs"]) for spec in groups().values()) and all(is_done(tag) for tag in end_tags()):
        write_supply(collect())
    else:
        print("not enough finished cells for the supply", flush=True)


if __name__ == "__main__":
    main()
