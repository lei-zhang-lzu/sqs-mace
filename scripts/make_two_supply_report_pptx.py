# -*- coding: utf-8 -*-
"""PPT from the two current hafnate supplies (MACE sample + top20 screen).

Detailed per-figure slides: how made / axes / principle / conclusion.

    python scripts/make_two_supply_report_pptx.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from make_he_ceramic_pptx import (  # noqa: E402
    CARD,
    INK,
    NAVY,
    PALE,
    TEAL,
    WHITE,
    add_para,
    add_text,
    card,
    title_box,
)

OUT = ROOT / "docs" / "hafnate_two_supply_report.pptx"
OUT_ALT = ROOT / "docs" / "hafnate_two_supply_report_v2.pptx"
FOOT = "two supplies  |  lit figures + MACE/Abeles  |  per-figure detail"
FIGS_A = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply" / "figures"
GCLP_A = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply" / "gclp" / "figures"
SUP_B = ROOT / "outputs" / "a2b2o7_hafnate_top20_gamma_mace" / "supply" / "figures"
LIT = ROOT / "docs" / "paper" / "figures" / "lit_refs"
PAPER = ROOT / "docs" / "paper" / "figures"
ZH = Path(__file__).with_name("_two_supply_pptx_zh.json")
RED = RGBColor(0xA3, 0x3B, 0x3B)


def blank(prs, foot: str = FOOT):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    bg = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = PALE
    bg.line.fill.background()
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.08))
    bar.fill.solid()
    bar.fill.fore_color.rgb = TEAL
    bar.line.fill.background()
    foot_shape = slide.shapes.add_shape(
        MSO_SHAPE.RECTANGLE, 0, prs.slide_height - Inches(0.38), prs.slide_width, Inches(0.38)
    )
    foot_shape.fill.solid()
    foot_shape.fill.fore_color.rgb = NAVY
    foot_shape.line.fill.background()
    tb = slide.shapes.add_textbox(Inches(0.4), prs.slide_height - Inches(0.34), Inches(12.4), Inches(0.28))
    add_text(tb.text_frame, foot, size=11, color=WHITE)
    return slide


def bullets(slide, left, top, width, height, lines, size=13):
    card(slide, left, top, width, height, WHITE)
    tb = slide.shapes.add_textbox(left + Inches(0.14), top + Inches(0.08), width - Inches(0.24), height - Inches(0.14))
    tf = tb.text_frame
    tf.word_wrap = True
    add_text(tf, lines[0], size=size, color=INK, space_after=4)
    for line in lines[1:]:
        add_para(tf, line, size=size, color=INK, space_after=3, bullet=True)


def pic(slide, path: Path, left, top, width, height=None):
    if not path.exists():
        card(slide, left, top, width, height or Inches(3.2), CARD)
        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(1.0), width - Inches(0.4), Inches(0.6))
        add_text(tb.text_frame, f"missing: {path.name}", size=12, color=RED)
        return
    if height is None:
        slide.shapes.add_picture(str(path), left, top, width=width)
    else:
        slide.shapes.add_picture(str(path), left, top, width=width, height=height)


def fig_page(prs, title: str, subtitle: str, image: Path, lines: list[str]):
    """One figure left (~55%), detailed Chinese explanation right."""
    s = blank(prs)
    title_box(s, title, subtitle)
    pic(s, image, Inches(0.3), Inches(1.1), Inches(7.2))
    bullets(s, Inches(7.65), Inches(1.1), Inches(5.3), Inches(5.7), lines, size=12)
    return s


def section(prs, title: str, subtitle: str, lines: list[str]):
    s = blank(prs)
    title_box(s, title, subtitle)
    bullets(s, Inches(0.5), Inches(1.3), Inches(12.2), Inches(5.4), lines, size=16)
    return s


def main() -> None:
    T = json.loads(ZH.read_text(encoding="ascii"))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height)
    acc.fill.solid()
    acc.fill.fore_color.rgb = TEAL
    acc.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.7), Inches(2.0), Inches(12.0), Inches(1.3))
    add_text(tb.text_frame, T["title"], size=28, bold=True, color=WHITE, space_after=10)
    sb = s.shapes.add_textbox(Inches(0.7), Inches(3.4), Inches(12.0), Inches(1.2))
    add_text(sb.text_frame, T["subtitle"], size=15, color=CARD, space_after=0)
    nb = s.shapes.add_textbox(Inches(0.7), Inches(5.7), Inches(12.0), Inches(0.6))
    add_text(
        nb.text_frame,
        "per figure: how made | axes | principle | conclusion",
        size=13,
        color=CARD,
        space_after=0,
    )

    section(prs, "\u5185\u5bb9", "roadmap", T["agenda"])
    section(prs, "\u5171\u540c\u524d\u63d0", "MACE / cells / mix-P / 3+2", T["preamble"])
    section(prs, "\u4e24\u4efd Supply \u5206\u5de5", "what each document covers", T["roles"])

    # ===== Literature figures (priority + useful) =====
    section(
        prs,
        "\u6587\u732e\u56fe\u578b\u5bf9\u7167",
        "most priority + useful related figures",
        T.get(
            "lit_agenda",
            [
                "Fan / Wright / Sci.Rep. / Wang",
                "dual-phase kappa / Frontiers / funnel",
            ],
        ),
    )
    fig_page(
        prs,
        "Lit1  Fan \u76d2\u51c6\u5219",
        "Fan JMST 2022 criterion; local hafnate redraw",
        LIT / "lit_fan_box_local.png",
        T["lit_fan"],
    )
    fig_page(
        prs,
        "Lit2  Wright \u03ba vs \u03b4*",
        "Scripta Mater. 2020 / arXiv:1912.11734 Fig.2",
        LIT / "lit_wright_kappa_vs_delta.jpeg",
        T["lit_wright"],
    )
    fig_page(
        prs,
        "Lit3  Abeles/Wan \u793a\u610f",
        "Sci. Rep. 2024 Fig.2; source of K1 formula",
        LIT / "lit_scirep_abeles_schematic.png",
        T["lit_scirep"],
    )
    fig_page(
        prs,
        "Lit4  Wang HE \u65e0\u5e8f-\u03ba",
        "arXiv:2405.15078; HE-reduced Gamma context",
        LIT / "lit_wang_kappa_vs_disorder.png",
        T["lit_wang"],
    )
    # dual kappa: literature message + local dual energy
    s = blank(prs)
    title_box(s, "Lit5  \u53cc\u76f8 \u03ba \u6587\u732e", "kappa benefit without enthalpy flip")
    pic(s, LIT / "lit_local_dual_best.png", Inches(0.3), Inches(1.1), Inches(7.2))
    bullets(s, Inches(7.65), Inches(1.1), Inches(5.3), Inches(5.7), T["lit_dual_kappa"], size=12)
    fig_page(
        prs,
        "Lit6  Frontiers \u76f8\u57df",
        "hafnate/zirconate pyro vs fluor field",
        LIT / "lit_frontiers_phase_field.jpg",
        T["lit_frontiers"],
    )
    s = blank(prs)
    title_box(s, "Lit7  \u7b5b\u9009\u6d41\u7a0b", "funnel / flow narrative")
    pic(s, LIT / "lit_hafnate_flow.png", Inches(0.35), Inches(1.2), Inches(7.1))
    pic(s, LIT / "lit_screening_funnel.png", Inches(7.6), Inches(1.2), Inches(5.3))
    bullets(s, Inches(0.35), Inches(4.85), Inches(12.6), Inches(2.0), T["lit_funnel"], size=12)
    section(prs, "\u6587\u732e\u5c0f\u7ed3", "how lit maps onto our supplies", T["lit_sum"])

    # ===== Supply A =====
    section(
        prs,
        "Supply A",
        "(LaSmGdYLu)2Hf2O7  MACE structural energy + GCLP",
        [
            "S1-S7: mixing enthalpy, SQS vs random, structure fingerprints",
            "G1-G2: local convex hull at the target composition",
            "Key question: is a pyro+fluor split favored for this hold-out line?",
        ],
    )

    fig_page(prs, "S1  \u6df7\u5408\u7113", "mixing enthalpy vs binary oxide ends", FIGS_A / "figure_s1.png", T["s1"])
    fig_page(prs, "S2  \u968f\u673a\u5747\u503c\u6536\u655b", "sample count and cell size", FIGS_A / "figure_s2.png", T["s2"])
    fig_page(prs, "S3  SQS vs \u968f\u673a\u5206\u5e03", "does SQS sit at the random center?", FIGS_A / "figure_s3.png", T["s3"])
    fig_page(prs, "S4  |SQS-\u968f\u673a|", "absolute gap summary", FIGS_A / "figure_s4.png", T["s4"])
    fig_page(prs, "S5  \u5f1b\u8c6a\u4f4d\u79fb", "structure identity after MACE", FIGS_A / "figure_s5.png", T["s5"])
    fig_page(prs, "S6  A-A \u58f3\u5c42", "(LaSm) 88 vs 704 atoms", FIGS_A / "figure_s6.png", T["s6"])
    fig_page(prs, "S7  RE-O \u8ddd\u79bb", "pyro / fluor fingerprints", FIGS_A / "figure_s7.png", T["s7"])
    fig_page(prs, "G1  \u5c40\u90e8\u51f8\u5305 ehull", "energy above local hull", GCLP_A / "figure_g1.png", T["g1"])
    fig_page(prs, "G2  hull \u5206\u89e3", "decomposition amounts at target", GCLP_A / "figure_g2.png", T["g2"])
    section(prs, "Supply A  \u5c0f\u7ed3", "one composition, clear enthalpy preference", T["supply_a_sum"])

    # ===== Supply B =====
    section(prs, "Supply B", "Fan + RE gate + Gamma_M top20 + Abeles/Wan", T["supply_b_intro"])

    fig_page(
        prs,
        "T1  Abeles \u4f4e\u03ba\u4ee3\u7406",
        "same shortlist, ranked by halves Gamma_Abeles",
        SUP_B / "figure_t1.png",
        T["t1"],
    )
    fig_page(prs, "T2  \u6bcd\u76f8 E_F-E_P", "fluorite minus pyrochlore", SUP_B / "figure_t2.png", T["t2"])
    fig_page(prs, "T3  2+3 vs 3+2", "split enthalpy relative to parent pyro", SUP_B / "figure_t3.png", T["t3"])
    fig_page(prs, "T4  \u6700\u4f18\u62c6\u6cd5\u6392\u5e8f", "least-unfavorable split per composition", SUP_B / "figure_t4.png", T["t4"])
    fig_page(
        prs,
        "T5  \u4e24\u9053\u95f8",
        "Abeles low-kappa proxy vs best-split mix-P",
        SUP_B / "figure_t5.png",
        T["t5"],
    )
    fig_page(prs, "K1  Abeles/Wan \u0393", "gamma_G sweep; not W/mK", SUP_B / "figure_k1.png", T["k1"])
    fig_page(prs, "K2  \u4f4e\u03ba\u4ee3\u7406\u6392\u5e8f", "best-split weighted-half Gamma", SUP_B / "figure_k2.png", T["k2"])
    section(prs, "Supply B  \u5c0f\u7ed3", "screen-scale message", T["supply_b_sum"])

    section(prs, "\u603b\u7ed3", "phenomena across both supplies", T["final"])

    try:
        prs.save(str(OUT))
        print(f"wrote {OUT}", flush=True)
    except PermissionError:
        prs.save(str(OUT_ALT))
        print(f"locked {OUT.name}; wrote {OUT_ALT}", flush=True)
    print(f"slides: {len(prs.slides)}", flush=True)


if __name__ == "__main__":
    main()
