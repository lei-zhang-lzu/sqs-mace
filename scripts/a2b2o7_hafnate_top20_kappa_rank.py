"""Rank top-20 by Abeles/Wan point-defect Gamma using each composition's
best split (from prior MACE mix-P ranking).

Higher Gamma_Abeles => stronger disorder scattering => lower expected lattice
kappa (relative rank only; not W/m/K).

For each parent:
  - parent_Gamma_Abeles on the five RE A-site
  - halves_Gamma_Abeles = x*Gamma(large) + (1-x)*Gamma(small) for best split
  - rank_by = halves_Gamma_Abeles (split-aware disorder channel)

Default: gamma_G=1.5, nu=0.25 (Abeles/Wan Sci.Rep.2024 form).

Does not write energies.json.

    python scripts/a2b2o7_hafnate_top20_kappa_rank.py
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
from a2b2o7_hafnate_klemens_full import (  # noqa: E402
    DEFAULT_GAMMA,
    NU,
    block_for,
)

DATA = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace"
OUT = DATA / "disorder_scatter"


def main() -> None:
    props = load_element_props(DEFAULT_DATA)
    short = pd.read_csv(DATA / "shortlist_top20.csv")
    dual = pd.read_csv(DATA / "ranked_dual_phase.csv")
    best = pd.read_csv(DATA / "supply" / "best_split_per_parent.csv")

    rows = []
    for _, b in best.iterrows():
        parent = str(b["parent"])
        split = str(b["best_split"])
        g = dual[(dual["parent"] == parent) & (dual["split"] == split)].iloc[0]
        metals = tuple(str(short.loc[short["name"] == parent, "A"].iloc[0]).split("-"))
        large = tuple(str(g["large"]).split("-"))
        small = tuple(str(g["small"]).split("-"))
        x = float(g["x_large"])

        p_blk = block_for(metals, props, parent)
        l_blk = block_for(large, props, "large")
        s_blk = block_for(small, props, "small")
        p_def = p_blk["default"]
        l_def = l_blk["default"]
        s_def = s_blk["default"]
        halves = x * l_def["Gamma_Abeles"] + (1.0 - x) * s_def["Gamma_Abeles"]
        he_p = p_def["Gamma_HE_reduced"]
        he_h = x * l_def["Gamma_HE_reduced"] + (1.0 - x) * s_def["Gamma_HE_reduced"]

        rows.append(
            {
                "rank_gamma_M": int(b["rank_gamma_M"]),
                "parent": parent,
                "best_split": split,
                "large": "-".join(large),
                "small": "-".join(small),
                "x_large": x,
                "mixP_meV": float(b["best_mixP"]),
                "parent_Gamma_M": p_blk["Gamma_M"],
                "parent_Gamma_Abeles": p_def["Gamma_Abeles"],
                "large_Gamma_Abeles": l_def["Gamma_Abeles"],
                "small_Gamma_Abeles": s_def["Gamma_Abeles"],
                "halves_Gamma_Abeles": halves,
                "parent_Gamma_HE_reduced": he_p,
                "halves_Gamma_HE_reduced": he_h,
                "ratio_halves_over_parent": halves / p_def["Gamma_Abeles"],
            }
        )

    df = pd.DataFrame(rows)
    # low-kappa rank: higher Abeles Gamma first
    df = df.sort_values("halves_Gamma_Abeles", ascending=False).reset_index(drop=True)
    df.insert(0, "rank_kappa_proxy_halves", np.arange(1, len(df) + 1))
    df_parent = df.sort_values("parent_Gamma_Abeles", ascending=False).reset_index(drop=True)
    parent_rank = {n: i + 1 for i, n in enumerate(df_parent["parent"])}
    df["rank_kappa_proxy_parent"] = df["parent"].map(parent_rank)

    OUT.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT / "top20_kappa_proxy_rank_Abeles.csv", index=False)

    summary = {
        "rank_metric": "halves_Gamma_Abeles (best MACE split; Abeles/Wan; higher => lower kappa proxy)",
        "gamma_G": DEFAULT_GAMMA,
        "nu": NU,
        "caveats": [
            "Relative disorder-scattering rank only; not absolute W/m/K.",
            "Assumes similar Umklapp/baseline phonons across the shortlist.",
            "Weighted half Gamma is not a full effective-medium kappa.",
            "MACE GCLP still favors single-phase pyro; split rank is conditional.",
        ],
        "top5_low_kappa_proxy": df.head(5)[
            [
                "rank_kappa_proxy_halves",
                "parent",
                "best_split",
                "halves_Gamma_Abeles",
                "parent_Gamma_Abeles",
                "mixP_meV",
            ]
        ].to_dict(orient="records"),
        "LaSmGdYLu": df[df["parent"] == "LaSmGdYLu"][
            [
                "rank_kappa_proxy_halves",
                "rank_kappa_proxy_parent",
                "halves_Gamma_Abeles",
                "parent_Gamma_Abeles",
                "best_split",
            ]
        ].to_dict(orient="records"),
    }
    (OUT / "top20_kappa_proxy_rank_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )

    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    plot = df.sort_values("halves_Gamma_Abeles", ascending=True)
    colors = ["#E45756" if n == "LaSmGdYLu" else "#4C78A8" for n in plot["parent"]]
    fig, ax = plt.subplots(figsize=(8.5, 6.2))
    y = np.arange(len(plot))
    ax.barh(y, plot["halves_Gamma_Abeles"], color=colors)
    ax.set_yticks(y, [f"{r.parent} {r.best_split}" for r in plot.itertuples()], fontsize=8)
    ax.set_xlabel(r"weighted-half $\Gamma_{\mathrm{Abeles}}$ (higher => lower $\kappa$ proxy)")
    ax.set_title("Figure K2. Top-20 kappa proxy rank by best-split Abeles/Wan Gamma")
    fig.tight_layout()
    fig.savefig(OUT / "figure_k2_top20_kappa_proxy.png", dpi=160)
    plt.close(fig)

    print(f"wrote {OUT / 'top20_kappa_proxy_rank_Abeles.csv'}", flush=True)
    print("top5 (low-kappa proxy):", flush=True)
    print(
        df.head(5)[
            ["rank_kappa_proxy_halves", "parent", "best_split", "halves_Gamma_Abeles"]
        ].to_string(index=False),
        flush=True,
    )


if __name__ == "__main__":
    main()
