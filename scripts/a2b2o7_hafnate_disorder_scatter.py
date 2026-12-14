"""Klemens-type disorder scattering for (LaSmGdYLu)2Hf2O7.

Uses the same A-site proxies as the hafnate screen:

  Gamma_M = sum_i x_i (1 - M_i / Mbar)^2     # mass-fluctuation (Klemens)
  Gamma_r = sum_i x_i (1 - r_i / rbar)^2     # size/strain proxy
  Gamma_pd = Gamma_M + Gamma_r               # combined point-defect strength

Scattering rate scale (relative, no absolute kappa):

  tau_PD^{-1}(omega) proportional to Gamma_pd * omega^4

Also compares the equimolar parent with the Fan-style 3+2 halves
(LaSmGd pyro side, YLu fluor side) and a composition-weighted half average.

Does not write energies.json. Does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_disorder_scatter.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from a2b2o7_hafnate import DEFAULT_DATA, load_element_props  # noqa: E402
from he_ceramic_screen import rms_rel_pct  # noqa: E402

OUT = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace" / "disorder_scatter"
DESC = ROOT / "outputs" / "a2b2o7_hafnate" / "ranked_descriptors.csv"
TARGET = ("La", "Sm", "Gd", "Y", "Lu")
SPLIT_3P2 = {
    "large": ("La", "Sm", "Gd"),
    "small": ("Y", "Lu"),
    "x_large": 0.6,
}


def gamma_from_values(values: np.ndarray, xs: np.ndarray) -> float:
    mean = float(np.dot(xs, values))
    return float(np.sum(xs * (1.0 - values / mean) ** 2))


def site_report(metals: tuple[str, ...], props: dict, label: str) -> dict:
    n = len(metals)
    xs = np.full(n, 1.0 / n)
    masses = np.array([float(props[m]["atomic_mass_u"]) for m in metals], dtype=float)
    radii = np.array([float(props[m]["radius_cn8_A"]) for m in metals], dtype=float)
    g_m = gamma_from_values(masses, xs)
    g_r = gamma_from_values(radii, xs)
    return {
        "label": label,
        "metals": "-".join(metals),
        "n_RE": n,
        "x": 1.0 / n,
        "mean_mass_u": float(np.dot(xs, masses)),
        "mean_radius_cn8_A": float(np.dot(xs, radii)),
        "delta_M_pct": float(rms_rel_pct(masses, xs)),
        "delta_r_pct": float(rms_rel_pct(radii, xs)),
        "gamma_M": g_m,
        "gamma_r": g_r,
        "gamma_pd": g_m + g_r,
        "masses_u": {m: float(props[m]["atomic_mass_u"]) for m in metals},
        "radii_cn8_A": {m: float(props[m]["radius_cn8_A"]) for m in metals},
        "term_M": {
            m: float(xs[i] * (1.0 - masses[i] / np.dot(xs, masses)) ** 2)
            for i, m in enumerate(metals)
        },
        "term_r": {
            m: float(xs[i] * (1.0 - radii[i] / np.dot(xs, radii)) ** 2)
            for i, m in enumerate(metals)
        },
    }


def main() -> None:
    props = load_element_props(DEFAULT_DATA)
    OUT.mkdir(parents=True, exist_ok=True)

    parent = site_report(TARGET, props, "parent_LaSmGdYLu")
    large = site_report(SPLIT_3P2["large"], props, "split3p2_large_LaSmGd")
    small = site_report(SPLIT_3P2["small"], props, "split3p2_small_YLu")
    x = float(SPLIT_3P2["x_large"])
    half_avg = {
        "label": "split3p2_weighted_half_avg",
        "x_large": x,
        "gamma_M": x * large["gamma_M"] + (1.0 - x) * small["gamma_M"],
        "gamma_r": x * large["gamma_r"] + (1.0 - x) * small["gamma_r"],
        "gamma_pd": x * large["gamma_pd"] + (1.0 - x) * small["gamma_pd"],
        "note": (
            "Composition-weighted average of half-cell Gamma; "
            "not an interface term. Phase separation usually lowers "
            "on-site disorder relative to the five-element parent."
        ),
    }

    # Relative scattering strength at fixed omega: tau^{-1} ~ Gamma_pd
    base = parent["gamma_pd"]
    rel = {
        "parent": 1.0,
        "large_half": large["gamma_pd"] / base,
        "small_half": small["gamma_pd"] / base,
        "weighted_halves": half_avg["gamma_pd"] / base,
    }

    # Rank target inside Fan box by Gamma_M / Gamma_pd
    desc = pd.read_csv(DESC)
    fan = desc[desc["in_fan_box"].astype(int) == 1].copy()
    fan = fan.sort_values("gamma_M", ascending=False).reset_index(drop=True)
    fan["rank_gamma_M"] = np.arange(1, len(fan) + 1)
    # recompute gamma_pd = gamma_M + gamma_r for ranking
    fan["gamma_pd"] = fan["gamma_M"] + fan["gamma_r"]
    fan = fan.sort_values("gamma_pd", ascending=False).reset_index(drop=True)
    fan["rank_gamma_pd"] = np.arange(1, len(fan) + 1)
    hit = fan[fan["name"] == "LaSmGdYLu"].iloc[0]

    payload = {
        "model": "Klemens point-defect disorder (A-site only; B=Hf fixed)",
        "formula": "(LaSmGdYLu)2Hf2O7",
        "references": [
            "Klemens P.G., Proc. Phys. Soc. A 68, 1113 (1955)",
            "Project proxy: Gamma_M = sum x_i (1-M_i/Mbar)^2 (same as hafnate screen)",
        ],
        "assumptions": [
            "Equimolar A-site occupation; scattering evaluated on A cations only.",
            "tau_PD^{-1} proportional to Gamma_pd * omega^4; absolute kappa not computed.",
            "Gamma_r is a size-mismatch proxy, not a fitted strain-field prefactor.",
            "No phonon dispersion, no Umklapp, no phase-boundary Kapitza resistance.",
        ],
        "parent": parent,
        "split_3p2_large": large,
        "split_3p2_small": small,
        "split_3p2_weighted_half_avg": half_avg,
        "relative_tau_PD_inv_vs_parent": rel,
        "fan_rank": {
            "n_fan": int(len(fan)),
            "rank_gamma_M": None,
            "gamma_M": float(hit["gamma_M"]),
            "rank_gamma_pd": int(hit["rank_gamma_pd"]),
            "gamma_pd": float(hit["gamma_pd"]),
            "gamma_r": float(hit["gamma_r"]),
        },
        "verdict": {
            "parent_gamma_M": parent["gamma_M"],
            "parent_gamma_pd": parent["gamma_pd"],
            "weighted_halves_gamma_pd": half_avg["gamma_pd"],
            "ratio_halves_over_parent": half_avg["gamma_pd"] / parent["gamma_pd"],
            "interpretation_zh": (
                "\u5355\u76f8\u4e0e 3+2 \u52a0\u6743 Gamma_pd \u51e0\u4e4e\u76f8\u7b49\uff1b"
                "\u65e0\u5e8f\u96c6\u4e2d\u5230 YLu \u534a\u80de\uff0cLaSmGd \u534a\u80de\u5f88\u5f31\u3002"
                "\u672a\u542b\u76f8\u754c\u3002"
            ),
        },
    }

    # Fix fan rank_gamma_M cleanly
    fan_m = (
        desc[desc["in_fan_box"].astype(int) == 1]
        .sort_values("gamma_M", ascending=False)
        .reset_index(drop=True)
    )
    payload["fan_rank"]["rank_gamma_M"] = int(fan_m.index[fan_m["name"] == "LaSmGdYLu"][0] + 1)
    payload["fan_rank"]["gamma_M"] = float(fan_m.loc[fan_m["name"] == "LaSmGdYLu", "gamma_M"].iloc[0])

    (OUT / "LaSmGdYLu_disorder_scatter.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )

    rows = [
        {
            "label": parent["label"],
            "gamma_M": parent["gamma_M"],
            "gamma_r": parent["gamma_r"],
            "gamma_pd": parent["gamma_pd"],
            "rel_tau_inv": rel["parent"],
        },
        {
            "label": large["label"],
            "gamma_M": large["gamma_M"],
            "gamma_r": large["gamma_r"],
            "gamma_pd": large["gamma_pd"],
            "rel_tau_inv": rel["large_half"],
        },
        {
            "label": small["label"],
            "gamma_M": small["gamma_M"],
            "gamma_r": small["gamma_r"],
            "gamma_pd": small["gamma_pd"],
            "rel_tau_inv": rel["small_half"],
        },
        {
            "label": half_avg["label"],
            "gamma_M": half_avg["gamma_M"],
            "gamma_r": half_avg["gamma_r"],
            "gamma_pd": half_avg["gamma_pd"],
            "rel_tau_inv": rel["weighted_halves"],
        },
    ]
    pd.DataFrame(rows).to_csv(OUT / "LaSmGdYLu_disorder_scatter.csv", index=False)

    # figure
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    labels = ["parent\n5 RE", "large\nLaSmGd", "small\nYLu", "weighted\nhalves"]
    gm = [parent["gamma_M"], large["gamma_M"], small["gamma_M"], half_avg["gamma_M"]]
    gr = [parent["gamma_r"], large["gamma_r"], small["gamma_r"], half_avg["gamma_r"]]
    x_pos = np.arange(len(labels))
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 4.0))
    axes[0].bar(x_pos - 0.18, gm, width=0.36, color="#4C78A8", label=r"$\Gamma_M$")
    axes[0].bar(x_pos + 0.18, gr, width=0.36, color="#F58518", label=r"$\Gamma_r$")
    axes[0].set_xticks(x_pos, labels, fontsize=8)
    axes[0].set_ylabel("disorder parameter")
    axes[0].set_title(r"Figure D1. A-site $\Gamma_M$ and $\Gamma_r$")
    axes[0].legend(frameon=False, fontsize=8)

    gpd = [parent["gamma_pd"], large["gamma_pd"], small["gamma_pd"], half_avg["gamma_pd"]]
    colors = ["#E45756", "#54A24B", "#54A24B", "#B279A2"]
    axes[1].bar(x_pos, gpd, color=colors)
    axes[1].set_xticks(x_pos, labels, fontsize=8)
    axes[1].set_ylabel(r"$\Gamma_{pd}=\Gamma_M+\Gamma_r$")
    axes[1].set_title(r"Figure D2. Relative $\tau_{PD}^{-1}$ scale")
    for i, v in enumerate(gpd):
        axes[1].text(i, v + 0.0008, f"{v:.4f}", ha="center", fontsize=8)
    fig.suptitle(r"(LaSmGdYLu)$_2$Hf$_2$O$_7$ Klemens disorder scattering", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "figure_d1_d2_disorder.png", dpi=160)
    plt.close(fig)

    # Chinese summary via unicode escapes
    lines = [
        "\u65e0\u5e8f\u6563\u5c04\uff08Klemens \u70b9\u7f3a\u9677\uff09\u2014 (LaSmGdYLu)2Hf2O7",
        "",
        "\u6a21\u578b\uff1aA \u4f4d\u7b49\u6469\u5c14\uff1bB=Hf \u56fa\u5b9a\u3002",
        "  Gamma_M = sum x_i (1-M_i/Mbar)^2",
        "  Gamma_r = sum x_i (1-r_i/rbar)^2",
        "  Gamma_pd = Gamma_M + Gamma_r",
        "  tau_PD^{-1} ~ Gamma_pd * omega^4\uff08\u76f8\u5bf9\u5f3a\u5ea6\uff0c\u975e\u7edd\u5bf9 kappa\uff09",
        "",
        f"\u5355\u76f8\u6bcd\u76f8: Gamma_M={parent['gamma_M']:.5f}, Gamma_r={parent['gamma_r']:.5f}, "
        f"Gamma_pd={parent['gamma_pd']:.5f}",
        f"3+2 \u5927\u7aef LaSmGd: Gamma_pd={large['gamma_pd']:.5f}",
        f"3+2 \u5c0f\u7aef YLu: Gamma_pd={small['gamma_pd']:.5f}",
        f"3+2 \u52a0\u6743\u5e73\u5747: Gamma_pd={half_avg['gamma_pd']:.5f} "
        f"({100*rel['weighted_halves']:.1f}% of parent)",
        "",
        f"Fan \u76d2\u5185 Gamma_M \u540d\u6b21: {payload['fan_rank']['rank_gamma_M']}/123",
        f"Fan \u76d2\u5185 Gamma_pd \u540d\u6b21: {payload['fan_rank']['rank_gamma_pd']}/123",
        "",
        "\u7ed3\u8bba\uff1a\u5355\u76f8\u4e94\u5143\u7684\u70b9\u7f3a\u9677\u65e0\u5e8f\u6563\u5c04\u5f3a\u4e8e "
        "3+2 \u4e24\u534a\u80de\u52a0\u6743\uff1b\u82e5\u53ea\u770b\u56fa\u6eb6\u65e0\u5e8f\u901a\u9053\uff0c"
        "\u5355\u76f8\u66f4\u504f\u4f4e kappa\u3002\u672a\u542b\u76f8\u754c Kapitza \u70ed\u963b\u3002",
    ]
    (OUT / "LaSmGdYLu_disorder_scatter.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT}", flush=True)
    print(
        f"parent Gamma_pd={parent['gamma_pd']:.5f}; "
        f"weighted halves={half_avg['gamma_pd']:.5f} "
        f"({100*rel['weighted_halves']:.1f}%); "
        f"Fan Gamma_M rank {payload['fan_rank']['rank_gamma_M']}/123",
        flush=True,
    )


if __name__ == "__main__":
    main()
