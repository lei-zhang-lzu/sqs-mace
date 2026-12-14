"""Wolff-Goodrich figures 2-7 for the two-cell dual phase.

Each split is two crystals, not one interface cell:
2+3 is pyrochlore (LaSm)2Hf2O7 plus fluorite (YGdLu)2Hf2O7,
3+2 is pyrochlore (LaSmGd)2Hf2O7 plus fluorite (YLu)2Hf2O7.

The fluorite (YLu) numbers are the run already stored in figures_wolff.
Pyrochlore disorders only the A site. Fluorite disorders cations and
oxygen vacancies. Same rigid-ion potential as a2b2o7_hafnate_wolff_figs.

    python scripts/a2b2o7_hafnate_wolff_dual.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from pymatgen.core import Structure

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import a2b2o7_hafnate as haf
import a2b2o7_hafnate_wolff_figs as W

CIF_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "cifs"
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "dual"
PREV = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "summary.json"
KJ = W.EV_TO_KJ

CIFS = {
    "py_2p3": CIF_DIR / "LaSmGdYLu_2p3_fragLaSm_pyrochlore_init.cif",
    "fl_2p3": CIF_DIR / "LaSmGdYLu_2p3_fragYGdLu_fluorite_init.cif",
    "py_3p2": CIF_DIR / "LaSmGdYLu_3p2_fragLaSmGd_pyrochlore_init.cif",
    "fl_3p2": CIF_DIR / "LaSmGdYLu_3p2_fragYLu_fluorite_init.cif",
}


def load_cif(path):
    st = Structure.from_file(path)
    symbols = [site.specie.symbol for site in st]
    return symbols, np.array(st.cart_coords, dtype=float), float(st.lattice.a)


def pyro_random(a_conv, n, metals, rng):
    st = haf.pyrochlore_conventional(a_conv, "La", "Hf")
    if n != 1:
        st.make_supercell([n, n, n])
    symbols = [site.specie.symbol for site in st]
    idx = [i for i, s in enumerate(symbols) if s == "La"]
    each = len(idx) // len(metals)
    bag = [m for m in metals for _ in range(each)]
    rng.shuffle(bag)
    for i, metal in zip(idx, bag):
        symbols[i] = metal
    return symbols, np.array(st.cart_coords, dtype=float), float(st.lattice.a)


def fluor_random(a_conv, n, metals, rng):
    each = (2 * n ** 3) // len(metals)
    spec = [m for m in metals for _ in range(each)] + ["Hf"] * (2 * n ** 3)
    return W.random_cell(n, a_conv, spec, rng)


def sqs_pyro_n1(a_conv):
    import sqsgenerator as sqs

    host = haf.pyrochlore_conventional(a_conv, "La", "Hf")
    cfg = {
        "iterations": 80000,
        "sublattice_mode": "split",
        "structure": {
            "lattice": host.lattice.matrix.tolist(),
            "coords": host.frac_coords.tolist(),
            "species": [site.specie.symbol for site in host],
        },
        "composition": [{"sites": "La", "La": 8, "Sm": 8}],
        "shell_weights": {1: 1.0, 2: 0.5, 3: 0.25},
        "max_results_per_objective": 1,
        "seed": [1],
        "thread_config": [1],
    }
    parsed = sqs.parse_config(cfg)
    if type(parsed).__name__ == "ParseError":
        raise RuntimeError(f"sqs {parsed.key}: {parsed.msg}")
    best = sqs.optimize(parsed).best()
    out = sqs.to_pymatgen(best.structure())
    symbols = [site.specie.symbol for site in out]
    return symbols, np.array(out.cart_coords, dtype=float), float(out.lattice.a), float(best.objective)


def per_cation(energy, symbols):
    n_cat = sum(s != "O" for s in symbols)
    return energy / n_cat


def relax_one(symbols, pos, length, steps):
    energy, new_pos, new_sym = W.relax(symbols, pos, length, steps=steps)
    return per_cation(energy, new_sym), new_sym, new_pos


def sample_random(kind, a_conv, n, metals, n_sample, steps, rng, tag):
    vals = []
    positions = []
    symbols = []
    for i in range(n_sample):
        if kind == "pyro":
            sym, pos, length = pyro_random(a_conv, n, metals, rng)
        else:
            sym, pos, length = fluor_random(a_conv, n, metals, rng)
        e, sym_r, pos_r = relax_one(sym, pos, length, steps)
        vals.append(e)
        positions.append(pos_r)
        symbols.append(sym_r)
        print(f"{tag} random {i + 1}/{n_sample}  {e:.4f} eV/cation", flush=True)
    return np.array(vals), symbols, positions, length


def running(values, ref):
    c = np.cumsum(values)
    mean = c / np.arange(1, len(values) + 1)
    return (mean - ref) * KJ


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(11)
    print("compiling", flush=True)
    W.get_energy()

    _, _, a_py_2 = load_cif(CIFS["py_2p3"])
    a_py = a_py_2 / 2.0
    _, _, a_fl_2 = load_cif(CIFS["fl_2p3"])
    a_fl = a_fl_2 / 3.0
    _, _, a_py3 = load_cif(CIFS["py_3p2"])

    # Size series for the 2+3 pyrochlore, which tiles at every N.
    print("pyrochlore (LaSm) N=1", flush=True)
    e1, _, _, _ = sample_random("pyro", a_py, 1, ("La", "Sm"), 12, 50, rng, "py N1")
    s1, p1, l1, obj1 = sqs_pyro_n1(a_py)
    e1_sqs, s1r, p1r = relax_one(s1, p1, l1, 80)
    print("pyrochlore (LaSm) N=2", flush=True)
    e2, sym2, pos2, l2 = sample_random("pyro", a_py, 2, ("La", "Sm"), 8, 40, rng, "py N2")
    s2, p2, l2_sqs = load_cif(CIFS["py_2p3"])
    e2_sqs, s2r, p2r = relax_one(s2, p2, l2_sqs, 50)

    print("fluorite (YGdLu) N=3", flush=True)
    e_yg, sym_yg, pos_yg, l_yg = sample_random(
        "fluor", a_fl, 3, ("Y", "Gd", "Lu"), 12, 50, rng, "fl YGdLu"
    )
    s_yg, p_yg, l_yg_sqs = load_cif(CIFS["fl_2p3"])
    e_yg_sqs, s_yg_r, p_yg_r = relax_one(s_yg, p_yg, l_yg_sqs, 60)

    print("pyrochlore (LaSmGd) N=3", flush=True)
    e_lsg, sym_lsg, pos_lsg, l_lsg = sample_random(
        "pyro", a_py3 / 3.0, 3, ("La", "Sm", "Gd"), 4, 30, rng, "py LaSmGd"
    )
    s_lsg, p_lsg, l_lsg_sqs = load_cif(CIFS["py_3p2"])
    e_lsg_sqs, s_lsg_r, p_lsg_r = relax_one(s_lsg, p_lsg, l_lsg_sqs, 30)

    prev = json.loads(PREV.read_text(encoding="utf-8"))
    e_ylu = np.array(prev["energies"]["3"], dtype=float)
    e_ylu_sqs = float(prev["e324"])
    e_ylu_96 = float(prev["e96"])
    e_ylu_n2 = np.array(prev["energies"]["2"], dtype=float)

    payload = {
        "py_n1_random": e1.tolist(),
        "py_n1_sqs": e1_sqs,
        "py_n1_obj": obj1,
        "py_n2_random": e2.tolist(),
        "py_n2_sqs": e2_sqs,
        "fl_ygdlu_random": e_yg.tolist(),
        "fl_ygdlu_sqs": e_yg_sqs,
        "py_lsg_random": e_lsg.tolist(),
        "py_lsg_sqs": e_lsg_sqs,
        "fl_ylu_random": e_ylu.tolist(),
        "fl_ylu_sqs": e_ylu_sqs,
        "fl_ylu_96": e_ylu_96,
        "fl_ylu_n2": e_ylu_n2.tolist(),
    }
    (OUT_DIR / "summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    np.savez_compressed(
        OUT_DIR / "relaxed.npz",
        s1=np.array(s1), p1=p1, s1r=np.array(s1r), p1r=p1r,
        s2=np.array(s2), p2=p2, s2r=np.array(s2r), p2r=p2r,
        s_yg=np.array(s_yg), p_yg=p_yg, s_yg_r=np.array(s_yg_r), p_yg_r=p_yg_r,
        s_lsg=np.array(s_lsg), p_lsg=p_lsg, s_lsg_r=np.array(s_lsg_r), p_lsg_r=p_lsg_r,
    )
    plot(payload, {
        "n1": (s1, p1, s1r, p1r, l1, sym2, pos2, l2),
        "n2": (s2, p2, s2r, p2r, l2_sqs),
        "yg": (s_yg, p_yg, s_yg_r, p_yg_r, l_yg_sqs, sym_yg, pos_yg),
        "lsg": (s_lsg, p_lsg, s_lsg_r, p_lsg_r, l_lsg_sqs, sym_lsg, pos_lsg),
    })


def hist_panel(ax, random_e, sqs_e, title):
    delta = (random_e - random_e.mean()) * KJ
    mark = (sqs_e - random_e.mean()) * KJ
    lo, hi = float(delta.min()), float(delta.max())
    pad = max(0.2 * (hi - lo), 0.08)
    bins = 8 if len(delta) >= 16 else max(5, len(delta) // 2)
    ax.hist(delta, bins=bins, range=(lo - pad, hi + pad), color="#4C78A8", alpha=0.9, edgecolor="white")
    ax.set_xlim(lo - pad, hi + pad)
    ax.axvline(0.0, color="#333333", lw=1.0)
    if lo - pad <= mark <= hi + pad:
        ax.axvline(mark, color="#F58518", lw=1.8)
        ax.text(0.02, 0.95, f"SQS {mark:.1f}", transform=ax.transAxes, va="top", fontsize=9)
    else:
        side = "left" if mark < lo else "right"
        ax.text(
            0.98, 0.95, f"SQS {mark:.0f}\noff scale, {side}",
            transform=ax.transAxes, ha="right", va="top", fontsize=9, color="#F58518",
        )
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("kJ/mol per cation")


def plot(payload, packs):
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False

    # Figure 2: size convergence of each phase that has more than one size.
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 4.2))
    # Fluorite panel reuses the stored (YLu) size series, which is the 3+2 fluorite.
    prev = json.loads(PREV.read_text(encoding="utf-8"))
    ref5 = float(np.mean(prev["energies"]["5"]))
    colors = {"2": "#B279A2", "3": "#F58518", "4": "#4C78A8", "5": "#54A24B"}
    labels = {"2": "2x2x2", "3": "3x3x3", "4": "4x4x4", "5": "5x5x5"}
    for key, color in colors.items():
        vals = np.array(prev["energies"][key], dtype=float)
        c = np.cumsum(vals) / np.arange(1, len(vals) + 1)
        axes[0].plot(np.arange(1, len(c) + 1), (c - ref5) * KJ, color=color, lw=1.5, label=labels[key])
    axes[0].axhline(0.0, color="#444444", lw=0.7)
    axes[0].set_title("3+2 fluorite (YLu)$_2$Hf$_2$O$_7$")
    axes[0].set_ylabel("mean energy - 5x5x5 (kJ/mol)")
    axes[0].legend(frameon=False, fontsize=8, loc="lower right")
    py_ref = float(np.mean(payload["py_n2_random"]))
    for vals, label, color in (
        (payload["py_n1_random"], "1x1x1, 88 atoms", "#E45756"),
        (payload["py_n2_random"], "2x2x2, 704 atoms", "#4C78A8"),
    ):
        vals = np.array(vals, dtype=float)
        c = np.cumsum(vals) / np.arange(1, len(vals) + 1)
        axes[1].plot(np.arange(1, len(c) + 1), (c - py_ref) * KJ, color=color, lw=1.5, label=label)
    axes[1].axhline(0.0, color="#444444", lw=0.7)
    axes[1].set_title("2+3 pyrochlore (LaSm)$_2$Hf$_2$O$_7$")
    axes[1].set_ylabel("mean energy - 2x2x2 (kJ/mol)")
    axes[1].legend(frameon=False, fontsize=8, loc="center right")
    for ax in axes:
        ax.set_xlabel("number of random samples")
    fig.suptitle("Size convergence (Fig. 2)", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig2_dual.png", dpi=140)
    plt.close(fig)

    # Figure 3: SQS versus same-size random for all four cells.
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 7.2))
    panels = (
        (np.array(payload["py_n2_random"]), payload["py_n2_sqs"], "2+3 pyrochlore (LaSm)$_2$Hf$_2$O$_7$"),
        (np.array(payload["fl_ygdlu_random"]), payload["fl_ygdlu_sqs"], "2+3 fluorite (YGdLu)$_2$Hf$_2$O$_7$"),
        (np.array(payload["py_lsg_random"]), payload["py_lsg_sqs"], "3+2 pyrochlore (LaSmGd)$_2$Hf$_2$O$_7$"),
        (np.array(payload["fl_ylu_random"]), payload["fl_ylu_sqs"], "3+2 fluorite (YLu)$_2$Hf$_2$O$_7$"),
    )
    for ax, (random_e, sqs_e, title) in zip(axes.ravel(), panels):
        hist_panel(ax, random_e, sqs_e, title)
    fig.suptitle("SQS versus the same-size random mean (Fig. 3)", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig3_dual.png", dpi=140)
    plt.close(fig)

    # Figure 4: same-size absolute error, small cell versus large cell.
    def gap(sqs, random_e):
        return abs(sqs - float(np.mean(random_e))) * KJ

    fig, axes = plt.subplots(1, 2, figsize=(8.4, 4.0))
    axes[0].bar(
        [0, 1],
        [gap(payload["fl_ylu_96"], payload["fl_ylu_n2"]), gap(payload["fl_ylu_sqs"], payload["fl_ylu_random"])],
        color=["#E45756", "#F58518"],
    )
    axes[0].set_xticks([0, 1], ["96 sites", "324 sites"])
    axes[0].set_title("3+2 fluorite (YLu)$_2$Hf$_2$O$_7$")
    axes[1].bar(
        [0, 1],
        [gap(payload["py_n1_sqs"], payload["py_n1_random"]), gap(payload["py_n2_sqs"], payload["py_n2_random"])],
        color=["#E45756", "#F58518"],
    )
    axes[1].set_xticks([0, 1], ["88 atoms", "704 atoms"])
    axes[1].set_title("2+3 pyrochlore (LaSm)$_2$Hf$_2$O$_7$")
    for ax in axes:
        ax.set_ylabel("|SQS - random mean| (kJ/mol)")
    fig.suptitle("Same-size comparison (Fig. 4)", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig4_dual.png", dpi=140)
    plt.close(fig)

    # Figure 5: unrelaxed (dark) and relaxed (pale) for the four generated cells.
    ylu_npz = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "relaxed_cache.npz"
    cache = np.load(ylu_npz, allow_pickle=True)
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 9.6))
    overlays = (
        (packs["n2"][0], packs["n2"][1], packs["n2"][2], packs["n2"][3], packs["n2"][4], "2+3 pyrochlore (LaSm)"),
        (packs["yg"][0], packs["yg"][1], packs["yg"][2], packs["yg"][3], packs["yg"][4], "2+3 fluorite (YGdLu)"),
        (packs["lsg"][0], packs["lsg"][1], packs["lsg"][2], packs["lsg"][3], packs["lsg"][4], "3+2 pyrochlore (LaSmGd)"),
        (list(cache["s324_0"]), cache["p324_0"], list(cache["s324"]), cache["p324"], 3 * W.A_CONV, "3+2 fluorite (YLu)"),
    )
    for ax, (s0, p0, s1, p1, length, title) in zip(axes.ravel(), overlays):
        draw_overlay(ax, list(s0), np.asarray(p0), list(s1), np.asarray(p1), float(length), title)
    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=PALETTE[name], markersize=7, label=name)
        for name in ("Hf", "La", "Sm", "Gd", "Y", "Lu", "O")
    ]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=8)
    fig.suptitle("Dark: unrelaxed. Pale tip: scaled displacement (Fig. 5)", fontsize=12)
    fig.tight_layout(rect=(0, 0.05, 1, 0.90))
    fig.savefig(OUT_DIR / "fig5_dual.png", dpi=130)
    plt.close(fig)

    # Figure 6 and 7 use the packs collected above.
    s1, p1, s1r, p1r, l1, sym2, pos2, l2 = packs["n1"]
    s2, p2, s2r, p2r, l2_sqs = packs["n2"]
    s_yg, p_yg, s_yg_r, p_yg_r, l_yg_sqs, sym_yg, pos_yg = packs["yg"]
    s_lsg, p_lsg, s_lsg_r, p_lsg_r, l_lsg_sqs, sym_lsg, pos_lsg = packs["lsg"]
    a_py = l2_sqs / 2.0

    fig = plot_pyro_correlation(p1r, s1r, l1, p2r, s2r, l2_sqs, a_py)
    fig.savefig(OUT_DIR / "fig6_dual.png", dpi=140)
    plt.close(fig)

    # Figure 7: RE-O radial distribution, SQS versus the random average.
    fig, axes = plt.subplots(2, 2, figsize=(9.6, 7.0))
    rdf_jobs = (
        (s2r, p2r, l2_sqs, sym2, pos2, "2+3 pyrochlore RE-O", first_shells(s2, p2, l2_sqs)),
        (s_yg_r, p_yg_r, l_yg_sqs, sym_yg, pos_yg, "2+3 fluorite RE-O", first_shells(s_yg, p_yg, l_yg_sqs)),
        (s_lsg_r, p_lsg_r, l_lsg_sqs, sym_lsg, pos_lsg, "3+2 pyrochlore RE-O", first_shells(s_lsg, p_lsg, l_lsg_sqs)),
    )
    # Fourth panel uses the stored YLu random positions if present.
    for ax, (sqs_s, sqs_p, length, rand_s, rand_p, title, marks) in zip(axes.ravel(), rdf_jobs):
        draw_rdf(ax, sqs_s, sqs_p, rand_s, rand_p, length, title, marks)
    draw_ylu_rdf(axes[1, 1], cache)
    fig.suptitle("RE-O radial distribution after relaxation (Fig. 7)", fontsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "fig7_dual.png", dpi=130)
    plt.close(fig)
    print("wrote", OUT_DIR, flush=True)


def project(pts):
    ay, ax = np.radians(20.0), np.radians(-12.0)
    cy, sy = np.cos(ay), np.sin(ay)
    cx, sx = np.cos(ax), np.sin(ax)
    x, y, z = pts[:, 0], pts[:, 1], pts[:, 2]
    x1 = cy * x + sy * z
    z1 = -sy * x + cy * z
    y2 = cx * y - sx * z1
    z2 = sx * y + cx * z1
    return np.column_stack([x1, y2, z2]), z2


PALETTE = {
    "Hf": "#2E4C9A", "La": "#C45C26", "Sm": "#E2B423", "Gd": "#7DAB56",
    "Y": "#3C9A78", "Lu": "#6B5B95", "O": "#D62828",
}
CUBE_EDGES = (
    (0, 4), (0, 2), (0, 1), (4, 6), (4, 5), (2, 6),
    (2, 3), (6, 7), (1, 5), (1, 3), (5, 7), (3, 7),
)
BOND_CUTOFF = 2.85


def lighten(hex_color):
    r = int(hex_color[1:3], 16)
    g = int(hex_color[3:5], 16)
    b = int(hex_color[5:7], 16)
    return "#{:02x}{:02x}{:02x}".format((r + 255) // 2, (g + 255) // 2, (b + 255) // 2)


def draw_overlay(ax, s0, p0, s1, p1, length, title):
    """Ball-and-stick of one cell. Dark is unrelaxed, pale is relaxed.

    Cells above 500 atoms are cropped to one conventional-cell corner.
    A 2376-atom cube drawn in full is only a speckle field.
    """
    p0 = np.asarray(p0, dtype=float)
    p1 = np.asarray(p1, dtype=float)
    s0 = list(s0)
    s1 = list(s1)
    n = len(s0)
    cropped = n > 500
    if cropped:
        scale = max(2, int(round((n ** (1.0 / 3.0)) / 4.0)))
        window = length / scale
    else:
        window = length
    inside = np.all((p0 >= -0.05) & (p0 <= window + 0.05), axis=1)
    oxy = np.array([s == "O" for s in s0]) & inside
    cat = np.array([s != "O" for s in s0]) & inside
    if oxy.any() and cat.any():
        dest = p0[cat]
        for start in p0[oxy]:
            delta = dest - start
            delta -= length * np.round(delta / length)
            dist = np.linalg.norm(delta, axis=1)
            for end in start + delta[dist < BOND_CUTOFF]:
                if np.any(end < -0.35) or np.any(end > window + 0.35):
                    continue
                seg, _ = project(np.vstack([start, end]))
                ax.plot(seg[:, 0], seg[:, 1], color="#C8C8C8", lw=0.35, zorder=1)
    corners = np.array(
        [
            [0, 0, 0], [0, 0, window], [0, window, 0], [0, window, window],
            [window, 0, 0], [window, 0, window], [window, window, 0], [window, window, window],
        ],
        dtype=float,
    )
    xy_c, _ = project(corners)
    for i, j in CUBE_EDGES:
        ax.plot(
            [xy_c[i, 0], xy_c[j, 0]], [xy_c[i, 1], xy_c[j, 1]],
            color="#222222", lw=0.7, zorder=2,
        )
    idx = np.where(inside)[0]
    delta = p1[idx] - p0[idx]
    delta -= length * np.round(delta / length)
    moved = np.linalg.norm(delta, axis=1)
    # A 0.05 A shift is invisible on a 11 A cell. The pale tip is the
    # displacement magnified so that the largest one spans about a third of the edge.
    scale = min(24.0, 0.28 * window / max(float(moved.max()), 1e-4))
    tips = p0[idx] + scale * delta
    xy, depth = project(p0[idx])
    xy_tip, _ = project(tips)
    for i in range(len(idx)):
        ax.plot(
            [xy[i, 0], xy_tip[i, 0]], [xy[i, 1], xy_tip[i, 1]],
            color="#E6B8A8", lw=0.45, zorder=3,
        )
    order = np.argsort(depth)
    for index in order:
        element = s0[idx[index]]
        size = 16 if element == "O" else 42
        ax.scatter(
            [xy[index, 0]], [xy[index, 1]], s=size,
            c=PALETTE.get(element, "#888888"), linewidths=0, zorder=10 + depth[index],
        )
        ax.scatter(
            [xy_tip[index, 0]], [xy_tip[index, 1]], s=size * 0.55,
            c=lighten(PALETTE.get(element, "#888888")), linewidths=0, zorder=11 + depth[index],
        )
    margin = np.vstack([xy_c, xy_tip])
    pad = 0.03 * (margin.max() - margin.min())
    ax.set_xlim(margin[:, 0].min() - pad, margin[:, 0].max() + pad)
    ax.set_ylim(margin[:, 1].min() - pad, margin[:, 1].max() + pad)
    ax.set_aspect("equal")
    ax.axis("off")
    where = "corner: one conventional cell\n" if cropped else ""
    ax.set_title(f"{title}\n{where}pale tip = displacement x{scale:.0f}", fontsize=9)


def pair_mask(symbols, kinds):
    return np.array([s in kinds for s in symbols])


RE = {"La", "Sm", "Gd", "Y", "Lu"}


def first_shells(symbols, positions, length):
    """Ideal cation-oxygen distances of the unrelaxed cell, one value per distinct shell."""
    pos = np.asarray(positions, dtype=float)
    sym = list(symbols)
    re_i = [i for i, s in enumerate(sym) if s in RE]
    ox = pos[np.array([s == "O" for s in sym])]
    if not re_i or len(ox) == 0:
        return []
    delta = ox - pos[re_i[0]]
    delta -= length * np.round(delta / length)
    dist = np.sort(np.linalg.norm(delta, axis=1))
    dist = dist[(dist > 1.6) & (dist < 3.3)]
    groups = []
    for value in dist:
        if groups and value - groups[-1][-1] < 0.08:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [float(np.mean(group)) for group in groups]


def draw_rdf(ax, sqs_s, sqs_p, rand_s, rand_p, length, title, marks=None):
    rmax, dr = 6.0, 0.03
    curves = []
    r = None
    for sym, pos in zip(rand_s, rand_p):
        rr, g = W.rdf_hist(
            pos[pair_mask(sym, RE)], pos[pair_mask(sym, {"O"})], length, rmax, dr, False
        )
        r, curves = rr, curves + [g]
    if curves:
        ax.plot(r, np.mean(curves, axis=0), color="#333333", lw=1.3, label="random mean")
    rr, g = W.rdf_hist(
        sqs_p[pair_mask(sqs_s, RE)], sqs_p[pair_mask(sqs_s, {"O"})], length, rmax, dr, False
    )
    ax.plot(rr, g, color="#F58518", lw=1.2, label="SQS")
    for mark in marks or []:
        ax.axvline(mark, color="#222222", lw=0.6, ls="--")
    ax.set_xlim(1.5, rmax)
    ax.set_title(title, fontsize=10)
    ax.set_xlabel("r (\u00c5)")
    ax.set_ylabel("g(r)")
    ax.legend(frameon=False, fontsize=8)


def draw_ylu_rdf(ax, cache):
    # Random 3x3x3 fluorite positions were stored as rsym{i}, rpos{i}.
    keys = [k for k in cache.files if k.startswith("rsym")]
    rand_s, rand_p = [], []
    for key in keys:
        i = key.replace("rsym", "")
        rand_s.append(list(cache[key]))
        rand_p.append(cache[f"rpos{i}"])
    if not rand_s:
        ax.set_axis_off()
        return
    draw_rdf(
        ax, list(cache["s324"]), cache["p324"], rand_s, rand_p, 3 * W.A_CONV,
        "3+2 fluorite RE-O",
        first_shells(list(cache["s324_0"]), cache["p324_0"], 3 * W.A_CONV),
    )


def plot_pyro_correlation(p1, s1, l1, p2, s2, l2, a_conv):
    """A-site pair error of the 88-atom SQS minus the 704-atom SQS."""
    def a_sites(symbols, positions, length, n):
        st = haf.pyrochlore_conventional(a_conv, "La", "Hf")
        if n != 1:
            st.make_supercell([n, n, n])
        ideal_sym = [site.specie.symbol for site in st]
        ideal = np.array(st.cart_coords)
        a_idx = [i for i, s in enumerate(ideal_sym) if s == "La"]
        ideal_a = ideal[a_idx]
        re = np.array([s in RE for s in symbols])
        spec = W.assign_to_sites(ideal_a, [s for s, keep in zip(symbols, re) if keep], positions[re], length)
        return spec, ideal_a

    spec1, pos1 = a_sites(s1, p1, l1, 1)
    spec2, pos2 = a_sites(s2, p2, l2, 2)
    # The 88-atom cell only contains three distinct A-A distances.
    # Longer shells are the same pairs seen through the periodic boundary.
    d = pos1 - pos1[0]
    d -= l1 * np.round(d / l1)
    shells = np.unique(np.round(np.linalg.norm(d, axis=1), 3))
    shells = shells[shells > 0.4]
    e1 = np.array(W.shell_error(spec1, spec1, pos1, pos1, l1, shells, True))
    e2 = np.array(W.shell_error(spec2, spec2, pos2, pos2, l2, shells, True))
    diff = e2 - e1
    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    xs = np.arange(len(diff))
    colors = ["#E45756" if v > 0 else "#4C78A8" for v in diff]
    ax.bar(xs, diff, color=colors, edgecolor="#333333", width=0.62)
    ax.axhline(0.0, color="#333333", lw=0.8)
    for x, value in zip(xs, diff):
        if abs(value) < 1e-4:
            ax.plot([x], [0.0], marker="o", color="#333333", ms=4.5, zorder=3)
            ax.text(x, 0.005, "0", ha="center", va="bottom", fontsize=8)
        else:
            ax.text(x, value - 0.004, f"{value:.3f}", ha="center", va="top", fontsize=8)
    ax.set_xticks(xs, [f"{shell:.2f} \u00c5" for shell in shells])
    ax.set_ylim(-0.07, 0.025)
    ax.set_xlabel("A-A distance")
    ax.set_ylabel("error(704) - error(88)")
    ax.set_title(
        "2+3 pyrochlore A site, three shells in the 88-atom cell\n"
        "red: 88 closer    blue: 704 closer"
    )
    fig.tight_layout()
    return fig


def redraw():
    """Redraw figures 5 and 6 from the saved relaxation. Does not recompute energies."""
    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    z = np.load(OUT_DIR / "relaxed.npz", allow_pickle=True)
    ylu = np.load(PREV.parent / "relaxed_cache.npz", allow_pickle=True)
    lengths = {key: load_cif(path)[2] for key, path in CIFS.items()}
    packs = {
        "n1": (None, None, list(z["s1r"]), z["p1r"], lengths["py_2p3"] / 2.0, None, None, None),
        "n2": (list(z["s2"]), z["p2"], list(z["s2r"]), z["p2r"], lengths["py_2p3"]),
        "yg": (list(z["s_yg"]), z["p_yg"], list(z["s_yg_r"]), z["p_yg_r"], lengths["fl_2p3"], None, None),
        "lsg": (list(z["s_lsg"]), z["p_lsg"], list(z["s_lsg_r"]), z["p_lsg_r"], lengths["py_3p2"], None, None),
    }
    # Reuse the figure-5 block by calling plot's drawing through a tiny payload-free path.
    cache_holder = {"cache": ylu}
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 9.6))
    overlays = (
        (*packs["n2"], "2+3 pyrochlore (LaSm)"),
        (*packs["yg"][:5], "2+3 fluorite (YGdLu)"),
        (*packs["lsg"][:5], "3+2 pyrochlore (LaSmGd)"),
        (list(ylu["s324_0"]), ylu["p324_0"], list(ylu["s324"]), ylu["p324"], 3 * W.A_CONV, "3+2 fluorite (YLu)"),
    )
    del cache_holder
    for ax, (s0, p0, s1, p1, length, title) in zip(axes.ravel(), overlays):
        draw_overlay(ax, list(s0), np.asarray(p0), list(s1), np.asarray(p1), float(length), title)
    from matplotlib.lines import Line2D
    handles = [
        Line2D([0], [0], marker="o", color="none", markerfacecolor=PALETTE[name], markersize=7, label=name)
        for name in ("Hf", "La", "Sm", "Gd", "Y", "Lu", "O")
    ]
    fig.legend(handles=handles, loc="lower center", ncol=7, frameon=False, fontsize=8)
    fig.suptitle("Dark: unrelaxed. Pale tip: scaled displacement (Fig. 5)", fontsize=12)
    fig.tight_layout(rect=(0, 0.05, 1, 0.90))
    fig.savefig(OUT_DIR / "fig5_dual.png", dpi=130)
    plt.close(fig)
    fig = plot_pyro_correlation(
        z["p1r"], list(z["s1r"]), lengths["py_2p3"] / 2.0,
        z["p2r"], list(z["s2r"]), lengths["py_2p3"], lengths["py_2p3"] / 2.0,
    )
    fig.savefig(OUT_DIR / "fig6_dual.png", dpi=140)
    plt.close(fig)
    print("rewrote fig5 and fig6", OUT_DIR, flush=True)


def replot():
    """Redraw figures 2-7 in English from the saved energies. Fig. 7 rebuilds the random cells."""
    payload = json.loads((OUT_DIR / "summary.json").read_text(encoding="utf-8"))
    z = np.load(OUT_DIR / "relaxed.npz", allow_pickle=True)
    lengths = {key: load_cif(path)[2] for key, path in CIFS.items()}
    print("compiling", flush=True)
    W.get_energy()
    rng = np.random.default_rng(11)
    a_py = lengths["py_2p3"] / 2.0
    a_fl = lengths["fl_2p3"] / 3.0
    # Same sample order as main(), so the random cells match the saved energies.
    print("pyrochlore (LaSm) N=1", flush=True)
    sample_random("pyro", a_py, 1, ("La", "Sm"), 12, 50, rng, "py N1")
    print("pyrochlore (LaSm) N=2", flush=True)
    _, sym2, pos2, l2 = sample_random("pyro", a_py, 2, ("La", "Sm"), 8, 40, rng, "py N2")
    print("fluorite (YGdLu) N=3", flush=True)
    _, sym_yg, pos_yg, _ = sample_random("fluor", a_fl, 3, ("Y", "Gd", "Lu"), 12, 50, rng, "fl YGdLu")
    print("pyrochlore (LaSmGd) N=3", flush=True)
    _, sym_lsg, pos_lsg, _ = sample_random(
        "pyro", lengths["py_3p2"] / 3.0, 3, ("La", "Sm", "Gd"), 4, 30, rng, "py LaSmGd"
    )
    plot(payload, {
        "n1": (None, None, list(z["s1r"]), z["p1r"], a_py, sym2, pos2, l2),
        "n2": (list(z["s2"]), z["p2"], list(z["s2r"]), z["p2r"], lengths["py_2p3"]),
        "yg": (list(z["s_yg"]), z["p_yg"], list(z["s_yg_r"]), z["p_yg_r"], lengths["fl_2p3"], sym_yg, pos_yg),
        "lsg": (
            list(z["s_lsg"]), z["p_lsg"], list(z["s_lsg_r"]), z["p_lsg_r"],
            lengths["py_3p2"], sym_lsg, pos_lsg,
        ),
    })


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--redraw":
        redraw()
    elif len(sys.argv) > 1 and sys.argv[1] == "--replot":
        replot()
    else:
        main()
