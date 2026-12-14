"""子课题 1.1：A2B2O7 型高熵氧化物的描述符表。

立项书把设计对象定为 B 位 Hf、A 位五元稀土。A 池取性质表里全部三价且有
CN=8 半径的阳离子（含 Lu、Tm），不读 ``_screen_exclude``。C(10,5)=252。
焦绿石和缺陷萤石都保留，半径比只作结构标签。

本步只算价态、配位数、氧化物熔点、A 位离子半径方差、电负性方差和构型熵。
混合焓留给后一步 DFT，这里不借用 AO2 的 Pitike 二元焓。

    python scripts/a2b2o7_fluorite_screen.py
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from itertools import combinations
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

DEFAULT_DATA = ROOT / "data" / "he_ceramic" / "element_properties.json"
DEFAULT_OUT = ROOT / "outputs" / "a2b2o7_subtask11"
B_ION = "Hf"
N_A = 5
FLUORITE_R_MAX = 1.46
PYROCHLORE_R_MAX = 1.78
# Named in the proposal, absent from element_properties.json.
NAMED_BUT_ABSENT = ("Ta", "V", "Ti", "Nd", "Eu")
KNOWN = {
    frozenset(("Y", "Ho", "Er", "Yb", "Lu")): "YHoErYbLu",
    frozenset(("Y", "La", "Sm", "Gd", "Lu")): "YLaSmGdLu",
}


def pop_var(values: np.ndarray) -> float:
    bar = float(np.mean(values))
    return float(np.mean((values - bar) ** 2))


def structure_label(r_ratio: float) -> str:
    if r_ratio < FLUORITE_R_MAX:
        return "defect_fluorite"
    if r_ratio <= PYROCHLORE_R_MAX:
        return "pyrochlore"
    return "above_pyrochlore"


def load_elements(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))["elements"]


def a_pool_of(elements: dict) -> tuple[str, ...]:
    pool = []
    for metal, rec in elements.items():
        if int(rec["valence"]) == 3 and rec.get("radius_cn8_A") is not None:
            pool.append(metal)
    return tuple(pool)


def describe(a: tuple[str, ...], elements: dict) -> dict:
    radii = np.array([float(elements[m]["radius_cn8_A"]) for m in a], dtype=float)
    chi = np.array([float(elements[m]["pauling_chi"]) for m in a], dtype=float)
    tm = np.array([float(elements[m]["Tm_oxide_C"]) for m in a], dtype=float)
    r_a = float(np.mean(radii))
    r_b = float(elements[B_ION]["radius_cn6_A"])
    r_ratio = r_a / r_b
    radius_var = pop_var(radii)
    chi_var = pop_var(chi)
    key = frozenset(a)
    return {
        "formula": f"({''.join(a)})2(Hf)2O7",
        "A": "-".join(a),
        "B": B_ION,
        "known_fiber": KNOWN.get(key, ""),
        "valence_A": 3,
        "valence_B": int(elements[B_ION]["valence"]),
        "cn_A": 8,
        "cn_B": 6,
        "structure": structure_label(r_ratio),
        "r_A_over_r_B": r_ratio,
        "r_A_mean_A": r_a,
        "r_B_cn6_A": r_b,
        "radius_var_A_A2": radius_var,
        "radius_SD_A": math.sqrt(radius_var * len(a) / (len(a) - 1)),
        "chi_var_A": chi_var,
        "sigma_chi_A": math.sqrt(chi_var),
        "Tm_A_mean_C": float(np.mean(tm)),
        "Tm_min_C": float(min(float(np.min(tm)), float(elements[B_ION]["Tm_oxide_C"]))),
        "Tm_HfO2_C": float(elements[B_ION]["Tm_oxide_C"]),
        "delta_S_mix_A_over_R": math.log(N_A),
        "delta_S_mix_cation_over_R": -(
            N_A * (0.5 / N_A) * math.log(0.5 / N_A) + 0.5 * math.log(0.5)
        ),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = p.parse_args()
    elements = load_elements(args.data)
    if B_ION not in elements:
        raise SystemExit(f"missing B-site {B_ION}")
    pool = a_pool_of(elements)
    rows = [describe(a, elements) for a in combinations(pool, N_A)]
    df = pd.DataFrame(rows)
    df = df.sort_values(
        ["radius_var_A_A2", "chi_var_A", "formula"],
        ascending=[False, False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    df.insert(0, "rank_radius_var", np.arange(1, len(df) + 1))

    out = args.out if args.out.is_absolute() else ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    table = out / "ranked_A5Hf.csv"
    df.to_csv(table, index=False)
    summary = {
        "subtask": "1.1",
        "target": "A-site pentanary rare-earth hafnate, (RE)2Hf2O7",
        "A_pool": list(pool),
        "B": B_ION,
        "n_formulas": int(len(df)),
        "n_defect_fluorite": int((df["structure"] == "defect_fluorite").sum()),
        "n_pyrochlore": int((df["structure"] == "pyrochlore").sum()),
        "delta_S_mix_A_over_R": math.log(N_A),
        "named_in_proposal_absent_from_table": list(NAMED_BUT_ABSENT),
        "not_in_this_step": (
            "Mixing enthalpy is a later DFT descriptor. Neutron absorption, "
            "reaction-chain length and swelling are not in the property table."
        ),
        "note": (
            "Subtask 1.1 fixes B = Hf and takes every combination of five A-site "
            "trivalent cations that have a CN=8 radius. Lu and Tm are included. "
            "Defect fluorite and pyrochlore are both kept. Ta, V, Ti, Nd and Eu "
            "are named in the proposal and are not in element_properties.json."
        ),
    }
    (out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    stale = ROOT / "outputs" / "a2b2o7_fluorite"
    if stale.is_dir():
        for name in (
            "all_a2b2o7.csv",
            "ranked_heo.csv",
            "ranked_fluorite.csv",
            "ranked_fluorite_high_entropy.csv",
            "summary.json",
        ):
            path = stale / name
            if path.is_file():
                path.unlink()
    print(
        f"A={list(pool)}  B={B_ION}  formulas {len(df)}  "
        f"defect fluorite {summary['n_defect_fluorite']}  "
        f"pyrochlore {summary['n_pyrochlore']}",
        flush=True,
    )
    print(f"Wrote {table}", flush=True)


if __name__ == "__main__":
    main()
