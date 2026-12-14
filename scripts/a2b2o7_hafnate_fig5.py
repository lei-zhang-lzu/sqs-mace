"""Fluorite SQS drawings in the style of Wolff-Goodrich 2015, Figure 5.

Blue spheres are Hf4+, yellow spheres are the trivalent rare earths, red
spheres are oxygen, and grey spheres are the oxygen vacancies. Grey sticks
are the nearest cation-oxygen bonds. The paper's figure also overlays the
relaxed coordinates; these cells are the unrelaxed SQS, so only one position
is drawn.

    python scripts/a2b2o7_hafnate_fig5.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parent.parent
CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_3d"

BLUE = (58, 96, 176)
YELLOW = (246, 198, 42)
RED = (228, 48, 40)
GREY = (148, 150, 156)
BOND = "#A7A7A7"
# Absolute radii in angstrom. The conventional-cell figure used 0.10 a.
R_CAT = 0.58
R_O = 0.34
R_VAC = 0.28
# Close to the paper's Figure 5: one face in front, a little of the top and side.
AY, AX = 20.0, -12.0

PANELS = (
    ("LaSmGdYLu_2p3_fragYGdLu_fluorite_init.cif", "(YGdLu)$_2$Hf$_2$O$_7$", "2+3"),
    ("LaSmGdYLu_3p2_fragYLu_fluorite_init.cif", "(YLu)$_2$Hf$_2$O$_7$", "3+2"),
    ("LaSmGdYLu_fluorite_init.cif", "(LaSmGdYLu)$_2$Hf$_2$O$_7$", "single"),
)


def sprite(rgb: tuple[int, int, int], n: int = 96) -> np.ndarray:
    color = np.array(rgb, dtype=float) / 255.0
    lin = np.linspace(-1.0, 1.0, n)
    xx, yy = np.meshgrid(lin, lin)
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.zeros_like(xx)
    zz[mask] = np.sqrt(np.maximum(1.0 - r2[mask], 0.0))
    light = np.array([-0.36, 0.50, 0.79])
    light /= np.linalg.norm(light)
    shade = np.clip(xx * light[0] + (-yy) * light[1] + zz * light[2], 0.0, 1.0)
    body = color * (0.32 + 0.74 * shade)[..., None]
    rgba = np.zeros((n, n, 4))
    rgba[..., :3] = np.clip(body + (shade ** 28)[..., None] * 0.28, 0.0, 1.0)
    edge = np.clip((1.0 - r2) / 0.06, 0.0, 1.0)
    rgba[..., 3] = np.where(mask, np.clip(edge * 5.0, 0.0, 1.0), 0.0)
    return rgba


SPRITES = {
    "blue": sprite(BLUE),
    "yellow": sprite(YELLOW),
    "red": sprite(RED),
    "grey": sprite(GREY),
}


def project(pts: np.ndarray) -> np.ndarray:
    ay, ax = np.radians(AY), np.radians(AX)
    cy, sy = np.cos(ay), np.sin(ay)
    cx, sx = np.cos(ax), np.sin(ax)
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    x1 = cy * x + sy * z
    z1 = -sy * x + cy * z
    y2 = cx * y - sx * z1
    z2 = sx * y + cx * z1
    return np.column_stack([x1, y2, z2])


def conventional_n(n_cation: int) -> int:
    n = int(round((n_cation / 4.0) ** (1.0 / 3.0)))
    if 4 * n ** 3 != n_cation:
        raise RuntimeError(f"cation count {n_cation} is not 4 N^3")
    return n


def anion_grid(n: int, lattice) -> np.ndarray:
    sites = []
    for ix in range(n):
        for iy in range(n):
            for iz in range(n):
                for ox in (0.25, 0.75):
                    for oy in (0.25, 0.75):
                        for oz in (0.25, 0.75):
                            sites.append(((ix + ox) / n, (iy + oy) / n, (iz + oz) / n))
    return lattice.get_cartesian_coords(np.array(sites))


def scene(structure: Structure):
    symbols = [site.specie.symbol for site in structure]
    cart = np.array(structure.cart_coords, dtype=float)
    frac = np.array(structure.frac_coords, dtype=float)
    cation = np.array([sym != "O" for sym in symbols])
    oxygen = ~cation
    n_cell = conventional_n(int(cation.sum()))
    a_conv = structure.lattice.a / n_cell
    ideal = anion_grid(n_cell, structure.lattice)
    # Vacancies are anion-grid points with no oxygen on them.
    d_o = structure.lattice.get_all_distances(
        structure.lattice.get_fractional_coords(ideal), frac[oxygen]
    )
    vacant = d_o.min(axis=1) > 0.45
    vac_cart = ideal[vacant]
    cutoff = 1.15 * a_conv * np.sqrt(3.0) / 4.0
    bonds = []
    cat_frac = frac[cation]
    cat_cart = cart[cation]
    for origin_f, origin_c in zip(frac[oxygen], cart[oxygen]):
        delta = cat_frac - origin_f
        delta -= np.round(delta)
        vec = structure.lattice.get_cartesian_coords(delta)
        dist = np.linalg.norm(vec, axis=1)
        near = dist < cutoff
        for end in origin_c + vec[near]:
            # Keep sticks inside the cube. A bond into a periodic image
            # would stick out of the cell with no atom at its end.
            if np.any(end < -0.05) or np.any(end > structure.lattice.a + 0.05):
                continue
            bonds.append((origin_c, end))
    atoms = []
    for xyz, sym, is_cation in zip(cart, symbols, cation):
        if not is_cation:
            continue
        atoms.append((xyz, "blue" if sym == "Hf" else "yellow", R_CAT))
    for xyz in cart[oxygen]:
        atoms.append((xyz, "red", R_O))
    for xyz in vac_cart:
        atoms.append((xyz, "grey", R_VAC))
    counts = {sym: symbols.count(sym) for sym in sorted(set(symbols))}
    counts["vac"] = int(vacant.sum())
    counts["N"] = n_cell
    counts["a"] = structure.lattice.a
    return bonds, atoms, counts


def cell_edges(length: float) -> list[np.ndarray]:
    corners = np.array(
        [[i, j, k] for i in (0.0, length) for j in (0.0, length) for k in (0.0, length)],
        dtype=float,
    )
    pairs = (
        (0, 4), (0, 2), (0, 1),
        (4, 6), (4, 5), (2, 6),
        (2, 3), (6, 7), (1, 5),
        (1, 3), (5, 7), (3, 7),
    )
    return [np.vstack([corners[a], corners[b]]) for a, b in pairs]


def draw(ax, bonds, atoms, length: float) -> None:
    for seg in cell_edges(length):
        p = project(seg)
        ax.plot(p[:, 0], p[:, 1], color="#222222", lw=1.05, solid_capstyle="round", zorder=2)
    projected_bonds = []
    for start, end in bonds:
        projected_bonds.append(project(np.vstack([start, end])))
    coords = []
    for xyz, _key, _radius in atoms:
        coords.append(xyz)
    coords = project(np.vstack(coords))
    for seg in projected_bonds:
        ax.plot(
            seg[:, 0], seg[:, 1], color=BOND, lw=0.55,
            solid_capstyle="round", zorder=1,
        )
    order = np.argsort(coords[:, 2])
    for index in order:
        _xyz, key, radius = atoms[index]
        x, y, z = coords[index]
        ax.imshow(
            SPRITES[key],
            extent=(x - radius, x + radius, y - radius, y + radius),
            origin="upper", interpolation="bilinear",
            zorder=10 + z, aspect="auto",
        )
    span = coords[:, :2]
    pad = 0.8
    ax.set_xlim(span[:, 0].min() - pad, span[:, 0].max() + pad)
    ax.set_ylim(span[:, 1].min() - pad, span[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.axis("off")


def legend(fig) -> None:
    handles = [
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor=tuple(c / 255 for c in BLUE),
               markeredgecolor="none", markersize=12, label="Hf$^{4+}$"),
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor=tuple(c / 255 for c in YELLOW),
               markeredgecolor="none", markersize=12, label="RE$^{3+}$"),
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor=tuple(c / 255 for c in RED),
               markeredgecolor="none", markersize=8, label="O$^{2-}$"),
        Line2D([0], [0], marker="o", color="none",
               markerfacecolor=tuple(c / 255 for c in GREY),
               markeredgecolor="none", markersize=8, label="vacancy"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=11)


def main() -> None:
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    loaded = []
    for filename, formula, tag in PANELS:
        structure = Structure.from_file(CIF_DIR / filename)
        bonds, atoms, counts = scene(structure)
        loaded.append((tag, formula, bonds, atoms, counts))
        fig = plt.figure(figsize=(6.4, 6.6))
        fig.patch.set_facecolor("white")
        ax = fig.add_subplot(111)
        draw(ax, bonds, atoms, counts["a"])
        re_txt = " ".join(
            f"{el}{counts[el]}" for el in ("Y", "La", "Sm", "Gd", "Lu") if counts.get(el)
        )
        ax.set_title(
            f"{tag}  fluorite SQS   {formula}\n"
            f"{counts['N']}$\\times${counts['N']}$\\times${counts['N']},  "
            f"edge {counts['a']:.2f} A\n{re_txt}  "
            f"Hf{counts.get('Hf', 0)}  O{counts.get('O', 0)}  "
            f"vac{counts['vac']}",
            fontsize=11,
        )
        legend(fig)
        fig.tight_layout(rect=(0, 0.05, 1, 1))
        out = OUT_DIR / f"wolff_fig5_{Path(filename).stem}.png"
        fig.savefig(out, dpi=140)
        plt.close(fig)
        print(out, counts, "bonds", len(bonds), flush=True)

    fig = plt.figure(figsize=(15.2, 5.6))
    fig.patch.set_facecolor("white")
    for i, (tag, formula, bonds, atoms, counts) in enumerate(loaded, start=1):
        ax = fig.add_subplot(1, 3, i)
        draw(ax, bonds, atoms, counts["a"])
        ax.set_title(
            f"{tag}  {formula}\n{counts['N']}$\\times${counts['N']}$\\times${counts['N']}",
            fontsize=11,
        )
    legend(fig)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    panel = OUT_DIR / "wolff_fig5_fluorite.png"
    fig.savefig(panel, dpi=130)
    plt.close(fig)
    print(panel, flush=True)


if __name__ == "__main__":
    main()
