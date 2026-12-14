"""Full Abeles/Wan + HE-reduced Klemens Gamma for (LaSmGdYLu)2Hf2O7.

Default (complete) model -- Abeles (1963) / Wan et al., as written in
Sci. Rep. 14, 13315 (2024) for cubic oxides:

  Gamma_i = x_i * {
      ((M_i - Mbar)/Mbar)^2
      + (2/9) * (6.4 * gamma_G * (1+nu)/(1-nu))^2 * ((R_i - Rbar)/Rbar)^2
  }
  Gamma_Abeles = sum_i Gamma_i = Gamma_M + Gamma_strain

HE-ceramics reduced form (Wang et al., arXiv:2405.15078) when strain-field
relaxes and force-constant disorder is proxied by lattice disorder:

  Gamma_HE = Gamma_M + 2 * Gamma_r0

Sources (no HuggingFace drop-in for this analytic screen):
  - Abeles B., Phys. Rev. 131, 1906 (1963)
  - Wan et al. form used in Sci. Rep. 2024; worksheets:
    https://github.com/BabbyMatisse/Thermal-Conductivity  (SMath, not Python)
  - Wang/Lan/Song HE ceramic assessment: arXiv:2405.15078 (pyrochlore tested)
  - First-principles BTE stacks (phono3py/kaldo/Phonix on HF) are heavier and
    not used here.

gamma_G is swept (0,1,1.5,2); nu=0.25. Not fitted to measured kappa.

Does not write energies.json. Does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_klemens_full.py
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

OUT = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace" / "disorder_scatter"
TARGET = ("La", "Sm", "Gd", "Y", "Lu")
SPLIT = {
    "parent": TARGET,
    "large_LaSmGd": ("La", "Sm", "Gd"),
    "small_YLu": ("Y", "Lu"),
}
NU = 0.25
GAMMA_GRID = (0.0, 1.0, 1.5, 2.0)
DEFAULT_GAMMA = 1.5
# Abeles / Wan numerical factor in front of (eps * DeltaR/R)^2
ABELES_PREFACTOR = (2.0 / 9.0) * (6.4**2)  # ~= 9.1022


def site_arrays(metals: tuple[str, ...], props: dict):
    n = len(metals)
    xs = np.full(n, 1.0 / n)
    masses = np.array([float(props[m]["atomic_mass_u"]) for m in metals], dtype=float)
    radii = np.array([float(props[m]["radius_cn8_A"]) for m in metals], dtype=float)
    return xs, masses, radii


def gamma_m_r0(xs: np.ndarray, masses: np.ndarray, radii: np.ndarray) -> tuple[float, float]:
    mbar = float(np.dot(xs, masses))
    rbar = float(np.dot(xs, radii))
    g_m = float(np.sum(xs * ((masses - mbar) / mbar) ** 2))
    g_r0 = float(np.sum(xs * ((radii - rbar) / rbar) ** 2))
    return g_m, g_r0


def eps0(gamma_g: float, nu: float) -> float:
    """gamma_G * (1+nu)/(1-nu)."""
    return float(gamma_g * (1.0 + nu) / (1.0 - nu))


def gamma_strain_abeles(g_r0: float, gamma_g: float, nu: float) -> float:
    """(2/9)*(6.4*eps0)^2 * Gamma_r0."""
    return float(ABELES_PREFACTOR * (eps0(gamma_g, nu) ** 2) * g_r0)


def gamma_he_reduced(g_m: float, g_r0: float) -> float:
    return float(g_m + 2.0 * g_r0)


def block_for(metals: tuple[str, ...], props: dict, label: str) -> dict:
    xs, masses, radii = site_arrays(metals, props)
    g_m, g_r0 = gamma_m_r0(xs, masses, radii)
    sweep = []
    for g in GAMMA_GRID:
        g_s = gamma_strain_abeles(g_r0, g, NU)
        sweep.append(
            {
                "gamma_G": g,
                "nu": NU,
                "eps0": eps0(g, NU),
                "Abeles_prefactor": ABELES_PREFACTOR,
                "Gamma_M": g_m,
                "Gamma_r0": g_r0,
                "Gamma_strain_Abeles": g_s,
                "Gamma_Abeles": g_m + g_s,  # default complete model
                "Gamma_HE_reduced": gamma_he_reduced(g_m, g_r0),
                "mass_fraction_of_Abeles": g_m / (g_m + g_s) if (g_m + g_s) > 0 else 1.0,
            }
        )
    default = next(s for s in sweep if s["gamma_G"] == DEFAULT_GAMMA)
    return {
        "label": label,
        "metals": "-".join(metals),
        "Gamma_M": g_m,
        "Gamma_r0": g_r0,
        "default_gamma_G": DEFAULT_GAMMA,
        "default_nu": NU,
        "default_model": "Abeles_Wan_SciRep2024",
        "default": default,
        "gamma_G_sweep": sweep,
    }


def main() -> None:
    props = load_element_props(DEFAULT_DATA)
    OUT.mkdir(parents=True, exist_ok=True)

    blocks = {key: block_for(metals, props, key) for key, metals in SPLIT.items()}
    parent = blocks["parent"]
    large = blocks["large_LaSmGd"]
    small = blocks["small_YLu"]
    x = 0.6

    def weighted(key: str, gamma_g: float) -> float:
        def pick(block):
            return next(s[key] for s in block["gamma_G_sweep"] if s["gamma_G"] == gamma_g)

        return x * pick(large) + (1.0 - x) * pick(small)

    compare_rows = []
    for g in GAMMA_GRID:
        p = next(s for s in parent["gamma_G_sweep"] if s["gamma_G"] == g)
        halves = weighted("Gamma_Abeles", g)
        compare_rows.append(
            {
                "gamma_G": g,
                "nu": NU,
                "parent_Gamma_Abeles": p["Gamma_Abeles"],
                "parent_Gamma_M": p["Gamma_M"],
                "parent_Gamma_strain_Abeles": p["Gamma_strain_Abeles"],
                "parent_mass_fraction": p["mass_fraction_of_Abeles"],
                "parent_Gamma_HE_reduced": p["Gamma_HE_reduced"],
                "halves_Gamma_Abeles": halves,
                "ratio_halves_over_parent_Abeles": halves / p["Gamma_Abeles"]
                if p["Gamma_Abeles"] > 0
                else float("nan"),
            }
        )

    payload = {
        "default_model": "Abeles/Wan complete Gamma (Sci. Rep. 2024 Eq. form)",
        "formula": "(LaSmGdYLu)2Hf2O7",
        "site": "A-site equimolar; B=Hf fixed",
        "poisson_nu": NU,
        "default_gruneisen": DEFAULT_GAMMA,
        "Abeles_prefactor_2_9_times_6p4_sq": ABELES_PREFACTOR,
        "fitting_status": (
            "gamma_G swept, not least-squares fit; no in-repo measured kappa "
            "for this hafnate series."
        ),
        "model_catalog": {
            "Abeles_Wan": {
                "use_as_default": True,
                "equation": (
                    "Gamma = sum x[(dM/M)^2 + (2/9)(6.4*gamma_G*(1+nu)/(1-nu))^2 (dR/R)^2]"
                ),
                "papers": [
                    "Abeles B., Phys. Rev. 131, 1906 (1963)",
                    "Wan et al. form; Sci. Rep. 14, 13315 (2024) Eqs. 21-23",
                ],
                "code_assets": [
                    "https://github.com/BabbyMatisse/Thermal-Conductivity (SMath worksheets)",
                ],
            },
            "HE_reduced_Wang2024": {
                "use_as_default": False,
                "equation": "Gamma = Gamma_M + 2*Gamma_r0",
                "papers": [
                    "Wang, Lan, Song, arXiv:2405.15078 (rocksalt + pyrochlore HE ceramics)",
                ],
                "note": "Strain-field term dropped; lattice disorder proxies force-constant disorder.",
            },
            "not_used_here": [
                "phono3py / Ph3pyWF / kaldo -- DFT or MLIP BTE (heavy)",
                "HuggingFace Phonix / auto-kappa -- anharmonic phonon DB, not analytic HE screen",
            ],
        },
        "blocks": blocks,
        "parent_vs_3p2_halves": compare_rows,
        "default_row": next(r for r in compare_rows if r["gamma_G"] == DEFAULT_GAMMA),
    }

    (OUT / "LaSmGdYLu_klemens_full.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    pd.DataFrame(compare_rows).to_csv(OUT / "LaSmGdYLu_klemens_full_sweep.csv", index=False)

    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False
    gvals = list(GAMMA_GRID)
    fig, ax = plt.subplots(figsize=(7.4, 4.5))
    ax.plot(
        gvals,
        [r["parent_Gamma_Abeles"] for r in compare_rows],
        "o-",
        color="#E45756",
        label="parent Abeles/Wan",
    )
    ax.plot(
        gvals,
        [r["halves_Gamma_Abeles"] for r in compare_rows],
        "s--",
        color="#4C78A8",
        label="3+2 weighted halves",
    )
    ax.plot(
        gvals,
        [r["parent_Gamma_HE_reduced"] for r in compare_rows],
        "^:",
        color="#54A24B",
        label="parent HE-reduced (gamma-independent)",
    )
    ax.axvline(DEFAULT_GAMMA, color="#333333", ls=":", lw=0.8)
    ax.set_xlabel(r"Gruneisen $\gamma_G$ (assumed; $\nu=0.25$)")
    ax.set_ylabel(r"point-defect $\Gamma$")
    ax.set_title("Figure K1. Abeles/Wan vs HE-reduced Gamma (LaSmGdYLu)")
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(OUT / "figure_k1_klemens_full.png", dpi=160)
    plt.close(fig)

    d = payload["default_row"]
    p0 = parent["default"]
    lines = [
        "Complete Abeles/Wan Klemens Gamma -- (LaSmGdYLu)2Hf2O7",
        "",
        "Default model: Abeles/Wan (Sci. Rep. 2024); not bare Gamma_M+Gamma_r.",
        f"nu={NU}, default gamma_G={DEFAULT_GAMMA} (sweep, not kappa fit)",
        f"Abeles prefactor (2/9)*(6.4)^2 = {ABELES_PREFACTOR:.4f}",
        f"Gamma_M={parent['Gamma_M']:.5f}",
        f"Gamma_r0={parent['Gamma_r0']:.5f}",
        f"Gamma_strain={p0['Gamma_strain_Abeles']:.5f}",
        f"Gamma_Abeles parent={d['parent_Gamma_Abeles']:.5f} "
        f"(mass fraction {100*d['parent_mass_fraction']:.1f}%)",
        f"Gamma_Abeles 3+2 halves={d['halves_Gamma_Abeles']:.5f} "
        f"({100*d['ratio_halves_over_parent_Abeles']:.1f}% of parent)",
        f"Gamma_HE_reduced parent={d['parent_Gamma_HE_reduced']:.5f}",
        "",
        "Sources: Abeles 1963; Sci.Rep.2024 + github.com/BabbyMatisse/Thermal-Conductivity;",
        "HE reduced arXiv:2405.15078. HF Phonix/phono3py = BTE path, not used here.",
        "No in-repo measured kappa => gamma_G not least-squares fitted.",
    ]
    (OUT / "LaSmGdYLu_klemens_full.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'LaSmGdYLu_klemens_full.json'}", flush=True)
    print(
        f"Abeles/Wan gamma_G={DEFAULT_GAMMA}: parent={d['parent_Gamma_Abeles']:.5f}, "
        f"halves={d['halves_Gamma_Abeles']:.5f} "
        f"({100*d['ratio_halves_over_parent_Abeles']:.1f}%)",
        flush=True,
    )


if __name__ == "__main__":
    main()
