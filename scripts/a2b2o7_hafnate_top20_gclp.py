"""Local GCLP for Fan+RE-gate+Gamma_M top-20, using each composition's
least-unfavorable split (min mix-P).

Hull entries per composition (light MACE cells only):
  parent fluorite, parent pyrochlore,
  best-split large pyrochlore fragment, best-split small fluorite fragment,
  zero-energy elemental terminals.

At the target composition compare:
  parent pyro, parent fluorite, and a virtual best-split mixture entry.

Does not write energies.json. Does not stop ComfyUI.

    python scripts/a2b2o7_hafnate_top20_gclp.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pymatgen.analysis.phase_diagram import PDEntry, PhaseDiagram
from pymatgen.core import Composition, Structure

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from a2b2o7_hafnate_dual import frag_name  # noqa: E402

DATA = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace"
OUT = DATA / "gclp"
CIF = DATA / "cifs"
CACHE = DATA / "mace_cache.json"
PASS_MEV = 25.0  # soft gate: best-split ehull vs local hull, meV/cation


def cache_key(name: str, kind: str) -> str:
    return f"{name}|{kind}|relax|f32|fmax0.05"


def load_cache() -> dict:
    return json.loads(CACHE.read_text(encoding="utf-8"))


def cell_entry(cache: dict, name: str, kind: str) -> PDEntry:
    key = cache_key(name, kind)
    hit = cache[key]
    cif = CIF / f"{name}_{kind}_relaxed.cif"
    if not cif.exists():
        cif = ROOT / hit["cif_relaxed"]
    st = Structure.from_file(cif)
    return PDEntry(st.composition, float(hit["energy_eV"]), name=f"{name}_{kind}")


def per_cation(entry: PDEntry) -> float:
    n_cat = sum(v for el, v in entry.composition.items() if el.symbol != "O")
    return entry.energy / n_cat


def target_from_metals(metals: list[str]) -> Composition:
    # (RE1..RE5)2 Hf2 O7 * 5 -> each RE:2, Hf:10, O:35
    counts = {m: 2 for m in metals}
    counts["Hf"] = 10
    counts["O"] = 35
    return Composition(counts)


def elemental_refs(symbols: list[str]) -> list[PDEntry]:
    return [PDEntry(Composition(s), 0.0, name=f"ref_{s}") for s in symbols]


def hull_report(diagram: PhaseDiagram, composition: Composition, energy: float, label: str) -> dict:
    entry = PDEntry(composition, energy, name=label)
    decomp = diagram.get_decomposition(composition)
    ehull = float(diagram.get_e_above_hull(entry))
    n_cat = sum(v for el, v in composition.items() if el.symbol != "O")
    n_atom = float(composition.num_atoms)
    parts = []
    for de, amount in decomp.items():
        if str(de.name).startswith("ref_"):
            continue
        parts.append(
            {
                "name": de.name,
                "formula": str(de.composition.reduced_formula),
                "amount": float(amount),
                "eV_per_cation": per_cation(de),
            }
        )
    return {
        "label": label,
        "eV_per_cation": energy / n_cat,
        "e_above_hull_meV_per_atom": ehull * 1000.0,
        "e_above_hull_meV_per_cation": ehull * 1000.0 * n_atom / n_cat,
        "decomposition": parts,
    }


def main() -> None:
    cache = load_cache()
    dual = pd.read_csv(DATA / "ranked_dual_phase.csv")
    best = pd.read_csv(DATA / "supply" / "best_split_per_parent.csv")
    OUT.mkdir(parents=True, exist_ok=True)

    rows = []
    details = {}
    for _, b in best.iterrows():
        parent = str(b["parent"])
        split = str(b["best_split"])
        g = dual[(dual["parent"] == parent) & (dual["split"] == split)].iloc[0]
        metals = str(g["formula"]).split(")2Hf2O7")[0].lstrip("(")
        # formula like (YLaGdYbLu)2Hf2O7 -> parse from shortlist A via parent name order in dual
        # recover A from ranked shortlist
        large = tuple(str(g["large"]).split("-"))
        small = tuple(str(g["small"]).split("-"))
        # parent A = large+small unique preserving appearance in formula string
        a_join = None
        short = pd.read_csv(DATA / "shortlist_top20.csv")
        a_join = str(short.loc[short["name"] == parent, "A"].iloc[0])
        metals_list = a_join.split("-")

        large_name = frag_name(large)
        small_name = frag_name(small)

        entries = [
            cell_entry(cache, parent, "fluorite"),
            cell_entry(cache, parent, "pyrochlore"),
            cell_entry(cache, large_name, "pyrochlore"),
            cell_entry(cache, small_name, "fluorite"),
        ]
        symbols = sorted({el.symbol for e in entries for el in e.composition.elements})
        entries = elemental_refs(symbols) + entries
        diagram = PhaseDiagram(entries)

        target = target_from_metals(metals_list)
        n_cat = sum(v for el, v in target.items() if el.symbol != "O")

        e_p = float(g["e_parent_P_eV"])
        e_f = float(g["e_parent_F_eV"])
        e_mix = float(g["e_mix_PF_eV"])

        rep_p = hull_report(diagram, target, e_p * n_cat, "parent_pyrochlore")
        rep_f = hull_report(diagram, target, e_f * n_cat, "parent_fluorite")
        rep_s = hull_report(diagram, target, e_mix * n_cat, f"best_split_{split}")

        stable = [
            {"name": e.name, "formula": str(e.composition.reduced_formula)}
            for e in diagram.stable_entries
            if not e.name.startswith("ref_")
        ]

        # Stability screen for DUAL PHASE: best-split ehull soft gate
        split_ehull = float(rep_s["e_above_hull_meV_per_cation"])
        pyro_ehull = float(rep_p["e_above_hull_meV_per_cation"])
        dual_pass = split_ehull <= PASS_MEV and split_ehull <= pyro_ehull + 1e-6
        # Single-phase pyro stable on this local hull
        pyro_stable = pyro_ehull <= 1e-6

        decomp_names = [d["name"] for d in rep_p["decomposition"]]
        decomp_is_parent = any(parent in n and "pyrochlore" in n for n in decomp_names)

        row = {
            "rank_gamma_M": int(b["rank_gamma_M"]),
            "parent": parent,
            "best_split": split,
            "large": "-".join(large),
            "small": "-".join(small),
            "mixP_meV": float(b["best_mixP"]),
            "pyro_ehull_meV_cation": pyro_ehull,
            "fluor_ehull_meV_cation": float(rep_f["e_above_hull_meV_per_cation"]),
            "best_split_ehull_meV_cation": split_ehull,
            "pyro_on_local_hull": bool(pyro_stable),
            "decomp_is_parent_pyro": bool(decomp_is_parent),
            "dual_phase_pass_soft25": bool(dual_pass),
            "stable_entries": ";".join(e["name"] for e in stable),
        }
        rows.append(row)
        details[parent] = {
            "best_split": split,
            "entries": [e.name for e in entries if not e.name.startswith("ref_")],
            "stable_entries": stable,
            "at_target": {
                "parent_pyrochlore": rep_p,
                "parent_fluorite": rep_f,
                "best_split": rep_s,
            },
        }
        print(
            f"{parent:12s} {split}  pyro_ehull={pyro_ehull:.2f}  "
            f"split_ehull={split_ehull:.2f}  dual_pass25={dual_pass}  "
            f"pyro_stable={pyro_stable}",
            flush=True,
        )

    df = pd.DataFrame(rows).sort_values("rank_gamma_M")
    df.to_csv(OUT / "gclp_best_split_screen.csv", index=False)
    payload = {
        "method": "pymatgen PhaseDiagram local GCLP per composition",
        "entries_per_composition": (
            "parent F, parent P, best-split large-P frag, best-split small-F frag, "
            "zero-energy elemental refs"
        ),
        "pass_rule_dual_phase": (
            f"best_split e_hull <= {PASS_MEV} meV/cation AND "
            "not higher than parent pyro on the same local hull"
        ),
        "note": (
            "No RE2O3/HfO2 end-members in this light screen; hull is relative among "
            "the four MACE cells of that composition. Absolute formation energies vs "
            "elements are not physical. Dual-phase 'pass' would require the split "
            "mixture to sit on/near the hull; parent pyro on hull means single-phase wins."
        ),
        "n": len(df),
        "n_pyro_on_hull": int(df["pyro_on_local_hull"].sum()),
        "n_dual_pass_soft25": int(df["dual_phase_pass_soft25"].sum()),
        "n_split_ehull_lt_5": int((df["best_split_ehull_meV_cation"] < 5).sum()),
        "n_split_ehull_lt_25": int((df["best_split_ehull_meV_cation"] < 25).sum()),
        "closest_dual": df.nsmallest(5, "best_split_ehull_meV_cation")[
            ["rank_gamma_M", "parent", "best_split", "best_split_ehull_meV_cation", "mixP_meV"]
        ].to_dict(orient="records"),
        "rows": rows,
        "details": details,
    }
    (OUT / "gclp_best_split_summary.json").write_text(
        json.dumps(payload, indent=2), encoding="utf-8"
    )
    print(f"wrote {OUT / 'gclp_best_split_screen.csv'}", flush=True)
    print(
        f"pyro on local hull: {payload['n_pyro_on_hull']}/20; "
        f"dual soft25 pass: {payload['n_dual_pass_soft25']}/20; "
        f"split ehull<5: {payload['n_split_ehull_lt_5']}/20",
        flush=True,
    )


if __name__ == "__main__":
    main()
