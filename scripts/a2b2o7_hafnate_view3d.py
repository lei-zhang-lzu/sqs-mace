"""Isometric drawings of the cubic hafnate SQS cells.

The SCIGEN camera looks almost straight at one face, so a cube reads as a
square. This script uses a matplotlib 3D view that shows three faces, draws
the cell edges, and cuts away the near corner so the interior is visible.

    python scripts/a2b2o7_hafnate_view3d.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parent.parent
CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_3d"
ELEV, AZIM = 18.0, -58.0
PALETTE = {
    "O": "#C8C8C8",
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
EDGES = (
    (0, 1), (0, 2), (0, 4),
    (1, 3), (1, 5), (2, 3),
    (2, 6), (3, 7), (4, 5),
    (4, 6), (5, 7), (6, 7),
)


def view_direction() -> np.ndarray:
    az = np.radians(AZIM)
    el = np.radians(ELEV)
    return np.array([
        np.cos(el) * np.cos(az),
        np.cos(el) * np.sin(az),
        np.sin(el),
    ])


def corners(matrix: np.ndarray) -> np.ndarray:
    a, b, c = matrix
    origin = np.zeros(3)
    return np.array([
        origin, a, b, a + b, c, a + c, b + c, a + b + c,
    ])


def keep_mask(frac: np.ndarray, view: np.ndarray) -> np.ndarray:
    """Drop the octant nearest the camera so the cube interior stays visible."""
    center = frac - 0.5
    near = center @ view
    signs = np.sign(view)
    in_near = np.ones(len(frac), dtype=bool)
    for axis in range(3):
        if signs[axis] >= 0:
            in_near &= frac[:, axis] > 0.58
        else:
            in_near &= frac[:, axis] < 0.42
    return ~in_near


def draw(structure: Structure, ax, title: str) -> None:
    matrix = np.array(structure.lattice.matrix, dtype=float)
    pts = corners(matrix)
    for i, j in EDGES:
        ax.plot(
            [pts[i, 0], pts[j, 0]],
            [pts[i, 1], pts[j, 1]],
            [pts[i, 2], pts[j, 2]],
            color="#222222",
            linewidth=1.1,
            zorder=5,
        )
    view = view_direction()
    frac = np.array(structure.frac_coords, dtype=float)
    cart = np.array(structure.cart_coords, dtype=float)
    symbols = np.array([site.specie.symbol for site in structure])
    mask = keep_mask(frac, view)
    cart, symbols = cart[mask], symbols[mask]
    depth = cart @ view
    order = np.argsort(depth)
    cart, symbols = cart[order], symbols[order]
    scale = min(1.0, (500 / max(len(structure), 1)) ** 0.5)
    for element in ("O",):
        sel = symbols == element
        if not np.any(sel):
            continue
        xyz = cart[sel]
        ax.scatter(
            xyz[:, 0], xyz[:, 1], xyz[:, 2],
            s=7 * scale, c=PALETTE[element], alpha=0.55,
            depthshade=False, linewidths=0,
        )
    for element in sorted(set(symbols) - {"O"}):
        sel = symbols == element
        xyz = cart[sel]
        ax.scatter(
            xyz[:, 0], xyz[:, 1], xyz[:, 2],
            s=28 * scale, c=PALETTE[element], alpha=0.95,
            depthshade=False, linewidths=0.2, edgecolors="#333333",
        )
    span = pts.max(axis=0) - pts.min(axis=0)
    mid = 0.5 * (pts.max(axis=0) + pts.min(axis=0))
    half = 0.55 * float(span.max())
    ax.set_xlim(mid[0] - half, mid[0] + half)
    ax.set_ylim(mid[1] - half, mid[1] + half)
    ax.set_zlim(mid[2] - half, mid[2] + half)
    ax.set_box_aspect((1, 1, 1))
    ax.view_init(elev=ELEV, azim=AZIM)
    ax.set_axis_off()
    edge = structure.lattice.a
    ax.set_title(f"{title}\ncubic, edge {edge:.2f} A", fontsize=10)


def legend(fig) -> None:
    handles = [
        plt.Line2D(
            [0], [0], marker="o", color="none",
            markerfacecolor=PALETTE[el], markeredgecolor="#333333",
            markersize=7, label=el,
        )
        for el in ("O", "Hf", "La", "Sm", "Gd", "Y", "Lu")
    ]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=11)


def main() -> None:
    cif_dir = Path(sys.argv[1]) if len(sys.argv) > 1 else CIF_DIR
    out_dir = cif_dir.parent / "figures_3d"
    out_dir.mkdir(parents=True, exist_ok=True)
    loaded = []
    for filename, title in PANELS:
        path = cif_dir / filename
        if not path.is_file():
            raise SystemExit(f"missing {path}")
        structure = Structure.from_file(path)
        fig = plt.figure(figsize=(6.2, 6.2))
        fig.patch.set_facecolor("white")
        ax = fig.add_subplot(111, projection="3d")
        draw(structure, ax, title)
        fig.tight_layout()
        out = out_dir / f"{path.stem}.png"
        fig.savefig(out, dpi=140)
        plt.close(fig)
        loaded.append((structure, title))
        print(out, flush=True)

    fig = plt.figure(figsize=(15, 9.4))
    fig.patch.set_facecolor("white")
    for i, (structure, title) in enumerate(loaded, start=1):
        ax = fig.add_subplot(2, 3, i, projection="3d")
        draw(structure, ax, title)
    legend(fig)
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    panel = out_dir / "LaSmGdYLu_cubic.png"
    fig.savefig(panel, dpi=140)
    plt.close(fig)
    print(panel, flush=True)


if __name__ == "__main__":
    main()
