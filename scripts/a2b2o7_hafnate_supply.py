"""Wolff-Goodrich style coordinate supplement for the cubic dual-phase SQS.

Coordinates are Cartesian, in units of the conventional-cell lattice constant,
for the unrelaxed sqsgenerator cells. Fluorite vacancies are the anion sites
of the ideal host that the CIF left empty.

    python scripts/a2b2o7_hafnate_supply.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import a2b2o7_hafnate_wolff_figs as W
from he_ceramic_fluorite_sqs import fluorite_conventional

KJ = W.EV_TO_KJ
DUAL_SUMMARY = (
    ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "dual" / "summary.json"
)
YLU_SUMMARY = (
    ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "summary.json"
)
CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "supplement"
END_CACHE = OUT_DIR / "end_members.json"

TABLES = (
    (
        "S1",
        "3+2 fluorite (YLu)2Hf2O7, 3x3x3, 324 sites",
        CIF_DIR / "LaSmGdYLu_3p2_fragYLu_fluorite_init.cif",
        "fluorite",
        3,
        ("Y", "Lu"),
    ),
    (
        "S2",
        "2+3 fluorite (YGdLu)2Hf2O7, 3x3x3, 324 sites",
        CIF_DIR / "LaSmGdYLu_2p3_fragYGdLu_fluorite_init.cif",
        "fluorite",
        3,
        ("Y", "Gd", "Lu"),
    ),
    (
        "S3",
        "2+3 pyrochlore (LaSm)2Hf2O7, 2x2x2, 704 atoms",
        CIF_DIR / "LaSmGdYLu_2p3_fragLaSm_pyrochlore_init.cif",
        "pyrochlore",
        2,
        ("La", "Sm"),
    ),
    (
        "S4",
        "3+2 pyrochlore (LaSmGd)2Hf2O7, 3x3x3, 2376 atoms",
        CIF_DIR / "LaSmGdYLu_3p2_fragLaSmGd_pyrochlore_init.cif",
        "pyrochlore",
        3,
        ("La", "Sm", "Gd"),
    ),
)


def scaled(structure: Structure, n: int, symbol: str) -> np.ndarray:
    pts = [site.frac_coords * n for site in structure if site.specie.symbol == symbol]
    if not pts:
        return np.zeros((0, 3))
    arr = np.array(pts, dtype=float)
    arr -= n * np.floor(arr / n + 1e-10)
    return arr[np.lexsort((arr[:, 0], arr[:, 1], arr[:, 2]))]


def fluorite_vacancies(structure: Structure, n: int) -> np.ndarray:
    a_conv = float(structure.lattice.a) / n
    host = fluorite_conventional(a_conv, "Hf")
    host.make_supercell([n, n, n])
    ideal = scaled(host, n, "O")
    oxy = scaled(structure, n, "O")
    empty = []
    for point in ideal:
        delta = oxy - point
        delta -= n * np.round(delta / n)
        if np.linalg.norm(delta, axis=1).min() > 0.05:
            empty.append(point)
    arr = np.array(empty, dtype=float) if empty else np.zeros((0, 3))
    if len(arr):
        arr = arr[np.lexsort((arr[:, 0], arr[:, 1], arr[:, 2]))]
    return arr


def wrap_coords(points: np.ndarray, per_line: int = 3) -> list[str]:
    tokens = [f"({x:9.5f},{y:9.5f},{z:9.5f})" for x, y, z in points]
    return [" ".join(tokens[i:i + per_line]) for i in range(0, len(tokens), per_line)]


def section(title: str, points: np.ndarray) -> list[str]:
    lines = [f"{title}   n = {len(points)}"]
    lines.extend(wrap_coords(points) if len(points) else ["(none)"])
    lines.append("")
    return lines


def one_table(tag, caption, path, kind, n, rare_earth) -> list[str]:
    structure = Structure.from_file(path)
    a_conv = float(structure.lattice.a) / n
    lines = [
        f"Table {tag}. Cartesian coordinates of the unrelaxed SQS: {caption}.",
        "Coordinates are in units of the conventional-cell lattice constant.",
        f"a = {a_conv:.8f} A.  Supercell edge = {n} a = {float(structure.lattice.a):.8f} A.",
        "Lattice vectors",
        f"a1 = ({n:.2f}, 0.00, 0.00)",
        f"a2 = (0.00, {n:.2f}, 0.00)",
        f"a3 = (0.00, 0.00, {n:.2f})",
        "",
    ]
    lines.extend(section("Atomic positions of Hf (4+)", scaled(structure, n, "Hf")))
    for element in rare_earth:
        lines.extend(section(f"Atomic positions of {element} (3+)", scaled(structure, n, element)))
    lines.extend(section("Atomic positions of oxygen", scaled(structure, n, "O")))
    if kind == "fluorite":
        vac = fluorite_vacancies(structure, n)
        lines.extend(section("Positions of oxygen vacancies", vac))
        n_cat = sum(site.specie.symbol != "O" for site in structure)
        expected = n ** 3
        if len(vac) != expected:
            raise RuntimeError(f"{path.name}: vacancies {len(vac)} != {expected}")
        if n_cat + len(scaled(structure, n, "O")) + len(vac) != 12 * n ** 3:
            raise RuntimeError(f"{path.name}: site count is not 12*N^3")
    else:
        lines.append("This pyrochlore cell has no oxygen vacancies.")
        lines.append("A is the trivalent site (CN8). Hf is the hexavalent-coordinate B site (CN6).")
        lines.append("")
    return lines


def end_member(element: str, a_conv: float, vacancies_per_cell: int, rng, n_sample: int) -> float:
    """Fluorite N=2 end member at a fixed conventional lattice constant, eV per cation."""
    n = 2
    vals = []
    for i in range(n_sample):
        spec = [element] * (4 * n ** 3)
        symbols, pos, length = W.random_cell(
            n, a_conv, spec, rng, n_vac=vacancies_per_cell * n ** 3
        )
        energy, _, _ = W.relax(symbols, pos, length, steps=60)
        vals.append(energy / (4 * n ** 3))
        print(f"  {element} a={a_conv:.4f} {i + 1}/{n_sample}  {vals[-1]:.4f}", flush=True)
    return float(np.mean(vals))


def ends_at(a_conv: float, elements: tuple[str, ...], rng, cache: dict) -> dict[str, float]:
    key = f"{a_conv:.6f}"
    stored = cache.setdefault(key, {})
    if "Hf" not in stored:
        stored["Hf"] = end_member("Hf", a_conv, 0, rng, 1)
    for element in elements:
        if element not in stored:
            stored[element] = end_member(element, a_conv, 2, rng, 8)
    return stored


def mixing(energy: float, fractions: dict[str, float], ends: dict[str, float]) -> float:
    reference = sum(frac * ends[element] for element, frac in fractions.items())
    return (energy - reference) * KJ


def figure_s1(rows: list[dict], path: Path):
    """Grouped bars for the cells actually used: same-size random mean and SQS."""
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    rows = list(reversed(rows))
    labels = [row["label"] for row in rows]
    y = np.arange(len(rows))
    height = 0.32
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    series = (
        ("random", "random mean", "#4C78A8", -height / 2),
        ("sqs", "SQS", "#F58518", height / 2),
    )
    for key, name, color, offset in series:
        vals = [row.get(key) for row in rows]
        ypos = [yi + offset for yi, val in zip(y, vals) if val is not None]
        shown = [val for val in vals if val is not None]
        bars = ax.barh(ypos, shown, height=height * 0.9, color=color, label=name)
        for bar, val in zip(bars, shown):
            x = val - 4 if val < 0 else val + 2
            ha = "right" if val < 0 else "left"
            text = f"{val:.1f}" if abs(val) < 10 else f"{val:.0f}"
            ax.text(x, bar.get_y() + bar.get_height() / 2, text, va="center", ha=ha, fontsize=8)
    ax.axvline(0.0, color="#333333", lw=0.8)
    ax.set_yticks(y, labels)
    ax.set_xlabel("mixing enthalpy (kJ/mol per cation)")
    ax.set_title("Figure S1. Mixing enthalpy of the dual-phase cells")
    ax.legend(frameon=False, fontsize=8, loc="upper right")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def s1_rows() -> tuple[list[dict], list[str]]:
    import json

    dual = json.loads(DUAL_SUMMARY.read_text(encoding="utf-8"))
    ylu = json.loads(YLU_SUMMARY.read_text(encoding="utf-8"))
    cache = {}
    if END_CACHE.exists():
        cache = json.loads(END_CACHE.read_text(encoding="utf-8"))
    rng = np.random.default_rng(7)
    print("end members", flush=True)
    W.get_energy()

    a_ylu = float(ylu["a_conv"])
    a_yg = float(Structure.from_file(TABLES[1][2]).lattice.a) / 3.0
    a_lasm = float(Structure.from_file(TABLES[2][2]).lattice.a) / 2.0 / 2.0
    a_lsg = float(Structure.from_file(TABLES[3][2]).lattice.a) / 3.0 / 2.0

    # (YLu) reuses the end members already stored with its own figure set.
    ends_ylu = {"Hf": ylu["end"]["HfO2"], "Y": ylu["end"]["YO1.5"], "Lu": ylu["end"]["LuO1.5"]}
    ends_yg = ends_at(a_yg, ("Y", "Gd", "Lu"), rng, cache)
    ends_lasm = ends_at(a_lasm, ("La", "Sm"), rng, cache)
    ends_lsg = ends_at(a_lsg, ("La", "Sm", "Gd"), rng, cache)
    END_CACHE.write_text(json.dumps(cache, indent=2), encoding="utf-8")

    def mean(values):
        return float(np.mean(values))

    specs = (
        {
            "label": "2+3 pyrochlore (LaSm)2Hf2O7",
            "fractions": {"La": 0.25, "Sm": 0.25, "Hf": 0.5},
            "ends": ends_lasm,
            "random": mean(dual["py_n2_random"]),
            "sqs": float(dual["py_n2_sqs"]),
            "a": a_lasm,
        },
        {
            "label": "2+3 fluorite (YGdLu)2Hf2O7",
            "fractions": {"Y": 1.0 / 6.0, "Gd": 1.0 / 6.0, "Lu": 1.0 / 6.0, "Hf": 0.5},
            "ends": ends_yg,
            "random": mean(dual["fl_ygdlu_random"]),
            "sqs": float(dual["fl_ygdlu_sqs"]),
            "a": a_yg,
        },
        {
            "label": "3+2 pyrochlore (LaSmGd)2Hf2O7",
            "fractions": {"La": 1.0 / 6.0, "Sm": 1.0 / 6.0, "Gd": 1.0 / 6.0, "Hf": 0.5},
            "ends": ends_lsg,
            "random": mean(dual["py_lsg_random"]),
            "sqs": float(dual["py_lsg_sqs"]),
            "a": a_lsg,
        },
        {
            "label": "3+2 fluorite (YLu)2Hf2O7",
            "fractions": {"Y": 0.25, "Lu": 0.25, "Hf": 0.5},
            "ends": ends_ylu,
            "random": mean(ylu["energies"]["3"]),
            "sqs": float(ylu["e324"]),
            "a": a_ylu,
        },
    )
    rows = []
    lines = [
        "Figure S1. Mixing enthalpy, kJ/mol per cation.",
        "dH = E - sum (cation fraction * end-member energy).",
        "End members are fluorite 2x2x2 cells at the same conventional",
        "lattice constant as the mixed cell. Volume is fixed.",
        "HfO2 has no vacancies. Each REO1.5 cell has two vacancies per cation.",
        "(YLu) end members are the 16-sample means already stored.",
        "The other RE end members are means of 8 vacancy arrangements.",
        "random mean and SQS are the same cell size.",
        "2+3 pyrochlore is the 704-atom cell. Both fluorites are 3x3x3.",
        "3+2 pyrochlore is the 2376-atom cell.",
        "The 96-site and 88-atom cells are omitted.",
        "",
    ]
    for spec in specs:
        row = {
            "label": spec["label"],
            "random": mixing(spec["random"], spec["fractions"], spec["ends"]),
            "sqs": mixing(spec["sqs"], spec["fractions"], spec["ends"]),
        }
        rows.append(row)
        lines.append(
            f"{spec['label']}   a = {spec['a']:.6f} A"
        )
        lines.append(f"  random mean   {row['random']:8.1f}")
        lines.append(f"  SQS           {row['sqs']:8.1f}")
        lines.append("")
    return rows, lines


def write_pdf(text: str, path: Path, figure: Path | None = None) -> None:
    import matplotlib.pyplot as plt
    from matplotlib.backends.backend_pdf import PdfPages

    plt.rcParams["font.family"] = "DejaVu Sans Mono"
    rows = text.splitlines()
    per_page = 46
    with PdfPages(path) as pdf:
        if figure is not None:
            image = plt.imread(figure)
            cover = plt.figure(figsize=(8.27, 11.69))
            cover.patch.set_facecolor("white")
            ax = cover.add_axes((0.08, 0.35, 0.84, 0.40))
            ax.imshow(image)
            ax.axis("off")
            pdf.savefig(cover)
            plt.close(cover)
        for start in range(0, len(rows), per_page):
            chunk = rows[start:start + per_page]
            fig = plt.figure(figsize=(8.27, 11.69))
            fig.patch.set_facecolor("white")
            fig.text(
                0.06, 0.97, "\n".join(chunk),
                va="top", ha="left", fontsize=7, family="DejaVu Sans Mono",
            )
            pdf.savefig(fig)
            plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [
        "Supplementary coordinates for the cubic dual-phase SQS",
        "(LaSmGdYLu)2Hf2O7 split into two crystals, not one interface cell.",
        "2+3 = pyrochlore (LaSm)2Hf2O7 + fluorite (YGdLu)2Hf2O7",
        "3+2 = pyrochlore (LaSmGd)2Hf2O7 + fluorite (YLu)2Hf2O7",
        "",
        "Same layout as Wolff-Goodrich, MSMSE 23 (2015) 055001, Table S1:",
        "Cartesian coordinates of the unrelaxed SQS, grouped by species.",
        "The cells here are orthogonal cubes. They are not the triclinic",
        "mcsqs cell published in that table.",
        "Fluorite: 4 cations and 8 anion sites per conventional cell.",
        "A 3x3x3 cell has 324 sites, of which N^3 = 27 are oxygen vacancies.",
        "Pyrochlore: 16 A + 16 Hf + 56 O per conventional cell, no vacancies.",
        "",
    ]
    rows, s1_lines = s1_rows()
    figure_s1(rows, OUT_DIR / "figure_s1.png")
    lines.extend(s1_lines)
    for item in TABLES:
        lines.extend(one_table(*item))
        lines.append("")
    text = "\n".join(lines)
    txt = OUT_DIR / "dual_phase_SQS_coordinates.txt"
    pdf = OUT_DIR / "dual_phase_SQS_coordinates.pdf"
    txt.write_text(text, encoding="utf-8")
    try:
        write_pdf(text, pdf, OUT_DIR / "figure_s1.png")
    except OSError:
        pdf = OUT_DIR / "dual_phase_SQS_coordinates_s1.pdf"
        write_pdf(text, pdf, OUT_DIR / "figure_s1.png")
    print(f"wrote {txt}")
    print(f"wrote {pdf}")
    print(f"lines {len(lines)}")


if __name__ == "__main__":
    main()
