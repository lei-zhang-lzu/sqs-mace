# -*- coding: utf-8 -*-
"""Report PPT for Fan-box dual-phase hafnate: MACE + GCLP.

    python scripts/make_dual_phase_mace_report_pptx.py
"""

from __future__ import annotations

import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from make_he_ceramic_pptx import (  # noqa: E402
    ACCENT,
    CARD,
    GREEN,
    INK,
    MUTED,
    NAVY,
    PALE,
    TEAL,
    WHITE,
    add_para,
    add_text,
    card,
    title_box,
)

OUT = ROOT / "docs" / "hafnate_dual_phase_MACE_GCLP_report.pptx"
FOOT = "hafnate A2Hf2O7  |  Fan box  |  MACE-MPA-0  |  local GCLP"
MACE = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "mace_supply"
FIGS = MACE / "figures"
GCLP = MACE / "gclp" / "figures"
REPORT = MACE / "report_figs"
STRUCT = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_3d"
RED = RGBColor(0xA3, 0x3B, 0x3B)


def U(*codes: int) -> str:
    return "".join(chr(c) for c in codes)


# Chinese phrases built from codepoints so this file stays ASCII-safe.
T = {
    "title": U(0x94EA, 0x9178, 0x76D0) + " Fan" + U(0x76D2) + U(0x53CC, 0x76F8) + " SQS  |  MACE + GCLP",
    "sub": U(0x4EE5) + "(LaSmGdYLu)2Hf2O7" + U(0x4E3A, 0x6837, 0x4F8B) + "  |  " + U(0x7EC4, 0x4F1A, 0x6C47, 0x62A5),
    "agenda": U(0x5185, 0x5BB9),
    "flow": U(0x6D41, 0x7A0B),
    "fan": "Fan" + U(0x76D2) + U(0x4E0E) + "\u0393_M",
    "cells": U(0x53CC, 0x76F8) + U(0x62C6, 0x5206) + U(0x4E0E) + U(0x80DE),
    "mace": "MACE" + U(0x6784, 0x578B, 0x80FD),
    "split": U(0x62C6, 0x5206) + U(0x53CD, 0x5E94) + " + GCLP",
    "conc": U(0x7ED3, 0x8BBA),
    "next": U(0x4E0B, 0x4E00, 0x6B65),
}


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


def bullets(slide, left, top, width, height, lines, size=16):
    card(slide, left, top, width, height, WHITE)
    tb = slide.shapes.add_textbox(left + Inches(0.18), top + Inches(0.12), width - Inches(0.3), height - Inches(0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    add_text(tf, lines[0], size=size, color=INK, space_after=8)
    for line in lines[1:]:
        add_para(tf, line, size=size, color=INK, space_after=6, bullet=True)


def kpi(slide, left, top, width, height, value, label, color=NAVY):
    card(slide, left, top, width, height, WHITE)
    vb = slide.shapes.add_textbox(left + Inches(0.12), top + Inches(0.12), width - Inches(0.2), Inches(0.45))
    add_text(vb.text_frame, value, size=22, bold=True, color=color, space_after=0)
    lb = slide.shapes.add_textbox(left + Inches(0.12), top + Inches(0.58), width - Inches(0.2), Inches(0.55))
    add_text(lb.text_frame, label, size=12, color=MUTED, space_after=0)


def pic(slide, path: Path, left, top, width, height=None):
    if not path.exists():
        card(slide, left, top, width, height or Inches(3.2), CARD)
        tb = slide.shapes.add_textbox(left + Inches(0.2), top + Inches(1.2), width - Inches(0.4), Inches(0.5))
        add_text(tb.text_frame, f"missing: {path.name}", size=12, color=RED)
        return
    if height is None:
        slide.shapes.add_picture(str(path), left, top, width=width)
    else:
        slide.shapes.add_picture(str(path), left, top, width=width, height=height)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    # 1 title
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    acc = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(0.18), prs.slide_height)
    acc.fill.solid()
    acc.fill.fore_color.rgb = TEAL
    acc.line.fill.background()
    tb = s.shapes.add_textbox(Inches(0.7), Inches(2.1), Inches(11.5), Inches(1.2))
    add_text(tb.text_frame, T["title"], size=32, bold=True, color=WHITE, space_after=10)
    sb = s.shapes.add_textbox(Inches(0.7), Inches(3.4), Inches(11.5), Inches(0.8))
    add_text(sb.text_frame, T["sub"], size=18, color=CARD, space_after=0)
    note = s.shapes.add_textbox(Inches(0.7), Inches(5.8), Inches(11.5), Inches(0.6))
    add_text(
        note.text_frame,
        "B=Hf fixed  |  O/M=1.75  |  dual phase = two crystals, not one interface cell",
        size=14,
        color=CARD,
        space_after=0,
    )

    # 2 agenda
    s = blank(prs)
    title_box(s, T["agenda"], "from Fan label to local hull")
    bullets(
        s,
        Inches(0.5),
        Inches(1.3),
        Inches(12.2),
        Inches(5.4),
        [
            "1. Question: can Fan-box (LaSmGdYLu)2Hf2O7 prefer a pyrochlore+fluorite split?",
            "2. Descriptors: Fan box is a dual-phase label; Gamma_M ranks low-kappa candidates",
            "3. Cells: 2+3 and 3+2 half-cell cubic SQS + five-element parents",
            "4. Energy: MACE full-cell relax; SQS vs same-size random",
            "5. Stability: split reaction DeltaE and local GCLP hull",
            "6. Takeaways and what to screen next",
        ],
        size=18,
    )

    # 3 pipeline
    s = blank(prs)
    title_box(s, T["flow"], "what was actually computed")
    steps = [
        ("1", "252 comps", "A-pool 5-RE"),
        ("2", "Fan box", "123 labels"),
        ("3", "one line", "LaSmGdYLu"),
        ("4", "SQS cells", "P/F halves"),
        ("5", "MACE", "fmax 0.05"),
        ("6", "GCLP", "local hull"),
    ]
    for i, (n, h, b) in enumerate(steps):
        x = Inches(0.45 + i * 2.1)
        card(s, x, Inches(2.0), Inches(1.95), Inches(2.6), WHITE)
        nb = s.shapes.add_textbox(x + Inches(0.12), Inches(2.15), Inches(1.7), Inches(0.45))
        add_text(nb.text_frame, n, size=24, bold=True, color=TEAL, space_after=0)
        hb = s.shapes.add_textbox(x + Inches(0.12), Inches(2.7), Inches(1.7), Inches(0.5))
        add_text(hb.text_frame, h, size=16, bold=True, color=NAVY, space_after=0)
        bb = s.shapes.add_textbox(x + Inches(0.12), Inches(3.3), Inches(1.7), Inches(0.9))
        add_text(bb.text_frame, b, size=13, color=MUTED, space_after=0)
    bullets(
        s,
        Inches(0.5),
        Inches(5.0),
        Inches(12.2),
        Inches(1.7),
        [
            "Fan box 123 compositions were NOT all run with MACE.",
            "Long wall-time was many cells on ONE composition: end members, randoms, 2376-atom pyro, parents.",
        ],
        size=15,
    )

    # 4 Fan + gamma
    s = blank(prs)
    title_box(s, T["fan"], "LaSmGdYLu is not a Gamma_M top pick")
    pic(s, REPORT / "fan_gamma_rank.png", Inches(0.4), Inches(1.2), Inches(7.4))
    bullets(
        s,
        Inches(8.0),
        Inches(1.3),
        Inches(4.8),
        Inches(5.4),
        [
            "Fan: r in [1.4,1.5] and delta_r > 5%",
            "This line: r=1.490, delta_r=5.82%",
            "Gamma_M rank in Fan: 40 / 123",
            "Top Gamma_M: Y+La+heavy RE (YLaTmYbLu ...)",
            "Fan answers dual-phase chance",
            "Gamma_M answers phonon-scattering proxy",
            "Do not multiply the two into one score",
        ],
        size=15,
    )

    # 5 dual split definition + structures
    s = blank(prs)
    title_box(s, T["cells"], "2+3 and 3+2 are two separate crystals")
    kpi(s, Inches(0.45), Inches(1.25), Inches(3.0), Inches(1.15), "2+3", "P (LaSm) + F (YGdLu)\nx_large=0.4", TEAL)
    kpi(s, Inches(3.6), Inches(1.25), Inches(3.0), Inches(1.15), "3+2", "P (LaSmGd) + F (YLu)\nx_large=0.6", ACCENT)
    kpi(s, Inches(6.75), Inches(1.25), Inches(3.0), Inches(1.15), "parent", "single-phase F and P\n5 RE together", NAVY)
    kpi(s, Inches(9.9), Inches(1.25), Inches(2.9), Inches(1.15), "704/324", "working cubic sizes\n2376 for LaSmGd", GREEN)
    for i, name in enumerate(
        [
            "LaSmGdYLu_2p3_fragLaSm_pyrochlore_init.png",
            "LaSmGdYLu_2p3_fragYGdLu_fluorite_init.png",
            "LaSmGdYLu_3p2_fragLaSmGd_pyrochlore_init.png",
            "LaSmGdYLu_3p2_fragYLu_fluorite_init.png",
        ]
    ):
        pic(s, STRUCT / name, Inches(0.4 + i * 3.2), Inches(2.7), Inches(3.0), Inches(3.5))

    # 6 MACE S1
    s = blank(prs)
    title_box(s, "MACE S1  mixing enthalpy", "same-size random mean vs SQS")
    pic(s, FIGS / "figure_s1.png", Inches(0.35), Inches(1.15), Inches(8.0))
    bullets(
        s,
        Inches(8.5),
        Inches(1.3),
        Inches(4.3),
        Inches(5.4),
        [
            "Calculator: MACE medium-mpa-0, float32",
            "Full-cell FrechetCellFilter, fmax 0.05 eV/A",
            "Pyrochlore mixing ~ -41 to -43 kJ/mol",
            "Fluorite mixing ~ -7 to -14 kJ/mol",
            "Pyro SQS coincides with random mean",
            "Not a 2+3 vs 3+2 ranking by itself",
        ],
        size=14,
    )

    # 7 SQS vs random
    s = blank(prs)
    title_box(s, "MACE S3 / S4  SQS vs random", "configuration energy scale collapses vs rigid-ion")
    pic(s, FIGS / "figure_s3.png", Inches(0.3), Inches(1.15), Inches(6.3))
    pic(s, REPORT / "gap_buck_vs_mace.png", Inches(6.7), Inches(1.15), Inches(6.2))
    bullets(
        s,
        Inches(0.4),
        Inches(5.35),
        Inches(12.4),
        Inches(1.4),
        [
            "MACE: pyro gaps ~0; fluorite gaps 5.5 and 1.3 kJ/mol. Rigid-ion had 39 and 137 kJ/mol for fluorite.",
            "Use MACE for ranking. Rigid-ion supply is diagnostic of that potential only.",
        ],
        size=14,
    )

    # 8 structure after relax
    s = blank(prs)
    title_box(s, "MACE S5 / S7  structure after relax", "two lattices stay distinct")
    pic(s, FIGS / "figure_s5.png", Inches(0.3), Inches(1.15), Inches(6.3))
    pic(s, FIGS / "figure_s7.png", Inches(6.7), Inches(1.15), Inches(6.2))
    bullets(
        s,
        Inches(0.4),
        Inches(5.4),
        Inches(12.4),
        Inches(1.3),
        [
            "Pyrochlore keeps two short RE-O shells (~2.3 and ~2.6 A). Fluorite has one first peak (~2.2 A).",
            "Displacement overlay: ions stay near the parent lattice; no collapse into the other structure.",
        ],
        size=14,
    )

    # 9 parent + split numbers
    s = blank(prs)
    title_box(s, T["split"], "parent lattice first, then the separation reaction")
    kpi(s, Inches(0.45), Inches(1.25), Inches(4.0), Inches(1.3), "-206 meV", "E(F)-E(P) parent\npyrochlore lower", TEAL)
    kpi(s, Inches(4.65), Inches(1.25), Inches(4.0), Inches(1.3), "+30.5", "3+2 vs pyro parent\nmeV/cation", ACCENT)
    kpi(s, Inches(8.85), Inches(1.25), Inches(4.0), Inches(1.3), "+121", "2+3 vs pyro parent\nmeV/cation", RED)
    bullets(
        s,
        Inches(0.45),
        Inches(2.8),
        Inches(12.3),
        Inches(3.8),
        [
            "DeltaE = x E(large pyro) + (1-x) E(small fluor) - E(parent)",
            "Parent used: lower single-phase cell = pyrochlore 5x2x2 (cubic 5x5x5 pyro OOMs on 16 GB)",
            "Both splits are ABOVE the single-phase pyrochlore. 3+2 is less unfavorable than 2+3.",
            "SQS and random-mean halves give the same sign.",
            "Caveat: ~30 meV for 3+2 is near the 5x2x2 vs cubic-parent uncertainty.",
        ],
        size=16,
    )

    # 10 GCLP
    s = blank(prs)
    title_box(s, "GCLP local hull", "closed PhaseDiagram on MACE oxides + half-cells + parents")
    pic(s, REPORT / "gclp_ehull_cation.png", Inches(0.35), Inches(1.15), Inches(7.2))
    bullets(
        s,
        Inches(7.7),
        Inches(1.25),
        Inches(5.1),
        Inches(5.4),
        [
            "Entries: HfO2, RE2O3, four SQS halves, two parents",
            "Elemental terminals set to 0 (algorithm only)",
            "Target decomposition = parent pyro (amount 1)",
            "e_hull / meV/cation:",
            "  pyro 0 | 3+2 +30.5",
            "  2+3 +121 | fluor +206",
            "Same ordering as direct split DeltaE",
            "Missing phases can still move the hull",
        ],
        size=14,
    )

    # 11 conclusions
    s = blank(prs)
    title_box(s, T["conc"], "what this one composition supports")
    bullets(
        s,
        Inches(0.5),
        Inches(1.3),
        Inches(12.2),
        Inches(5.4),
        [
            "Fan membership does not mean the split is lower than the single phase.",
            "On MACE, pyrochlore SQS can stand for a random solid solution; fluorite SQS is ordinary, not a deep outlier.",
            "For (LaSmGdYLu)2Hf2O7, keeping all five RE in one pyrochlore is locally preferred over 2+3 or 3+2.",
            "3+2 is closer to the hull than 2+3, but still positive.",
            "This line is Gamma_M rank 40/123 in the Fan box: good pipeline test, not a low-kappa shortlist head.",
            "Rigid-ion size/config gaps were potential artifacts; do not rank with them.",
        ],
        size=16,
    )

    # 12 next
    s = blank(prs)
    title_box(s, T["next"], "screening advice for low-kappa + high-Tm from the Fan box")
    bullets(
        s,
        Inches(0.5),
        Inches(1.3),
        Inches(12.2),
        Inches(5.4),
        [
            "Keep Fan box as dual-phase label only.",
            "Rank inside the box by Gamma_M for low-kappa shortlist (top 10-20).",
            "Add a melting-point proxy as a separate gate; do not multiply with Gamma_M.",
            "Run MACE only on the shortlist: parent F/P + four half-cell SQS + DeltaE_split.",
            "Add GCLP/hull on that shortlist with the same MACE phase set.",
            "Defer full random histograms / size ladders until 3-5 survivors remain.",
        ],
        size=16,
    )

    prs.save(OUT)
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
