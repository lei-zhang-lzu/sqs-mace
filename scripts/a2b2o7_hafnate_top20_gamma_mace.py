"""Fan-box light MACE screen: RE gate + Gamma_M top 20.

Hard gate (Fan only):
  >=2 large RE from {La, Sm, Gd}
  >=1 small RE from {Y, Yb, Lu}
Then rank by A-site mass disorder Gamma_M and take top 20.

Per composition (light dual cells, ~110-atom parents):
  parent fluorite + parent pyrochlore
  2+3 and 3+2 fragments (large=P, small=F)
  DeltaE_PF = min(E_F, E_P) - [x E_P(large) + (1-x) E_F(small)]

Does NOT write outputs/a2b2o7_hafnate/energies.json.
Does NOT stop ComfyUI. Uses own cache under OUT.

    conda run -n matterchat_5080 python scripts/a2b2o7_hafnate_top20_gamma_mace.py
    conda run -n matterchat_5080 python scripts/a2b2o7_hafnate_top20_gamma_mace.py --cifs-only
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pymatgen.io.cif import CifWriter

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from a2b2o7_hafnate import DEFAULT_DATA, load_element_props  # noqa: E402
from a2b2o7_hafnate_dual import decorate_one, frag_name, parent_splits  # noqa: E402
from a2b2o7_hafnate_screen import B_ION, combo_name, describe  # noqa: E402
from he_ceramic_fluorite_sqs import get_mace, resolve_device, structure_energy  # noqa: E402

LARGE = {"La", "Sm", "Gd"}
SMALL = {"Y", "Yb", "Lu"}
DESC_CSV = ROOT / "outputs" / "a2b2o7_hafnate" / "ranked_descriptors.csv"
OUT = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace"
TOP_N = 20


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--data", type=Path, default=DEFAULT_DATA)
    p.add_argument("--out", type=Path, default=OUT)
    p.add_argument("--descriptors", type=Path, default=DESC_CSV)
    p.add_argument("--top-n", type=int, default=TOP_N)
    p.add_argument("--sqs-trials", type=int, default=400)
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--cifs-only", action="store_true")
    p.add_argument("--fmax", type=float, default=0.05)
    p.add_argument("--max-steps", type=int, default=120)
    p.add_argument("--device", type=str, default="cuda", choices=("auto", "cuda", "cpu"))
    p.add_argument("--model-path", type=Path, default=None)
    return p.parse_args()


def shortlist(desc_path: Path, top_n: int) -> pd.DataFrame:
    df = pd.read_csv(desc_path)
    fan = df[df["in_fan_box"].astype(int) == 1].copy()

    def ok(a: str) -> bool:
        s = set(str(a).replace("-", " ").split())
        return len(s & LARGE) >= 2 and len(s & SMALL) >= 1

    hit = fan[fan["A"].map(ok)].sort_values("gamma_M", ascending=False).head(top_n).copy()
    hit.insert(0, "rank_gamma_M", np.arange(1, len(hit) + 1))
    return hit


def parents_from_shortlist(hit: pd.DataFrame, props: dict) -> list[dict]:
    parents = []
    for _, row in hit.iterrows():
        metals = tuple(str(row["A"]).split("-"))
        meta = combo_name(metals)
        desc = describe(meta["A"], props)
        parents.append(
            {
                **meta,
                **desc,
                "A": tuple(meta["A"]),
                "rank_gamma_M": int(row["rank_gamma_M"]),
                "gamma_M_screen": float(row["gamma_M"]),
            }
        )
    return parents


def needed_cells(parents: list[dict], props: dict):
    splits = []
    frags: dict[tuple[str, str], dict] = {}
    for p in parents:
        for sp in parent_splits(tuple(p["A"]), props):
            large, small = sp["large"], sp["small"]
            splits.append(
                {
                    "parent": p["name"],
                    "formula": p["formula"],
                    "split": sp["split"],
                    "large": large,
                    "small": small,
                    "x_large": sp["x_large"],
                    "large_name": frag_name(large),
                    "small_name": frag_name(small),
                    "rank_gamma_M": p["rank_gamma_M"],
                    "gamma_M": p["gamma_M_screen"],
                }
            )
            frags[(frag_name(large), "pyrochlore")] = {
                "name": frag_name(large),
                "formula": f"({''.join(large)})2Hf2O7",
                "A": large,
                "B": B_ION,
                "kind": "pyrochlore",
                "role": "large_P",
            }
            frags[(frag_name(small), "fluorite")] = {
                "name": frag_name(small),
                "formula": f"({''.join(small)})2Hf2O7",
                "A": small,
                "B": B_ION,
                "kind": "fluorite",
                "role": "small_F",
            }
    return splits, list(frags.values())


def main() -> None:
    try:
        sys.stdout.reconfigure(line_buffering=True)
        sys.stderr.reconfigure(line_buffering=True)
    except Exception:  # noqa: BLE001
        pass

    args = parse_args()
    os.environ.setdefault("KMP_DUPLICATE_LIB_OK", "TRUE")
    props = load_element_props(args.data)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    cif_root = out / "cifs"
    cif_root.mkdir(exist_ok=True)
    cache_path = out / "mace_cache.json"
    cache = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.is_file() else {}

    hit = shortlist(args.descriptors, args.top_n)
    hit.to_csv(out / "shortlist_top20.csv", index=False)
    (out / "shortlist_top20.json").write_text(
        json.dumps(
            {
                "gate": "Fan & >=2 of {La,Sm,Gd} & >=1 of {Y,Yb,Lu}",
                "rank_by": "gamma_M descending",
                "top_n": int(args.top_n),
                "names": hit["name"].tolist(),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"shortlist {len(hit)} -> {out / 'shortlist_top20.csv'}", flush=True)
    for _, r in hit.iterrows():
        print(
            f"  #{int(r.rank_gamma_M):2d}  {r['name']:12s}  "
            f"gamma_M={float(r.gamma_M):.5f}  delta_r={float(r.delta_r_pct):.2f}%",
            flush=True,
        )

    parents = parents_from_shortlist(hit, props)
    splits, frags = needed_cells(parents, props)

    jobs: list[dict] = []
    for p in parents:
        for kind in ("fluorite", "pyrochlore"):
            jobs.append(
                {
                    "name": p["name"],
                    "formula": p["formula"],
                    "A": p["A"],
                    "B": B_ION,
                    "kind": kind,
                    "role": "parent",
                }
            )
    jobs.extend(frags)
    seen: set[tuple[str, str]] = set()
    uniq = []
    for j in jobs:
        key = (j["name"], j["kind"])
        if key in seen:
            continue
        seen.add(key)
        uniq.append(j)
    jobs = uniq
    print(f"unique cells to score: {len(jobs)}  (parents {2*len(parents)}, frags after dedupe in total)", flush=True)

    built = []
    for job in jobs:
        st, inf = decorate_one(job, props, args.seed, args.sqs_trials)
        cell = f"{job['name']}_{job['kind']}"
        cif_path = cif_root / f"{cell}_init.cif"
        if not cif_path.exists():
            CifWriter(st).write_file(str(cif_path))
        else:
            from pymatgen.core import Structure

            st = Structure.from_file(cif_path)
        row = {
            **job,
            "A_join": "-".join(job["A"]),
            "cell_name": cell,
            "cif_init": str(cif_path.relative_to(ROOT)).replace("\\", "/"),
            **{k: v for k, v in inf.items() if k != "cation_counts"},
            "cation_counts": json.dumps(inf["cation_counts"], sort_keys=True),
            "_structure": st,
        }
        built.append(row)
        print(
            f"{cell}: {row['n_cations']} cat + {row['n_oxygen']} O ({row['n_atoms']} atoms)",
            flush=True,
        )

    pd.DataFrame([{k: v for k, v in r.items() if k != "_structure"} for r in built]).to_csv(
        out / "sqs_structures.csv", index=False
    )
    if args.cifs_only:
        print(f"CIF-only done ({len(built)} cells)", flush=True)
        return

    device = resolve_device(args.device)
    print(f"Loading MACE medium-mpa-0 float32 on {device}", flush=True)
    calc = get_mace(device, args.model_path, dtype="float32")

    scored = []
    for i, row in enumerate(built, 1):
        key = f"{row['name']}|{row['kind']}|relax|f32|fmax{args.fmax}"
        hit_c = cache.get(key)
        if hit_c and "e_per_cation_eV" in hit_c:
            row.update(hit_c)
            scored.append(row)
            print(
                f"[{i}/{len(built)}] cache {row['cell_name']}: "
                f"{1000.0 * row['e_per_cation_eV']:.1f} meV/cation",
                flush=True,
            )
            continue
        try:
            e, st_r = structure_energy(row["_structure"], calc, True, args.fmax, args.max_steps)
        except Exception as exc:  # noqa: BLE001
            row["error"] = str(exc)
            scored.append(row)
            print(f"[{i}/{len(built)}] FAILED {row['cell_name']}: {exc}", flush=True)
            continue
        n_cat = int(row["n_cations"])
        cif_r = cif_root / f"{row['cell_name']}_relaxed.cif"
        CifWriter(st_r).write_file(str(cif_r))
        payload = {
            "energy_eV": e,
            "e_per_cation_eV": e / n_cat,
            "relaxed": True,
            "dtype": "float32",
            "fmax": args.fmax,
            "max_steps": args.max_steps,
            "cif_relaxed": str(cif_r.relative_to(ROOT)).replace("\\", "/"),
            "model": "mace-mpa-0-medium",
        }
        cache[key] = payload
        cache_path.write_text(json.dumps(cache, indent=2), encoding="utf-8")
        row.update(payload)
        scored.append(row)
        print(
            f"[{i}/{len(built)}] {row['cell_name']}: {1000.0 * payload['e_per_cation_eV']:.1f} meV/cation",
            flush=True,
        )

    by = {(r["name"], r["kind"]): r for r in scored}

    parent_rows = []
    for p in parents:
        frow = by.get((p["name"], "fluorite"), {})
        prow = by.get((p["name"], "pyrochlore"), {})
        e_f = frow.get("e_per_cation_eV")
        e_p = prow.get("e_per_cation_eV")
        dE = None if e_f is None or e_p is None else 1000.0 * (e_f - e_p)
        parent_rows.append(
            {
                "rank_gamma_M": p["rank_gamma_M"],
                "name": p["name"],
                "formula": p["formula"],
                "gamma_M": p["gamma_M_screen"],
                "delta_r_pct": p.get("delta_r_pct"),
                "r_A_over_r_Hf": p.get("r_A_over_r_Hf"),
                "e_fluorite_eV_per_cation": e_f,
                "e_pyrochlore_eV_per_cation": e_p,
                "dE_F_minus_P_meV": dE,
                "lower_phase": None
                if dE is None
                else ("fluorite" if dE < 0 else "pyrochlore"),
                "error_fluorite": frow.get("error"),
                "error_pyrochlore": prow.get("error"),
            }
        )
    pd.DataFrame(parent_rows).to_csv(out / "ranked_parent_F_vs_P.csv", index=False)

    rows_out = []
    for s in splits:
        parent = s["parent"]
        frow = by.get((parent, "fluorite"), {})
        prow = by.get((parent, "pyrochlore"), {})
        grow = by.get((s["large_name"], "pyrochlore"), {})
        srow = by.get((s["small_name"], "fluorite"), {})
        e_f = frow.get("e_per_cation_eV")
        e_p = prow.get("e_per_cation_eV")
        e_lp = grow.get("e_per_cation_eV")
        e_sf = srow.get("e_per_cation_eV")
        x = float(s["x_large"])
        e_mix = None if e_lp is None or e_sf is None else x * e_lp + (1.0 - x) * e_sf
        e_single = None if e_f is None or e_p is None else min(e_f, e_p)
        dE_pf = None if e_single is None or e_mix is None else 1000.0 * (e_single - e_mix)
        # supply-style: mix - parent pyro (positive = split above pyro)
        dE_vs_pyro = None if e_p is None or e_mix is None else 1000.0 * (e_mix - e_p)
        rows_out.append(
            {
                "rank_gamma_M": s["rank_gamma_M"],
                "parent": parent,
                "formula": s["formula"],
                "gamma_M": s["gamma_M"],
                "split": s["split"],
                "large": "-".join(s["large"]),
                "small": "-".join(s["small"]),
                "x_large": x,
                "e_parent_F_eV": e_f,
                "e_parent_P_eV": e_p,
                "e_large_P_eV": e_lp,
                "e_small_F_eV": e_sf,
                "e_mix_PF_eV": e_mix,
                "e_single_min_eV": e_single,
                "dE_PF_meV": dE_pf,
                "dE_mix_minus_parentP_meV": dE_vs_pyro,
                "split_favored_vs_single": None if dE_pf is None else bool(dE_pf > 0),
                "error": grow.get("error") or srow.get("error") or frow.get("error") or prow.get("error"),
            }
        )
        if dE_pf is not None:
            print(
                f"{parent} {s['split']}: dE_PF={dE_pf:+.1f}  "
                f"mix-P={dE_vs_pyro:+.1f} meV/cation",
                flush=True,
            )

    out_df = pd.DataFrame(rows_out)
    out_df.to_csv(out / "ranked_dual_phase.csv", index=False)
    best = (
        out_df.dropna(subset=["dE_PF_meV"])
        .sort_values("dE_PF_meV", ascending=False)
        .drop_duplicates("parent")
    )
    summary = {
        "pipeline": "a2b2o7_hafnate_top20_gamma_mace",
        "gate": "Fan & >=2 {La,Sm,Gd} & >=1 {Y,Yb,Lu}; top N by gamma_M",
        "top_n": int(args.top_n),
        "names": hit["name"].tolist(),
        "n_unique_cells": len(jobs),
        "n_done_splits": int(out_df["dE_PF_meV"].notna().sum()),
        "model": "mace-mpa-0-medium",
        "dtype": "float32",
        "fmax": args.fmax,
        "cache": str(cache_path.relative_to(ROOT)).replace("\\", "/"),
        "note": "Does not write a2b2o7_hafnate/energies.json. "
        "dE_PF = min(EF,EP) - mix; positive favors P+F vs best single phase. "
        "dE_mix_minus_parentP matches supply-style split vs pyro parent.",
        "best_per_parent": best[
            ["rank_gamma_M", "parent", "split", "dE_PF_meV", "dE_mix_minus_parentP_meV"]
        ].to_dict(orient="records"),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Wrote {out / 'ranked_dual_phase.csv'}", flush=True)
    print(f"Wrote {out / 'summary.json'}", flush=True)


if __name__ == "__main__":
    main()
