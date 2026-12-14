"""Fluorite conventional-cell schematic in the style of Wolff-Goodrich 2015, Fig. 1.

Two viewing angles. Top row: ideal HfO2 fluorite. Bottom row: the A2Hf2O7
defective fluorite, (RE0.5 Hf0.5)O1.75, with two trivalent cations and one
oxygen vacancy in the conventional cell. Opposite faces that carry the same
color are periodic images of one site.

    python scripts/a2b2o7_hafnate_fig1.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D

ROOT = Path(__file__).resolve().parent.parent
OUT = (
    ROOT
    / "outputs"
    / "a2b2o7_hafnate_sqsgen_cubic"
    / "figures_3d"
    / "wolff_fig1_style.png"
)

BLUE = (72, 108, 190)
YELLOW = (248, 204, 48)
RED = (232, 36, 32)
GREY = (164, 166, 172)
R_CAT = 0.102
R_O = 0.048
# Mild tilt: front face dominates, top and right faces just visible.
OBLIQUE = (16.0, -15.0)


def sprite(rgb: tuple[int, int, int], n: int = 180) -> np.ndarray:
    color = np.array(rgb, dtype=float) / 255.0
    lin = np.linspace(-1.0, 1.0, n)
    xx, yy = np.meshgrid(lin, lin)
    r2 = xx * xx + yy * yy
    mask = r2 <= 1.0
    zz = np.zeros_like(xx)
    zz[mask] = np.sqrt(np.maximum(1.0 - r2[mask], 0.0))
    light = np.array([-0.36, 0.50, 0.79])
    light /= np.linalg.norm(light)
    shade = xx * light[0] + (-yy) * light[1] + zz * light[2]
    shade = np.clip(shade, 0.0, 1.0)
    body = color * (0.32 + 0.74 * shade)[..., None]
    spec = (shade ** 28)[..., None] * 0.28
    rgba = np.zeros((n, n, 4))
    rgba[..., :3] = np.clip(body + spec, 0.0, 1.0)
    edge = np.clip((1.0 - r2) / 0.06, 0.0, 1.0)
    rgba[..., 3] = np.where(mask, np.clip(edge * 5.0, 0.0, 1.0), 0.0)
    return rgba


SPRITES = {key: sprite(rgb) for key, rgb in {
    "blue": BLUE, "yellow": YELLOW, "red": RED, "grey": GREY,
}.items()}


def project(pts: np.ndarray, oblique: bool) -> np.ndarray:
    if not oblique:
        return np.asarray(pts, dtype=float)
    ay, ax = np.radians(OBLIQUE[0]), np.radians(OBLIQUE[1])
    cy, sy = np.cos(ay), np.sin(ay)
    cx, sx = np.cos(ax), np.sin(ax)
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    x1 = cy * x + sy * z
    y1 = y
    z1 = -sy * x + cy * z
    x2 = x1
    y2 = cx * y1 - sx * z1
    z2 = sx * y1 + cx * z1
    return np.column_stack([x2, y2, z2])


def unique_cation(frac: np.ndarray) -> tuple[float, float, float]:
    wrapped = np.mod(np.round(frac, 5), 1.0)
    return tuple(float(v) for v in wrapped)


def cation_key(frac: np.ndarray) -> str:
    site = unique_cation(frac)
    if site in {(0.5, 0.5, 0.0), (0.5, 0.0, 0.5)}:
        return "yellow"
    return "blue"


def atoms(substituted: bool) -> list[tuple[np.ndarray, str, float]]:
    out = []
    for i in (0.0, 1.0):
        for j in (0.0, 1.0):
            for k in (0.0, 1.0):
                frac = np.array([i, j, k])
                key = cation_key(frac) if substituted else "blue"
                out.append((frac, key, R_CAT))
    faces = (
        (0.5, 0.5, 0.0), (0.5, 0.5, 1.0),
        (0.5, 0.0, 0.5), (0.5, 1.0, 0.5),
        (0.0, 0.5, 0.5), (1.0, 0.5, 0.5),
    )
    for frac in faces:
        vec = np.array(frac, dtype=float)
        key = cation_key(vec) if substituted else "blue"
        out.append((vec, key, R_CAT))
    for i in (0.25, 0.75):
        for j in (0.25, 0.75):
            for k in (0.25, 0.75):
                vec = np.array([i, j, k])
                vacancy = substituted and np.allclose(vec, (0.25, 0.25, 0.75))
                out.append((vec, "grey" if vacancy else "red", R_O))
    return out


# Loop order is i, then j, then k, so k changes fastest:
# 0 (0,0,0), 1 (0,0,1), 2 (0,1,0), 3 (0,1,1),
# 4 (1,0,0), 5 (1,0,1), 6 (1,1,0), 7 (1,1,1).
CUBE_EDGES = (
    (0, 4), (0, 2), (0, 1),
    (4, 6), (4, 5), (2, 6),
    (2, 3), (6, 7), (1, 5),
    (1, 3), (5, 7), (3, 7),
)


def segments(kind: str) -> list[np.ndarray]:
    if kind == "cell":
        verts = np.array(
            [[i, j, k] for i in (0.0, 1.0) for j in (0.0, 1.0) for k in (0.0, 1.0)],
            dtype=float,
        )
    else:
        verts = np.array(
            [[i, j, k] for i in (0.25, 0.75) for j in (0.25, 0.75) for k in (0.25, 0.75)],
            dtype=float,
        )
    return [np.vstack([verts[a], verts[b]]) for a, b in CUBE_EDGES]


def stubs() -> list[np.ndarray]:
    length = 0.16
    centers = (
        (0.0, 0.5, 0.5, -1.0, 0.0, 0.0),
        (1.0, 0.5, 0.5, 1.0, 0.0, 0.0),
        (0.5, 0.0, 0.5, 0.0, -1.0, 0.0),
        (0.5, 1.0, 0.5, 0.0, 1.0, 0.0),
    )
    out = []
    for x, y, z, dx, dy, dz in centers:
        start = np.array([x, y, z])
        end = start + length * np.array([dx, dy, dz])
        out.append(np.vstack([start, end]))
    return out


def draw(ax, substituted: bool, oblique: bool) -> None:
    for seg in segments("cell"):
        p = project(seg, oblique)
        if np.linalg.norm(p[1, :2] - p[0, :2]) < 1e-6:
            continue
        ax.plot(p[:, 0], p[:, 1], color="#3c3c3c", lw=0.9, solid_capstyle="round", zorder=1)
    for seg in segments("oxygen"):
        p = project(seg, oblique)
        if np.linalg.norm(p[1, :2] - p[0, :2]) < 1e-6:
            continue
        ax.plot(
            p[:, 0], p[:, 1], color="#4a4a4a", lw=0.8,
            linestyle=(0, (3.2, 2.2)), solid_capstyle="round", zorder=1,
        )
    if not oblique:
        bond = project(np.array([[0.5, 0.0, 0.5], [0.5, 1.0, 0.5]]), False)
        ax.plot(bond[:, 0], bond[:, 1], color="#3c3c3c", lw=0.9, zorder=1)
    else:
        for seg in stubs():
            p = project(seg, True)
            ax.plot(p[:, 0], p[:, 1], color="#3c3c3c", lw=0.9, solid_capstyle="round", zorder=1)

    items = atoms(substituted)
    coords = project(np.vstack([item[0] for item in items]), oblique)
    order = np.argsort(coords[:, 2])
    for index in order:
        _frac, key, radius = items[index]
        x, y, _z = coords[index]
        ax.imshow(
            SPRITES[key],
            extent=(x - radius, x + radius, y - radius, y + radius),
            origin="upper",
            interpolation="bilinear",
            zorder=10 + coords[index, 2],
            aspect="auto",
        )
    span = coords[:, :2]
    pad = 0.20
    ax.set_xlim(span[:, 0].min() - pad, span[:, 0].max() + pad)
    ax.set_ylim(span[:, 1].min() - pad, span[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.axis("off")


def main() -> None:
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    fig, axes = plt.subplots(2, 2, figsize=(8.6, 9.0))
    fig.patch.set_facecolor("white")
    panels = (
        (False, False, r"HfO$_2$    along [001]"),
        (False, True, r"HfO$_2$    oblique"),
        (True, False, r"(RE$_{0.5}$Hf$_{0.5}$)O$_{1.75}$    along [001]"),
        (True, True, r"(RE$_{0.5}$Hf$_{0.5}$)O$_{1.75}$    oblique"),
    )
    for ax, (substituted, oblique, title) in zip(axes.ravel(), panels):
        draw(ax, substituted, oblique)
        ax.set_title(title, fontsize=12, pad=6)
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=tuple(c / 255 for c in BLUE),
               markeredgecolor="none", markersize=13, label="Hf$^{4+}$"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=tuple(c / 255 for c in YELLOW),
               markeredgecolor="none", markersize=13, label="RE$^{3+}$"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=tuple(c / 255 for c in RED),
               markeredgecolor="none", markersize=9, label="O$^{2-}$"),
        Line2D([0], [0], marker="o", color="none", markerfacecolor=tuple(c / 255 for c in GREY),
               markeredgecolor="none", markersize=9, label="vacancy"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, frameon=False, fontsize=12)
    fig.tight_layout(rect=(0, 0.045, 1, 1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=160)
    plt.close(fig)
    print(OUT)


if __name__ == "__main__":
    main()
