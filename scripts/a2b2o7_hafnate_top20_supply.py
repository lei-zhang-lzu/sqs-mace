"""Supply PDF/TXT for the Fan + RE-gate + Gamma_M top-20 light MACE screen.

Reads outputs already written by a2b2o7_hafnate_top20_gamma_mace.py.
Does not recompute energies and does not write energies.json.

    python scripts/a2b2o7_hafnate_top20_supply.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace"
OUT = DATA / "supply"
FIG = OUT / "figures"
PHONON = DATA / "disorder_scatter"
FONT = r"C:\Windows\Fonts\simhei.ttf"
ZH = Path(__file__).with_name("_top20_supply_zh.json")
SAMPLE = "LaSmGdYLu"


def load_tables() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    short = pd.read_csv(DATA / "shortlist_top20.csv")
    dual = pd.read_csv(DATA / "ranked_dual_phase.csv")
    parent = pd.read_csv(DATA / "ranked_parent_F_vs_P.csv")
    summary = json.loads((DATA / "summary.json").read_text(encoding="utf-8"))
    return short, dual, parent, summary


def best_rows(dual: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, g in dual.groupby("parent", sort=False):
        r23 = g[g["split"] == "2+3"].iloc[0]
        r32 = g[g["split"] == "3+2"].iloc[0]
        if float(r32["dE_mix_minus_parentP_meV"]) <= float(r23["dE_mix_minus_parentP_meV"]):
            best = r32
            win = "3+2"
        else:
            best = r23
            win = "2+3"
        rows.append(
            {
                "rank_gamma_M": int(best["rank_gamma_M"]),
                "parent": name,
                "gamma_M": float(best["gamma_M"]),
                "best_split": win,
                "d23": float(r23["dE_mix_minus_parentP_meV"]),
                "d32": float(r32["dE_mix_minus_parentP_meV"]),
                "best_mixP": float(best["dE_mix_minus_parentP_meV"]),
                "dE_PF_best": float(best["dE_PF_meV"]),
            }
        )
    return pd.DataFrame(rows).sort_values("rank_gamma_M")


def style() -> None:
    import matplotlib.pyplot as plt

    plt.rcParams["font.family"] = "DejaVu Sans"
    plt.rcParams["axes.unicode_minus"] = False


def figure_t1(kappa: pd.DataFrame, path: Path) -> None:
    """Low-kappa figure: Abeles/Wan halves Gamma on the existing shortlist."""
    import matplotlib.pyplot as plt

    style()
    df = kappa.sort_values("rank_kappa_proxy_halves")
    x = np.arange(1, len(df) + 1)
    colors = ["#F58518" if n == SAMPLE else "#4C78A8" for n in df["parent"]]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.bar(x, df["halves_Gamma_Abeles"], color=colors, width=0.8)
    ax.set_xticks(x, df["parent"], rotation=55, ha="right", fontsize=8)
    ax.set_ylabel(r"weighted-half $\Gamma_{\mathrm{Abeles}}$")
    ax.set_xlabel(r"rank by Abeles/Wan low-$\kappa$ proxy (same Fan+RE shortlist)")
    ax.set_title(r"Figure T1. Shortlist ranked by Abeles/Wan $\Gamma$ (best-split halves)")
    sample_g = float(df.loc[df["parent"] == SAMPLE, "halves_Gamma_Abeles"].iloc[0])
    ax.axhline(sample_g, color="#F58518", ls="--", lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_t2(parent: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    style()
    df = parent.sort_values("rank_gamma_M")
    colors = ["#F58518" if n == SAMPLE else "#54A24B" for n in df["name"]]
    fig, ax = plt.subplots(figsize=(10.5, 4.6))
    ax.bar(df["rank_gamma_M"], df["dE_F_minus_P_meV"], color=colors, width=0.8)
    ax.set_xticks(df["rank_gamma_M"], df["name"], rotation=55, ha="right", fontsize=8)
    ax.set_ylabel(r"$E_F - E_P$ (meV/cation)")
    ax.set_title("Figure T2. Parent fluorite minus parent pyrochlore")
    ax.axhline(0.0, color="#333333", lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_t3(dual: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    style()
    names = (
        dual.drop_duplicates("parent")
        .sort_values("rank_gamma_M")["parent"]
        .tolist()
    )
    x = np.arange(len(names))
    d23 = [
        float(dual[(dual.parent == n) & (dual.split == "2+3")]["dE_mix_minus_parentP_meV"].iloc[0])
        for n in names
    ]
    d32 = [
        float(dual[(dual.parent == n) & (dual.split == "3+2")]["dE_mix_minus_parentP_meV"].iloc[0])
        for n in names
    ]
    fig, ax = plt.subplots(figsize=(11.0, 4.8))
    ax.bar(x - 0.2, d23, width=0.4, color="#4C78A8", label="2+3")
    ax.bar(x + 0.2, d32, width=0.4, color="#F58518", label="3+2")
    ax.set_xticks(x, names, rotation=55, ha="right", fontsize=8)
    ax.set_ylabel(r"mix $- E_P$ (meV/cation)")
    ax.set_title("Figure T3. Split enthalpy relative to parent pyrochlore")
    ax.axhline(0.0, color="#333333", lw=0.8)
    ax.legend(frameon=False)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_t4(best: pd.DataFrame, path: Path) -> None:
    import matplotlib.pyplot as plt

    style()
    df = best.sort_values("best_mixP")
    colors = []
    for _, r in df.iterrows():
        if r["parent"] == SAMPLE:
            colors.append("#E45756")
        elif r["best_split"] == "3+2":
            colors.append("#F58518")
        else:
            colors.append("#4C78A8")
    fig, ax = plt.subplots(figsize=(10.5, 5.0))
    y = np.arange(len(df))
    ax.barh(y, df["best_mixP"], color=colors)
    labels = [f"{r.parent}  {r.best_split}" for r in df.itertuples()]
    ax.set_yticks(y, labels, fontsize=8)
    ax.invert_yaxis()
    ax.set_xlabel(r"best-split mix $- E_P$ (meV/cation)")
    ax.set_title("Figure T4. Least-unfavorable split per composition")
    ax.axvline(0.0, color="#333333", lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def figure_t5(best: pd.DataFrame, kappa: pd.DataFrame, path: Path) -> None:
    """Two gates: Abeles low-kappa proxy vs split enthalpy penalty."""
    import matplotlib.pyplot as plt

    style()
    k = kappa.rename(columns={"parent": "parent"})[
        ["parent", "halves_Gamma_Abeles", "best_split", "mixP_meV"]
    ].copy()
    # prefer MACE best-split labels/energies from best table when available
    merged = best.merge(k[["parent", "halves_Gamma_Abeles"]], on="parent", how="left")
    fig, ax = plt.subplots(figsize=(7.2, 5.2))
    for split, color in (("3+2", "#F58518"), ("2+3", "#4C78A8")):
        sub = merged[merged["best_split"] == split]
        ax.scatter(
            sub["halves_Gamma_Abeles"],
            sub["best_mixP"],
            s=48,
            color=color,
            label=f"best={split}",
        )
    sample = merged[merged["parent"] == SAMPLE].iloc[0]
    ax.scatter(
        [sample["halves_Gamma_Abeles"]],
        [sample["best_mixP"]],
        s=110,
        facecolors="none",
        edgecolors="#E45756",
        linewidths=2.0,
        label=SAMPLE,
    )
    ax.set_xlabel(r"weighted-half $\Gamma_{\mathrm{Abeles}}$ (higher $\Rightarrow$ lower $\kappa$ proxy)")
    ax.set_ylabel(r"best-split mix $- E_P$ (meV/cation)")
    ax.set_title(r"Figure T5. Abeles/Wan low-$\kappa$ proxy vs split penalty")
    ax.axhline(0.0, color="#333333", lw=0.8)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def write_supply() -> None:
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.backends.backend_pdf import PdfPages

    OUT.mkdir(parents=True, exist_ok=True)
    FIG.mkdir(parents=True, exist_ok=True)
    short, dual, parent, meta = load_tables()
    best = best_rows(dual)
    best.to_csv(OUT / "best_split_per_parent.csv", index=False)

    kappa_csv = PHONON / "top20_kappa_proxy_rank_Abeles.csv"
    if not kappa_csv.exists():
        raise FileNotFoundError(f"missing {kappa_csv}; run a2b2o7_hafnate_top20_kappa_rank.py first")
    kappa = pd.read_csv(kappa_csv)

    # Low-kappa figures use Abeles/Wan; T2-T4 remain enthalpy.
    figure_t1(kappa, FIG / "figure_t1.png")
    figure_t2(parent, FIG / "figure_t2.png")
    figure_t3(dual, FIG / "figure_t3.png")
    figure_t4(best, FIG / "figure_t4.png")
    figure_t5(best, kappa, FIG / "figure_t5.png")

    # phonon / Abeles pages (copy from disorder_scatter)
    import shutil

    for src_name, dst_name in (
        ("figure_k1_klemens_full.png", "figure_k1.png"),
        ("figure_k2_top20_kappa_proxy.png", "figure_k2.png"),
    ):
        src = PHONON / src_name
        if not src.exists():
            raise FileNotFoundError(f"missing phonon figure {src}; run klemens/kappa_rank first")
        shutil.copy2(src, FIG / dst_name)

    zh = json.loads(ZH.read_text(encoding="ascii"))
    prop = font_manager.FontProperties(fname=FONT)

    def text_page(pdf, paragraphs):
        fig = plt.figure(figsize=(11.69, 8.27))
        fig.patch.set_facecolor("white")
        fig.text(
            0.06, 0.94, "\n".join(paragraphs),
            va="top", ha="left", fontsize=11, fontproperties=prop, linespacing=1.4,
        )
        pdf.savefig(fig)
        plt.close(fig)

    def image_page(pdf, image_path: Path, caption: str):
        image = plt.imread(image_path)
        height_px, width_px = image.shape[:2]
        page_w, page_h = 11.69, 8.27
        caption_lines = caption.count("\n") + 1
        caption_in = min(3.4, 0.18 + 0.20 * caption_lines)
        avail_w = page_w - 0.8
        avail_h = page_h - caption_in - 0.24
        draw_w = avail_w
        draw_h = draw_w * height_px / width_px
        if draw_h > avail_h:
            draw_h = avail_h
            draw_w = draw_h * width_px / height_px
        fig = plt.figure(figsize=(page_w, page_h))
        fig.patch.set_facecolor("white")
        left = (page_w - draw_w) / 2 / page_w
        bottom = (caption_in + 0.05) / page_h
        ax = fig.add_axes((left, bottom, draw_w / page_w, draw_h / page_h))
        ax.imshow(image)
        ax.axis("off")
        fig.text(
            0.05, (caption_in - 0.05) / page_h, caption,
            va="top", ha="left", fontsize=9.5, fontproperties=prop, linespacing=1.28,
        )
        pdf.savefig(fig)
        plt.close(fig)

    # numeric appendix lines for the summary page
    top3 = best.sort_values("best_mixP").head(3)
    sample = best[best["parent"] == SAMPLE].iloc[0]
    appendix = [
        "",
        "\u8868\u5934\u6570\u5b57\uff08meV/cation\uff09\uff1a",
        *(
            f"  #{int(r.rank_gamma_M)} {r.parent}  best={r.best_split}  "
            f"mix-P={r.best_mixP:+.1f}  2+3={r.d23:+.1f}  3+2={r.d32:+.1f}"
            for r in top3.itertuples()
        ),
        (
            f"  \u6837\u4f8b {SAMPLE}: best={sample.best_split}  mix-P={sample.best_mixP:+.1f}  "
            f"2+3={sample.d23:+.1f}  3+2={sample.d32:+.1f}"
        ),
        (
            f"  \u72ec\u7279\u80de\u6570 {meta.get('n_unique_cells')}\uff1b"
            f"\u5b8c\u6210\u62c6\u5206\u8bb0\u5f55 {meta.get('n_done_splits')}\u3002"
        ),
    ]
    if kappa is not None and len(kappa):
        topk = kappa.nsmallest(3, "rank_kappa_proxy_halves")
        sample_k = kappa[kappa["parent"] == SAMPLE].iloc[0]
        appendix.extend(
            [
                "",
                "\u58f0\u5b50\u6563\u5c04\u4ee3\u7406\uff08Abeles/Wan\uff0chalves_Gamma\uff0c\u8d8a\u5927\u8d8a\u504f\u4f4e kappa\uff09\uff1a",
                *(
                    f"  kappa\u4ee3\u7406#{int(r.rank_kappa_proxy_halves)} {r.parent} "
                    f"{r.best_split}  Gamma_halves={float(r.halves_Gamma_Abeles):.4f}"
                    for r in topk.itertuples()
                ),
                (
                    f"  \u6837\u4f8b {SAMPLE}: kappa\u4ee3\u7406#"
                    f"{int(sample_k.rank_kappa_proxy_halves)}/20  "
                    f"Gamma_halves={float(sample_k.halves_Gamma_Abeles):.4f}  "
                    f"Gamma_parent={float(sample_k.parent_Gamma_Abeles):.4f}"
                ),
            ]
        )

    pdf_path = OUT / "top20_gamma_mace_supply.pdf"
    txt_path = OUT / "top20_gamma_mace_supply.txt"
    try:
        pdf_path.open("ab").close()
    except OSError:
        pdf_path = OUT / "top20_gamma_mace_supply_v2.pdf"
        txt_path = OUT / "top20_gamma_mace_supply_v2.txt"

    pages = [
        "figure_t1.png",
        "figure_t2.png",
        "figure_t3.png",
        "figure_t4.png",
        "figure_t5.png",
        "figure_k1.png",
        "figure_k2.png",
    ]
    with PdfPages(pdf_path) as pdf:
        text_page(pdf, zh["method"])
        for name in pages:
            image_page(pdf, FIG / name, zh["captions"][name])
        text_page(pdf, list(zh["summary"]) + appendix)

    text = ["\n".join(zh["method"]), ""]
    for name in pages:
        text.append(zh["captions"][name].replace("\n", " "))
        text.append("")
    text.append("\n".join(list(zh["summary"]) + appendix))
    txt_path.write_text("\n".join(text) + "\n", encoding="utf-8")

    index = {
        "pdf": str(pdf_path.relative_to(ROOT)).replace("\\", "/"),
        "txt": str(txt_path.relative_to(ROOT)).replace("\\", "/"),
        "figures": [f"figures/{n}" for n in pages],
        "best_split_csv": "best_split_per_parent.csv",
        "phonon_rank_csv": "../disorder_scatter/top20_kappa_proxy_rank_Abeles.csv",
        "n_3p2_better": int((best["best_split"] == "3+2").sum()),
        "n_2p3_better": int((best["best_split"] == "2+3").sum()),
        "closest": best.sort_values("best_mixP").head(3)[
            ["rank_gamma_M", "parent", "best_split", "best_mixP"]
        ].to_dict(orient="records"),
        "sample": {
            "parent": SAMPLE,
            "best_split": sample["best_split"],
            "mixP": float(sample["best_mixP"]),
            "d23": float(sample["d23"]),
            "d32": float(sample["d32"]),
        },
        "phonon": None
        if kappa is None or not len(kappa)
        else {
            "model": "Abeles/Wan",
            "rank_metric": "halves_Gamma_Abeles",
            "sample_rank": int(kappa.loc[kappa["parent"] == SAMPLE, "rank_kappa_proxy_halves"].iloc[0]),
            "top3": kappa.nsmallest(3, "rank_kappa_proxy_halves")[
                ["rank_kappa_proxy_halves", "parent", "best_split", "halves_Gamma_Abeles"]
            ].to_dict(orient="records"),
        },
    }
    (OUT / "supply_index.json").write_text(json.dumps(index, indent=2), encoding="utf-8")
    print(f"wrote {pdf_path}", flush=True)
    print(f"wrote {txt_path}", flush=True)


def main() -> None:
    if not (DATA / "ranked_dual_phase.csv").exists():
        raise SystemExit(f"missing MACE results under {DATA}")
    write_supply()


if __name__ == "__main__":
    main()
