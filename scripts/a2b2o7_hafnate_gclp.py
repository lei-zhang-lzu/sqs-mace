"""Local GCLP / convex-hull check for (LaSmGdYLu)2Hf2O7 from MACE energies.

Builds a PhaseDiagram from the MACE-relaxed oxides, half-cells and parents
already on disk. This is a closed-system hull at fixed oxygen stoichiometry,
not a mu_O scan. Competing phases outside this set are absent, so e_hull is
only relative to the included entries.

Does not write outputs/a2b2o7_hafnate/energies.json and does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_gclp.py
    python scripts/a2b2o7_hafnate_gclp.py supply
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
from pymatgen.core import Composition, Structure

ROOT = Path(__file__).resolve().parent.parent
CACHE = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply" / "cache"
PARENT = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "parent_mace"
OUT = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply" / "gclp"
FONT = r"C:\Windows\Fonts\simhei.ttf"
KJ = 96.4853321
RE = ("Y", "La", "Sm", "Gd", "Lu")


def meta(tag: str) -> dict:
    return json.loads((CACHE / f"{tag}.json").read_text(encoding="utf-8"))


def structure(tag: str) -> Structure:
    return Structure.from_file(CACHE / f"{tag}_relaxed.cif")


def entry_from_tag(tag: str, name: str | None = None) -> PDEntry:
    data = meta(tag)
    st = structure(tag)
    return PDEntry(st.composition, float(data["energy"]), name=name or tag)


def mean_re_entry(element: str) -> PDEntry:
    tags = [f"end_{element}_{i:02d}" for i in range(4)]
    energies = [meta(tag)["energy"] for tag in tags]
    st = structure(tags[0])
    return PDEntry(st.composition, float(np.mean(energies)), name=f"{element}2O3_mean")


def parent_entry(kind: str) -> PDEntry:
    payload = json.loads((PARENT / "parent_mace.json").read_text(encoding="utf-8"))
    row = payload[kind]
    path = ROOT / row["cif_relaxed"]
    st = Structure.from_file(path)
    return PDEntry(st.composition, float(row["eV"]), name=f"parent_{kind}")


def per_cation(entry: PDEntry) -> float | None:
    n_cat = sum(v for el, v in entry.composition.items() if el.symbol != "O")
    if n_cat <= 0:
        return None
    return entry.energy / n_cat


def target_composition() -> Composition:
    # One formula with integer counts: (LaSmGdYLu)2Hf2O7 * 5
    return Composition("La2Sm2Gd2Y2Lu2Hf10O35")


def mixture_energy_per_cation(large: float, small: float, x_large: float) -> float:
    return x_large * large + (1.0 - x_large) * small


def hull_report(diagram: PhaseDiagram, composition: Composition, energy: float, label: str) -> dict:
    entry = PDEntry(composition, energy, name=label)
    decomp = diagram.get_decomposition(composition)
    ehull = float(diagram.get_e_above_hull(entry))
    hull_e = float(diagram.get_hull_energy(composition))
    parts = []
    for de, amount in decomp.items():
        parts.append(
            {
                "name": de.name,
                "formula": str(de.composition.reduced_formula),
                "amount": float(amount),
                "eV_per_cation": per_cation(de),
            }
        )
    parts = [p for p in parts if not str(p["name"]).startswith("ref_")]
    n_cat = sum(v for el, v in composition.items() if el.symbol != "O")
    n_atom = float(composition.num_atoms)
    return {
        "label": label,
        "energy": energy,
        "eV_per_cation": energy / n_cat,
        "hull_energy": hull_e,
        "e_above_hull_eV_per_atom": ehull,
        "e_above_hull_meV_per_atom": ehull * 1000.0,
        "e_above_hull_meV_per_cation": ehull * 1000.0 * n_atom / n_cat,
        "decomposition": parts,
    }


def elemental_references(symbols: list[str]) -> list[PDEntry]:
    """Terminal entries required by pymatgen.

    No MACE elemental crystals were relaxed. Energy is set to zero so the hull
    ranks only the oxide and SQS entries against each other. Absolute formation
    energies versus real elements are not physical.
    """
    return [PDEntry(Composition(symbol), 0.0, name=f"ref_{symbol}") for symbol in symbols]


def build() -> dict:
    entries = [
        entry_from_tag("end_Hf", "HfO2"),
        *[mean_re_entry(el) for el in RE],
        entry_from_tag("py_lasm_n2_sqs", "LaSm_pyrochlore_sqs"),
        entry_from_tag("fl_ygdlu_sqs", "YGdLu_fluorite_sqs"),
        entry_from_tag("py_lsg_sqs", "LaSmGd_pyrochlore_sqs"),
        entry_from_tag("fl_ylu_sqs", "YLu_fluorite_sqs"),
        parent_entry("fluorite"),
        parent_entry("pyrochlore"),
    ]
    symbols = sorted({el.symbol for e in entries for el in e.composition.elements})
    entries = elemental_references(symbols) + entries

    diagram = PhaseDiagram(entries)
    target = target_composition()
    n_cat = sum(v for el, v in target.items() if el.symbol != "O")

    lasm = per_cation(entry_from_tag("py_lasm_n2_sqs"))
    ygdlu = per_cation(entry_from_tag("fl_ygdlu_sqs"))
    lsg = per_cation(entry_from_tag("py_lsg_sqs"))
    ylu = per_cation(entry_from_tag("fl_ylu_sqs"))
    parent_p = per_cation(parent_entry("pyrochlore"))
    parent_f = per_cation(parent_entry("fluorite"))

    e23 = mixture_energy_per_cation(lasm, ygdlu, 0.4)
    e32 = mixture_energy_per_cation(lsg, ylu, 0.6)

    cases = {
        "parent_pyrochlore": parent_p * n_cat,
        "parent_fluorite": parent_f * n_cat,
        "split_2p3_sqs": e23 * n_cat,
        "split_3p2_sqs": e32 * n_cat,
    }
    reports = {key: hull_report(diagram, target, energy, key) for key, energy in cases.items()}

    # Stable entries on the full diagram.
    stable = [
        {
            "name": e.name,
            "formula": str(e.composition.reduced_formula),
            "eV_per_cation": per_cation(e),
        }
        for e in diagram.stable_entries
        if not e.name.startswith("ref_")
    ]
    payload = {
        "model": "mace-mpa-0-medium",
        "method": "pymatgen PhaseDiagram (GCLP / convex hull), closed system",
        "note": (
            "Entries are the MACE cells already relaxed for this project: "
            "HfO2, RE2O3, four half-cell SQS, and two five-element parents. "
            "Elemental terminals are zero-energy references so pymatgen can build the hull; "
            "only relative stability among the MACE oxides/cells is meaningful. "
            "Phases outside this set are missing. Oxygen chemical potential is not scanned."
        ),
        "target_formula": str(target),
        "n_cations_in_target": n_cat,
        "entries": [
            {
                "name": e.name,
                "formula": str(e.composition.reduced_formula),
                "energy": e.energy,
                "eV_per_cation": per_cation(e),
            }
            for e in entries
            if not e.name.startswith("ref_")
        ],
        "stable_entries": stable,
        "at_target": reports,
        "split_vs_parent_pyrochlore_meV_per_cation": {
            "2+3": (e23 - parent_p) * 1000.0,
            "3+2": (e32 - parent_p) * 1000.0,
        },
    }
    return payload


def write_json(payload: dict) -> Path:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / "gclp_summary.json"
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"wrote {path}", flush=True)
    return path


def figure_ehull(payload: dict, path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    order = ("parent_pyrochlore", "parent_fluorite", "split_3p2_sqs", "split_2p3_sqs")
    labels = {
        "parent_pyrochlore": "single pyrochlore",
        "parent_fluorite": "single fluorite",
        "split_3p2_sqs": "3+2 split",
        "split_2p3_sqs": "2+3 split",
    }
    vals = [payload["at_target"][key]["e_above_hull_meV_per_cation"] for key in order]
    fig, ax = plt.subplots(figsize=(7.2, 4.2))
    y = np.arange(len(order))
    bars = ax.barh(y, vals, color=["#4C78A8", "#54A24B", "#F58518", "#E45756"])
    for bar, val in zip(bars, vals):
        ax.text(val + 0.5, bar.get_y() + bar.get_height() / 2, f"{val:.1f}", va="center", fontsize=9)
    ax.set_yticks(y, [labels[key] for key in order])
    ax.set_xlabel("energy above hull (meV/cation)")
    ax.set_title("Figure G1. Local MACE hull at (LaSmGdYLu)2Hf2O7")
    ax.axvline(0.0, color="#333333", lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_decomp(payload: dict, path: Path) -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    decomp = payload["at_target"]["parent_pyrochlore"]["decomposition"]
    names = [f"{d['name']}\n{d['formula']}" for d in decomp]
    amounts = [d["amount"] for d in decomp]
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    y = np.arange(len(names))
    ax.barh(y, amounts, color="#4C78A8")
    ax.set_yticks(y, names, fontsize=8)
    ax.set_xlabel("amount in the hull decomposition")
    ax.set_title("Figure G2. Hull decomposition of the target composition")
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def write_supply(payload: dict) -> None:
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.backends.backend_pdf import PdfPages

    OUT.mkdir(parents=True, exist_ok=True)
    fig_dir = OUT / "figures"
    fig_dir.mkdir(exist_ok=True)
    figure_ehull(payload, fig_dir / "figure_g1.png")
    figure_decomp(payload, fig_dir / "figure_g2.png")

    prop = font_manager.FontProperties(fname=FONT)
    at = payload["at_target"]
    stable_lines = [f"{e['name']} ({e['formula']})" for e in payload["stable_entries"]]
    decomp_lines = [
        f"{d['name']} / {d['formula']}  amount={d['amount']:.4f}"
        for d in at["parent_pyrochlore"]["decomposition"]
    ]

    def text_page(pdf, paragraphs):
        fig = plt.figure(figsize=(11.69, 8.27))
        fig.patch.set_facecolor("white")
        fig.text(
            0.06, 0.94, "\n".join(paragraphs),
            va="top", ha="left", fontsize=11, fontproperties=prop, linespacing=1.4,
        )
        pdf.savefig(fig)
        plt.close(fig)

    def image_page(pdf, image_path: Path, caption: str):
        image = plt.imread(image_path)
        height_px, width_px = image.shape[:2]
        page_w, page_h = 11.69, 8.27
        caption_lines = caption.count("\n") + 1
        caption_in = min(3.2, 0.18 + 0.20 * caption_lines)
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

    zh = json.loads((Path(__file__).with_name("_gclp_zh.json")).read_text(encoding="utf-8"))
    method = list(zh["method"])
    captions = dict(zh["captions"])
    summary = []
    for line in zh["summary_head"]:
        summary.append(line.format(target=payload["target_formula"]) if "{target}" in line else line)
    summary.extend(f"  - {line}" for line in stable_lines)
    for line in zh["summary_mid"]:
        summary.append(
            line.format(
                pyro=at["parent_pyrochlore"]["e_above_hull_meV_per_cation"],
                fluor=at["parent_fluorite"]["e_above_hull_meV_per_cation"],
                s32=at["split_3p2_sqs"]["e_above_hull_meV_per_cation"],
                s23=at["split_2p3_sqs"]["e_above_hull_meV_per_cation"],
                d23=payload["split_vs_parent_pyrochlore_meV_per_cation"]["2+3"],
                d32=payload["split_vs_parent_pyrochlore_meV_per_cation"]["3+2"],
            )
        )
    summary.extend(f"  - {line}" for line in decomp_lines)
    summary.extend(zh["summary_tail"])

    pdf_path = OUT / "dual_phase_supply_gclp.pdf"
    txt_path = OUT / "dual_phase_supply_gclp.txt"
    try:
        pdf_path.open("ab").close()
    except OSError:
        pdf_path = OUT / "dual_phase_supply_gclp_v2.pdf"
        txt_path = OUT / "dual_phase_supply_gclp_v2.txt"

    pages = ["figure_g1.png", "figure_g2.png"]
    with PdfPages(pdf_path) as pdf:
        text_page(pdf, method)
        for name in pages:
            image_page(pdf, fig_dir / name, captions[name])
        text_page(pdf, summary)
    text = ["\n".join(method), ""]
    for name in pages:
        text.append(captions[name].replace("\n", " "))
        text.append("")
    text.append("\n".join(summary))
    txt_path.write_text("\n".join(text) + "\n", encoding="utf-8")
    print(f"wrote {pdf_path}", flush=True)
    print(f"wrote {txt_path}", flush=True)


def main() -> None:
    payload = build()
    write_json(payload)
    at = payload["at_target"]
    for key, row in at.items():
        print(
            f"{key:20s}  ehull {row['e_above_hull_meV_per_atom']:8.2f} meV/atom  "
            f"{row['eV_per_cation']:.6f} eV/cation",
            flush=True,
        )
    if len(sys.argv) > 1 and sys.argv[1] == "supply":
        write_supply(payload)
    else:
        write_supply(payload)


if __name__ == "__main__":
    main()
