"""Draw hafnate SQS cells with the SCIGEN cell figure.

Same call as ``SCIGEN/script/mat_utils.py:vis_structure``:
``plot_atoms(..., radii=0.25, rotation='5x,5y,90z')``.
The SCIGEN palette has four colors; these cells have more species, so each
element gets its own color and oxygen stays gray. The axes and rotation match.

    python scripts/a2b2o7_hafnate_view.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
from ase import Atoms
from ase.visualize.plot import plot_atoms
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parent.parent

CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen" / "figures"
ROT = "5x,5y,90z"
# SCIGEN palette, then extra stops so La/Sm/Gd/Y/Lu/Hf stay distinct.
PALETTE = {
    "O": "#D0D0D0",
    "Hf": "#277DA1",
    "Y": "#43AA8B",
    "La": "#F94144",
    "Sm": "#F8961E",
    "Gd": "#90BE6D",
    "Lu": "#577590",
    "Dy": "#F9C74F",
    "Ho": "#B5179E",
    "Er": "#4D908E",
    "Tm": "#F9844A",
    "Yb": "#277DA1",
}

PANELS = (
    ("LaSmGdYLu_2p3_fragLaSm_pyrochlore_init.cif", "2+3 pyrochlore  (LaSm)2Hf2O7"),
    ("LaSmGdYLu_2p3_fragYGdLu_fluorite_init.cif", "2+3 fluorite  (YGdLu)2Hf2O7"),
    ("LaSmGdYLu_3p2_fragLaSmGd_pyrochlore_init.cif", "3+2 pyrochlore  (LaSmGd)2Hf2O7"),
    ("LaSmGdYLu_3p2_fragYLu_fluorite_init.cif", "3+2 fluorite  (YLu)2Hf2O7"),
    ("LaSmGdYLu_pyrochlore_init.cif", "single pyrochlore  (LaSmGdYLu)2Hf2O7"),
    ("LaSmGdYLu_fluorite_init.cif", "single fluorite  (LaSmGdYLu)2Hf2O7"),
)


def to_atoms(structure: Structure) -> Atoms:
    return Atoms(
        [site.specie.symbol for site in structure],
        positions=structure.cart_coords.copy(),
        cell=structure.lattice.matrix.copy(),
        pbc=True,
    )


def colors_for(symbols: list[str]) -> list[str]:
    missing = sorted({s for s in symbols if s not in PALETTE})
    if missing:
        raise SystemExit(f"no color for {missing}")
    return [PALETTE[s] for s in symbols]


def draw(atoms: Atoms, ax, title: str) -> None:
    symbols = list(atoms.symbols)
    # 0.25 is the SCIGEN radius. On cells of hundreds of atoms it fills the box.
    radius = 0.25 if len(atoms) <= 400 else 0.12
    plot_atoms(atoms, ax, radii=radius, colors=colors_for(symbols), rotation=ROT)
    ax.set_title(title, fontsize=11)
    ax.set_xlabel(r"$x_1\ (\AA)$")
    ax.set_ylabel(r"$x_2\ (\AA)$")


def legend(fig) -> None:
    handles = [
        plt.Line2D([0], [0], marker="o", color="none", markerfacecolor=PALETTE[el], markersize=8, label=el)
        for el in ("O", "Hf", "La", "Sm", "Gd", "Y", "Lu")
    ]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=11)


def main() -> None:
    cif_dir = CIF_DIR
    out_dir = OUT_DIR
    if len(sys.argv) > 1:
        cif_dir = Path(sys.argv[1])
        out_dir = cif_dir.parent / "figures"
    out_dir.mkdir(parents=True, exist_ok=True)
    loaded = []
    for filename, title in PANELS:
        path = cif_dir / filename
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        atoms = to_atoms(Structure.from_file(path))
        loaded.append((atoms, title, path.stem))
        fig, ax = plt.subplots(figsize=(6, 5))
        fig.patch.set_facecolor("white")
        draw(atoms, ax, title)
        fig.tight_layout()
        out = out_dir / f"{path.stem}.png"
        fig.savefig(out, dpi=160)
        plt.close(fig)
        print(out, flush=True)

    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    fig.patch.set_facecolor("white")
    for ax, (atoms, title, _) in zip(axes.ravel(), loaded):
        draw(atoms, ax, title)
    legend(fig)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    panel = out_dir / "LaSmGdYLu_dual_phase.png"
    fig.savefig(panel, dpi=160)
    plt.close(fig)
    print(panel, flush=True)


if __name__ == "__main__":
    main()
