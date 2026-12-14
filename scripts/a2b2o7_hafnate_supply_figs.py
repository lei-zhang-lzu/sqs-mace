"""Supplementary PDF of the dual-phase Wolff figures already on disk.

Reads the six png files in figures_wolff/dual and writes one A4 page each,
with an English caption. It does not recompute energies.

    python scripts/a2b2o7_hafnate_supply_figs.py
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

ROOT = Path(__file__).resolve().parent.parent
FIG_DIR = (
    ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "figures_wolff" / "dual"
)
OUT_DIR = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic" / "supplement"

FONT = r"C:\Windows\Fonts\simhei.ttf"

COVER = [
    "双相 SQS 补充图",
    "(LaSmGdYLu)2Hf2O7，两块分开的晶体。",
    "",
    "2+3 = 烧绿石 (LaSm)2Hf2O7 + 萤石 (YGdLu)2Hf2O7",
    "3+2 = 烧绿石 (LaSmGd)2Hf2O7 + 萤石 (YLu)2Hf2O7",
    "",
    "图号对应 Wolff-Goodrich, MSMSE 23 (2015) 055001 各图的用途。",
    "能量是固定体积的刚体离子势，不是 MACE。",
    "",
    "S1  四块采用胞的混合焓",
    "S2  随机平均随尺寸的收敛",
    "S3  SQS 与同尺寸随机分布",
    "S4  SQS 与随机平均的绝对差距",
    "S5  未弛豫结构与放大后的位移",
    "S6  A 位对关联误差",
    "S7  弛豫后的 RE-O 径向分布",
]

METHOD = [
    "这些图怎么来的",
    "",
    "四块胞都是 sqsgenerator 生成的立方 SQS。双相是两块晶体，不是一块界面超胞。",
    "2+3：(LaSm)2Hf2O7 烧绿石，2x2x2，704 个原子；",
    "     (YGdLu)2Hf2O7 萤石，3x3x3，324 个位点。",
    "3+2：(LaSmGd)2Hf2O7 烧绿石，3x3x3，2376 个原子；",
    "     (YLu)2Hf2O7 萤石，3x3x3，324 个位点。",
    "烧绿石只重排 A 位，Hf 和氧不动。萤石把阳离子和氧空位分开重排。",
    "壳层权重为 1、0.5、0.25。空位在写 CIF 之前删去，O/M = 1.75。",
    "",
    "能量用同一套刚体势：Buckingham 近程项加 Ewald 库仑。",
    "电荷取 Hf4+、稀土 3+、O2-。体积锁在各 CIF 的晶格常数上，离子用 FIRE 弛豫。",
    "随机胞与对应 SQS 同成分、同尺寸，用来看 SQS 是否代表随机固溶。",
    "",
    "S1 的混合焓是 dH = E - 阳离子分数与端元能量的乘积之和。",
    "端元是同一晶格常数下的 2x2x2 萤石。HfO2 没有空位；",
    "每个 REO1.5 每个阳离子两个空位，使晶胞保持电中性。",
    "单位是 kJ/mol 每个阳离子。96 位点和 88 原子胞没有画进 S1。",
]

SUMMARY = [
    "总结",
    "",
    "采用的四块胞是：704 原子 (LaSm) 烧绿石、324 位点 (YGdLu) 萤石、",
    "2376 原子 (LaSmGd) 烧绿石、324 位点 (YLu) 萤石。",
    "",
    "烧绿石的 SQS 和同尺寸随机平均很接近：(LaSm) 低 6 kJ/mol，",
    "(LaSmGd) 只差 0.1 kJ/mol。这两块可以代表随机固溶。",
    "萤石的 SQS 低于同尺寸随机带：(YGdLu) 低 39 kJ/mol，(YLu) 低 137 kJ/mol。",
    "报告萤石能量时要和随机平均分开，不能把 SQS 叫做随机平均。",
    "",
    "弛豫之后两种结构仍然分得开。烧绿石保持两套短的 RE-O 距离，",
    "萤石只有一套，第一峰约在 2.3 A。",
    "",
    "88 原子和 96 位点相对更大的胞有一百到数百 kJ/mol 的尺寸偏差。",
    "S2 里 (YLu) 的 3x3x3 随机平均仍比 5x5x5 低约 188 kJ/mol。",
    "文献中 324 位点与 5x5x5 相差约 1.5 kJ/mol 的结果，这里没有出现。",
    "",
    "这套图不比较 2+3 和 3+2 哪一种拆法更低。",
    "那要把两块半胞按阳离子配比相加，再减去五种稀土留在同一块晶体里的能量。",
]

PAGES = (
    (
        OUT_DIR / "figure_s1.png",
        "S1  四块采用胞相对端元的混合焓。蓝柱是同尺寸随机平均，橙柱是 SQS。\n"
        "做法：各胞能量减去同一晶格常数下 HfO2 与 REO1.5 端元的加权和。\n"
        "(LaSm) 随机平均 -26、SQS -32；(LaSmGd) 两者都是 -47 kJ/mol。\n"
        "这两块烧绿石的 SQS 可以代表随机固溶。\n"
        "(YGdLu) 随机平均 93、SQS 54；(YLu) 随机平均 0.6、SQS -137。\n"
        "萤石 SQS 明显更低，(YLu) 已经落在同尺寸随机带外面。",
    ),
    (
        FIG_DIR / "fig2_dual.png",
        "S2  随机胞弛豫能量对样品数的滑动平均，用来看这个尺寸的平均是否还在漂。\n"
        "左：(YLu) 萤石，相对 5x5x5 的平均。各条曲线自己已经走平，\n"
        "但 2x2x2 仍比 5x5x5 低约 400 kJ/mol，3x3x3 仍低约 188 kJ/mol。\n"
        "右：(LaSm) 烧绿石，相对 704 原子胞的平均。\n"
        "704 原子贴在零线；88 原子胞低约 130 kJ/mol。采用的是 704 原子。",
    ),
    (
        FIG_DIR / "fig3_dual.png",
        "S3  同尺寸随机胞的能量减去它们自己的平均。橙色是 SQS；落在分布外就标在图外。\n"
        "(LaSm) 704 原子的随机分布只有约 1.5 kJ/mol 宽，SQS 低 6 kJ/mol。\n"
        "(YGdLu) 的 SQS 低 39 kJ/mol，靠在随机带左缘。\n"
        "(LaSmGd) 的 SQS 高 0.1 kJ/mol，和 4 个随机样品分不开。\n"
        "(YLu) 324 位点的 SQS 低 137 kJ/mol，在随机带外面。",
    ),
    (
        FIG_DIR / "fig4_dual.png",
        "S4  柱高是 SQS 与同尺寸随机平均之差的绝对值。\n"
        "左：(YLu) 96 位点差 69 kJ/mol，324 位点差 137 kJ/mol。大胞离随机平均更远。\n"
        "右：(LaSm) 88 原子差 26 kJ/mol，704 原子差 6 kJ/mol。\n"
        "采用的是 704 原子。88 原子这一柱在两次相同设置的 SQS 中变过，\n"
        "只说明小胞不稳定，不作为定量结果。",
    ),
    (
        FIG_DIR / "fig5_dual.png",
        "S5  深色球是未弛豫的 SQS，浅色尖端是弛豫位移，按图上的倍数放大。\n"
        "真实位移多在 0.02-0.2 A，不放大就和深色球叠在一起。\n"
        "超过 500 个原子的胞只画一个常规胞的角。连线是短于 2.85 A 的阳离子-氧。\n"
        "烧绿石位移小，(LaSmGd) 放大 24 倍；(YLu) 最大位移接近 0.9 A，只放大 5 倍。\n"
        "弛豫没有把烧绿石和萤石画成同一种结构。",
    ),
    (
        FIG_DIR / "fig6_dual.png",
        "S6  (LaSm) 烧绿石 A 位的对关联误差：704 原子减去 88 原子。\n"
        "负值表示大胞更接近随机合金。只画 88 原子胞里分得开的三个 A-A 距离。\n"
        "3.85 A 处为 -0.042。6.66 A 和 7.69 A 两边都已是随机比例，所以差值为 0。\n"
        "704 原子 SQS 的目标函数是 0，这根柱子来自 88 原子胞最近邻的剩余误差。\n"
        "更远的壳在小胞里折回同一距离，没有画出来。",
    ),
    (
        FIG_DIR / "fig7_dual.png",
        "S7  弛豫后的稀土-氧径向分布。黑线是同尺寸随机平均，橙线是 SQS。\n"
        "虚线是未弛豫结构的理想近邻距离。\n"
        "烧绿石有两套短 RE-O，对应 48f 和 8b 氧；(LaSmGd) 弛豫后两个峰还在。\n"
        "萤石只有一个第一近邻峰，约在 2.3 A。\n"
        "(YLu) 在 2 A 以下的小尾巴是个别 RE-O 被拉到约 1.15 A，不是距离折错。",
    ),
)


def add_text_page(pdf, paragraphs: list[str], wide: bool = False) -> None:
    from matplotlib import font_manager

    prop = font_manager.FontProperties(fname=FONT)
    page = (11.69, 8.27) if wide else (8.27, 11.69)
    fig = plt.figure(figsize=page)
    fig.patch.set_facecolor("white")
    fig.text(
        0.08, 0.94, "\n".join(paragraphs),
        va="top", ha="left", fontsize=12, fontproperties=prop, linespacing=1.45,
    )
    pdf.savefig(fig)
    plt.close(fig)


def add_image_page(pdf, image_path: Path, caption: str) -> None:
    from matplotlib import font_manager

    prop = font_manager.FontProperties(fname=FONT)
    image = plt.imread(image_path)
    height_px, width_px = image.shape[:2]
    page_w, page_h = 11.69, 8.27
    caption_lines = caption.count("\n") + 1
    caption_in = 0.22 + 0.24 * caption_lines
    avail_w = page_w - 0.8
    avail_h = page_h - caption_in - 0.28
    draw_w = avail_w
    draw_h = draw_w * height_px / width_px
    if draw_h > avail_h:
        draw_h = avail_h
        draw_w = draw_h * width_px / height_px
    fig = plt.figure(figsize=(page_w, page_h))
    fig.patch.set_facecolor("white")
    left = (page_w - draw_w) / 2 / page_w
    bottom = (caption_in + 0.06) / page_h
    ax = fig.add_axes((left, bottom, draw_w / page_w, draw_h / page_h))
    ax.imshow(image)
    ax.axis("off")
    fig.text(
        0.05, (caption_in - 0.06) / page_h, caption,
        va="top", ha="left", fontsize=10, fontproperties=prop, linespacing=1.35,
    )
    pdf.savefig(fig)
    plt.close(fig)


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = OUT_DIR / "dual_phase_supply_explained.pdf"
    txt_path = OUT_DIR / "dual_phase_supply_explained.txt"
    lines = list(COVER) + [""] + list(METHOD)
    with PdfPages(pdf_path) as pdf:
        add_text_page(pdf, COVER, wide=True)
        add_text_page(pdf, METHOD, wide=True)
        for name, caption in PAGES:
            add_image_page(pdf, name, caption)
            lines.extend(["", caption.replace("\n", " ")])
        add_text_page(pdf, SUMMARY, wide=True)
    lines.extend([""] + list(SUMMARY))
    txt_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"wrote {pdf_path}")
    print(f"wrote {txt_path}")


if __name__ == "__main__":
    main()
