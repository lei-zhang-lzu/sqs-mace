"""课题1.1进展稿：双相高熵铪酸盐。版式对齐《领创》实施方案（宋体正文、首行缩进、1.5倍行距）。

数字只取 outputs/a2b2o7_hafnate 已归档表，不把气凝胶、辐照、老化写成已完成。
"""

from __future__ import annotations

import pandas as pd
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, Twips

ROOT = Path(__file__).resolve().parent.parent
OUTS = [
    Path(r"C:\Users\lzu\Desktop\文档\领创_课题1.1_双相铪酸盐进展.docx"),
    ROOT / "docs" / "paper" / "课题1.1_双相铪酸盐进展.docx",
]


def set_run(run, size=12, bold=False, font="宋体", latin="Times New Roman"):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = latin
    run.font.color.rgb = None
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = rPr.makeelement(qn("w:rFonts"), {})
        rPr.append(rFonts)
    rFonts.set(qn("w:ascii"), latin)
    rFonts.set(qn("w:hAnsi"), latin)
    rFonts.set(qn("w:eastAsia"), font)


def add_para(doc, text, *, size=12, bold=False, center=False, first=True, space_before=0, space_after=0, font="宋体"):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.first_line_indent = Cm(0.74) if first else Cm(0)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if center else WD_ALIGN_PARAGRAPH.JUSTIFY
    run = p.add_run(text)
    set_run(run, size=size, bold=bold, font=font)
    return p


def add_heading_line(doc, text):
    return add_para(doc, text, size=14, bold=True, first=False, space_before=12, space_after=6, font="黑体")


def shade_header(cell):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:fill"): "F2F2F2", qn("w:val"): "clear"})
    tcPr.append(shd)


def add_table(doc, headers, rows, font_size=9):
    table = doc.add_table(rows=1 + len(rows), cols=len(headers))
    table.style = "Table Grid"
    table.autofit = True
    for j, h in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = ""
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
        run = p.add_run(h)
        set_run(run, size=font_size, bold=True)
        shade_header(cell)
    for i, row in enumerate(rows):
        for j, val in enumerate(row):
            cell = table.rows[i + 1].cells[j]
            cell.text = ""
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
            run = p.add_run(val)
            set_run(run, size=font_size, bold=False)
    return table


def add_figure(doc, path: Path, caption: str, width_cm: float = 15.2):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.space_before = Pt(8)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.SINGLE
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    add_para(doc, caption, size=10.5, center=True, first=False, space_after=6)


def mev(x) -> str:
    n = int(round(float(x)))
    if n < 0:
        return f"−{abs(n)}"
    if n > 0:
        return f"+{n}"
    return "0"


def fml(name: str) -> str:
    return f"({name})₂Hf₂O₇"


ROLE = {
    "YHoErYbLu": "文献单萤石",
    "LaSmGdYLu": "文献焦绿石+萤石",
    "YLaHoYbLu": "含镧、高无序",
    "YLaSmErYb": "含镧、高无序",
    "LaSmGdHoEr": "含镧",
    "YDyHoErTm": "最低尺寸无序",
    "DyHoErTmLu": "文献单萤石，梯子外",
    "SmDyHoErYb": "无镧、近简并",
    "LaSmTmYbLu": "尺寸无序最大",
}


def energy_tables() -> tuple[list[list[str]], list[list[str]]]:
    root = ROOT / "outputs" / "a2b2o7_hafnate"
    lad = pd.read_csv(root / "ranked_pyro_vs_fluorite.csv")
    ladder_rows: list[list[str]] = []
    ordered = pd.concat(
        [
            lad[lad["queue_rank"].notna()].sort_values("delta_r_pct"),
            lad[lad["queue_rank"].isna()],
        ],
        ignore_index=True,
    )
    for rec in ordered.itertuples(index=False):
        name = str(rec.fiber)
        label = fml(name) + ("（补算）" if pd.isna(rec.queue_rank) else "")
        phase = "焦绿石" if bool(rec.pyrochlore_lower) else "萤石"
        ladder_rows.append(
            [
                label,
                f"{rec.r_A_over_r_Hf:.3f}",
                f"{rec.delta_r_pct:.2f}",
                "是" if int(rec.in_fan_box) else "否",
                mev(rec.dE_F_minus_P_meV),
                phase,
            ]
        )
    dual = pd.read_csv(root / "ranked_dual_phase.csv")
    dual_rows: list[list[str]] = []
    for parent, block in dual.groupby("parent", sort=False):
        best = block.loc[block["dE_PF_meV"].idxmax()]
        dual_rows.append(
            [
                fml(str(parent)),
                ROLE.get(str(parent), ""),
                str(best["split"]),
                str(best["large"]).replace("-", "–"),
                str(best["small"]).replace("-", "–"),
                mev(best["dE_PF_meV"]),
            ]
        )
    def signed(text: str) -> int:
        return int(text.replace("−", "-"))

    dual_rows.sort(key=lambda row: signed(row[-1]), reverse=True)
    if len(ladder_rows) != 21 or len(dual_rows) != 9:
        raise RuntimeError(f"table size {len(ladder_rows)} / {len(dual_rows)}")
    return ladder_rows, dual_rows


def build(fig: Path) -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Twips(11906)
    sec.page_height = Twips(16838)
    sec.left_margin = Cm(2.54)
    sec.right_margin = Cm(2.54)
    sec.top_margin = Cm(2.54)
    sec.bottom_margin = Cm(2.54)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    add_para(doc, "中核集团领创科研项目", size=16, bold=True, center=True, first=False, font="黑体")
    add_para(doc, "课题进展", size=16, bold=True, center=True, first=False, space_after=6, font="黑体")
    add_para(
        doc,
        "项目名称：核用高性能高熵陶瓷隔热材料设计制备及应用研究",
        size=12,
        center=True,
        first=False,
    )
    add_para(
        doc,
        "课题1.1  双相高熵铪酸盐基元的优化设计",
        size=14,
        bold=True,
        center=True,
        first=False,
        space_before=6,
        font="黑体",
    )
    add_para(
        doc,
        "统计区间：2026年6月至2026年12月　　承研单位：兰州大学",
        size=12,
        center=True,
        first=False,
        space_after=6,
    )
    add_para(
        doc,
        "本文件只写课题1.1，即实施方案中的“高熵陶瓷气凝胶隔热材料的优化设计”。"
        "课题1.1本年度用两条计算管线完成同一项基元设计：一条用小胞阳离子打乱覆盖组成，一条用 sqsgenerator 立方超胞核对文献共存纤维。"
        "两条管线的对象都是B位锁定铪的等摩尔五元A₂Hf₂O₇，都只报告描述符与0 K焓。"
        "气凝胶制备与表征归子课题1.2，辐照老化与高温老化归课题二，不记入课题1.1已完成工作。",
    )

    add_heading_line(doc, "一、项目研究目标")
    add_para(
        doc,
        "实施方案将课题一分为优化设计与可控制备，将课题二分为辐照老化与高温老化。"
        "子课题1.1承担高熵基元的优化设计，子课题1.2承担气凝胶纺丝与表征。"
        "隔热层位于同位素热源与外壳之间，最终样品要同时承受高温和中子注量。"
        "基元的相若没有先分清，孔结构设计和老化试验就没有可对照的组成。"
        "因此2026年度把子课题1.1收束到B位锁定铪的等摩尔五元A₂Hf₂O₇，氧化学计量固定为O/M=1.75，与焦绿石A₂B₂O₇相同。",
    )
    add_para(
        doc,
        "A₂Hf₂O₇兼有萤石衍生结构对氧空位的容纳能力和稀土在A位的固溶能力。"
        "文献中的高熵稀土铪酸盐已经给出焦绿石与缺陷萤石共存的烧结图像，并用半径比"
        "r＝r̄_A（配位数8）/r_Hf（配位数6）以及A位尺寸无序δ_r圈出经验窗口：r约在1.4–1.5，且δ_r>5%。"
        "本课题用来核对的两根纤维是(YHoErYbLu)₂Hf₂O₇和(LaSmGdYLu)₂Hf₂O₇，文献分别记为单萤石、焦绿石与萤石共存。"
        "Subramanian对A₂B₂O₇焦绿石给出的半径比经验下限约为1.46，低于该值时更常出现缺陷萤石。"
        "上述窗口在本课题中只给组成加标签。标签不删除组成，也不代替焓计算。",
    )
    add_para(
        doc,
        "本阶段计算回答焓，分两层。"
        "第一层比较同一化学式上的无序缺陷萤石和Fd-3m焦绿石，ΔE＝E(萤石)−E(焦绿石)，正值表示焦绿石更低。"
        "第二层按Shannon半径把A位稀土分成大端和小端：大端只建焦绿石，小端只建无序萤石，两边仍是A₂Hf₂O₇。"
        "辞开焓ΔE_PF＝min(E_萤石, E_焦绿石)−[x E_焦绿石(大端)+(1−x) E_萤石(小端)]，正值表示混合物低于单相。"
        "x为大端稀土个数除以5。两种整数劈法分别是2个大离子加3个小离子（x=0.4）和3个大离子加2个小离子（x=0.6）。"
        "同一化学式上两种格子的焓接近，单独还不构成实验双相的判据。"
        "C型稀土倍半氧化物与二氧化铪的分相不计入本课题的双相。"
        "这两层计算都放在课题1.1里面。管线一用约110原子的阳离子打乱，负责252条描述符、同计量梯子和短队列辞开。"
        "管线二用 sqsgenerator 的立方超胞，只核对文献共存纤维(LaSmGdYLu)₂Hf₂O₇，把胞尺寸放到无序萤石已经检验过的尺度上。"
        "管线二相对凸包的高度越大越不稳定，和管线一 ΔE_PF 的正号不是同一约定，两张表不互相改数。",
    )
    add_para(doc, "据此，本课题本阶段研究目标如下。")
    add_para(
        doc,
        "（1）在Shannon配位数8半径齐全的A位池上建立等摩尔五元A₂Hf₂O₇描述符全表。"
        "每条组成给出半径比、A位尺寸无序、A位质量反差，并标注是否落入上述两个经验窗口。"
        "等摩尔五元的A位组合方式数相同，组合熵不用于给组成排序。"
        "验收口径是全池252条全部入库，窗口只标注、不删减。",
    )
    add_para(
        doc,
        "（2）在O/M=1.75上，用两条管线完成同一套焓比较。"
        "管线一给出梯子上20条同计量ΔE，以及9个母体两种劈法的ΔE_PF。"
        "管线二对(LaSmGdYLu)₂Hf₂O₇用立方超胞重做单相和两种劈法，写出相对局域凸包的高度；未收敛的胞单独标明。"
        "252条不要求全部换成立方超胞。"
        "实施方案中另列的第一性原理形成能、氧空位与反位缺陷能垒、分子动力学非晶化评估，本年度不作为交付。",
    )
    add_para(
        doc,
        "（3）形成可交给子课题1.2的组成边界：写明哪些组成在0 K焓上单相萤石更低，哪些弱正只保留为观察边界、不写成实验双相名单。"
        "实施方案列出的导热系数、可恢复压缩、室温抗压强度、1000℃服役热导增量以及给定中子注量下的热导增量，都针对气凝胶样品。"
        "这些指标的实测值不列入本课题本年度目标。",
    )

    ladder_rows, dual_rows = energy_tables()

    add_heading_line(doc, "二、年度研究内容及完成情况")
    add_para(
        doc,
        "2026年度的计算全部记在课题1.1下，分两条管线，都已完成到各自的验收口径。"
        "管线一见图1：描述符全表、同计量梯子、短队列辞开。管线二用 sqsgenerator 立方超胞核对(LaSmGdYLu)₂Hf₂O₇。"
        "气凝胶制备、辐照与高温老化留在其他课题。",
    )
    add_figure(
        doc,
        fig / "fig_hafnate_flow.png",
        "图1  课题1.1本年度计算流程。描述符覆盖全部252条且不按经验窗删减；能量先做20条同计量比较，再做9个母体的辞开焓。",
        width_cm=15.6,
    )
    add_para(
        doc,
        "（1）描述符全表，已完成。A位取钇、镧、钐、钆、镝、钬、铒、铥、镱、镥，等摩尔五元的组合数为C(10,5)=252，B位固定为铪。"
        "离子半径采用Shannon修订值：稀土取配位数8，铪取焦绿石B位的配位数6。"
        "尺寸无序和质量反差只在A位等摩尔分数上计算，δ_r＝100×[Σ x_i(1−r_i/r̄_A)²]^(1/2)，质量反差取Γ_M＝Σ x_i(1−M_i/M̄)²。"
        "全表半径比为1.401–1.504，δ_r为1.14%–6.81%，Γ_M为4.6×10⁻⁴–0.048。"
        "r≥1.46的组成103条；同时满足1.4≤r≤1.5且δ_r>5%的组成123条。"
        "含镧与不含镧各126条。不含镧时δ_r最高为4.00%，到不了5%的窗限，因此123条经验窗全部含镧；含镧的126条里另有3条落在窗外。"
        "在这个十元池里，经验窗主要是在标记含镧的高尺寸无序组成，不能单独当作双相筛选项。"
        "两根文献纤维强制保留：(YHoErYbLu)₂Hf₂O₇的r=1.408、δ_r=1.65%，落在窗外；(LaSmGdYLu)₂Hf₂O₇的r=1.490、δ_r=5.82%，落在窗内且r≥1.46。"
        "距r=1.46在0.01以内的组成另列了62条，本年度不对这62条逐条做能量。"
        "镨、钕、铕、铽缺少配位数8的半径。文献图上r约1.54的纯焦绿石端元含这类元素，本年度不编造半径，也不外推到该端元。"
        "描述符分布见图2。浅色点是252条全表，圆圈是已进入能量计算的组成，星号是两根文献纤维。",
    )
    add_figure(
        doc,
        fig / "fig_hafnate_descriptor.png",
        "图2  252条等摩尔五元的半径比与A位尺寸无序。阴影为r∈[1.4, 1.5]且δ_r>5%的经验窗，竖直点线为r=1.46。",
        width_cm=14.2,
    )
    add_para(
        doc,
        "（2）同计量焓梯子，已完成。252条不全算能量。沿δ_r从低到高均匀抽取18条，再强制放入两根文献纤维，共20条。"
        "焦绿石按Fd-3m构筑。五元A位使用含20个A、20个铪、70个氧的超胞，共110个原子；氧的48f参数取与文献原点一致、且不与阳离子重叠的位置。"
        "无序萤石取40个阳离子，其中A位五元等摩尔、铪占一半。相对满氧萤石的氧空位分数δ=0.25，氧原子同样为70个，从而与焦绿石的O/M同为1.75。空位按彼此尽量远离的方式放置。"
        "A位特殊准随机结构对阳离子做400次打乱，保留近邻错配更小的构型。"
        "两套结构都用MACE-MPA-0 medium做全胞弛豫，不锁立方晶格，能量按阳离子归一后再相减。"
        "20条均已得到萤石和焦绿石的弛豫能量，没有未收敛条目。"
        "为对照文献中的单萤石端，另补算(DyHoErTmLu)₂Hf₂O₇一对。这一对不进入原来的20条梯子，只在结果里单独标出。"
        "123条经验窗没有逐条铺开。同计量ΔE随δ_r的变化没有单调关系，把窗口铺满也不能把|ΔE|变成双相分类标准。",
    )
    add_para(
        doc,
        "（3）双相辞开焓，已完成。母体共9个：(YHoErYbLu)₂Hf₂O₇、(LaSmGdYLu)₂Hf₂O₇、(YLaHoYbLu)₂Hf₂O₇、(YLaSmErYb)₂Hf₂O₇、(LaSmGdHoEr)₂Hf₂O₇、(LaSmTmYbLu)₂Hf₂O₇、(SmDyHoErYb)₂Hf₂O₇、(YDyHoErTm)₂Hf₂O₇和(DyHoErTmLu)₂Hf₂O₇。"
        "这9个覆盖两根文献纤维、含镧的高尺寸无序组成、无镧的低无序对照，以及同计量下焦绿石略低的无镧组成。"
        "每个母体的A位按配位数8半径从大到小排列，做2+3和3+2两种劈法，共18种。"
        "三元碎片的焦绿石超胞缩小为12个A、12个铪、42个氧，对应萤石为24个阳离子；二元碎片仍用20个A和40个阳离子的设置。能量按阳离子比较，允许胞的大小不同。"
        "母体能量能与梯子重合的直接复用。去重后的结构为47个，18种劈法全部算完。",
    )
    sqs = ROOT / "outputs" / "a2b2o7_hafnate_sqsgen_cubic"
    add_para(
        doc,
        "（4）管线二的立方超胞，已完成结构生成，并完成(LaSmGdYLu)₂Hf₂O₇及其四块碎片的 MACE 弛豫和局域凸包。"
        "这一步仍属于课题1.1，用来核对管线一里那根文献共存纤维，不另立课题。"
        "sqsgenerator 的壳层权重为第1近邻1、第2近邻0.5、第3近邻0.25，迭代10万次。"
        "缺陷萤石取边长不小于3倍常规胞、且阳离子数能被稀土等摩尔份数整除的最小立方超胞：二元和三元为3×3×3（324个格点），五元为5×5×5。"
        "焦绿石取不小于2倍常规焦绿石胞的立方胞。氧空位在特殊准随机结构中先作为一个物种，写出结构前删去，O/M 仍为1.75。"
        "双相仍是两个独立的胞：大端只建焦绿石，小端只建缺陷萤石。2+3为(LaSm)₂Hf₂O₇加(YGdLu)₂Hf₂O₇，3+2为(LaSmGd)₂Hf₂O₇加(YLu)₂Hf₂O₇。"
        "每一侧同时保留特殊准随机结构和一组随机装饰。胞尺寸的选取依据 Wolff 等对无序萤石的检验：2×2×2不代表无序极限。图6和图7是(YLu)₂Hf₂O₇上的选胞诊断，纵轴单位是该对照所用的 kJ/mol，不是后面的 MACE 电子伏。",
    )
    add_figure(
        doc,
        sqs / "figures_wolff" / "fig2_convergence.png",
        "图6  课题1.1管线二的选胞。(YLu)₂Hf₂O₇缺陷萤石随机构型的平均能量随样本数变化，纵轴已减去5×5×5的平均值。",
        width_cm=14.6,
    )
    add_figure(
        doc,
        sqs / "figures_wolff" / "fig4_sqs_error.png",
        "图7  (YLu)₂Hf₂O₇上特殊准随机结构与随机构型的混合焓差。96格点的偏差大于324格点，缺陷萤石因此不用2×2×2。",
        width_cm=12.4,
    )
    add_para(
        doc,
        "管线二的能量模型仍是 MACE-MPA-0 medium，力收敛目标0.05 eV/Å。"
        "(LaSm)₂Hf₂O₇焦绿石做了88原子和704原子两档，特殊准随机结构都收敛，每阳离子能量都是−25.904 eV，与随机平均相差小于0.001 eV/阳离子。"
        "(YGdLu)₂Hf₂O₇缺陷萤石为324格点、删空位后108个阳离子，特殊准随机结构收敛，能量−27.411 eV/阳离子。"
        "(LaSmGd)₂Hf₂O₇焦绿石为864个阳离子，特殊准随机结构收敛，能量−27.420 eV/阳离子。"
        "(YLu)₂Hf₂O₇缺陷萤石在200步时原子力最大分量仍为0.099 eV/Å，3+2的小端用的就是这个胞。"
        "五元母体里较低的单相是焦绿石，−26.930 eV/阳离子，胞为5×2×2；同成分缺陷萤石为−26.724 eV/阳离子，胞为5×5×5。"
        "弛豫后的稀土–氧径向分布见图8。局域凸包只包含 HfO₂、五种稀土倍半氧化物、四块碎片和两个五元单相，凸包外的相没有放入，氧化学势也不扫描。",
    )
    add_figure(
        doc,
        sqs / "figures_wolff" / "dual" / "fig7_dual.png",
        "图8  课题1.1管线二。(LaSmGdYLu)₂Hf₂O₇两种劈法弛豫后的稀土–氧径向分布。橙线为特殊准随机结构，黑线为随机构型平均。",
        width_cm=15.2,
    )
    add_para(
        doc,
        "本年度未做、不记入课题1.1完成的工作有：烧结X射线衍射；气凝胶静电纺丝以及热学、力学测试；辐照老化和高温老化；第二套机器学习势的交叉检验；含钕、铕端元的半径补齐。"
        "实施方案中的缺陷形成能、迁移能垒和非晶化评估也未开展。"
        "立方超胞没有铺到252条，也没有铺到管线一的其余母体。"
        "含镱组成的焓保留在管线一的表内。小端为Yb–Lu或Er–Yb时，萤石能量约−24.3 eV/阳离子，不含镱的同类二元萤石约−25.6至−25.7 eV/阳离子，相差约1.3 eV/阳离子。"
        "该偏差与项目内萤石高熵氧化物计算中镱的焓偏差方向一致，因此含镱焓不作为定量排序依据。",
    )

    add_heading_line(doc, "三、取得的阶段性成果")
    add_para(
        doc,
        "（1）已归档三类计算表和对应结构：等摩尔五元描述符252条，同计量萤石对焦绿石的焓比较21对（其中20对属于尺寸无序梯子，1对为文献单萤石补算），双相辞开焓9个母体、18种劈法、47个去重结构。"
        "图1至图9与表1至表3即课题1.1本年度可直接引用的阶段结果。这些结果供子课题1.2选取对照组成，不代替样品测试。",
    )
    add_para(
        doc,
        "（2）同计量焓以无序萤石占优，分布见图3，全部数值见表1。"
        "20条梯子中18条萤石更低，中位ΔE为−135 meV/阳离子，范围为−254至+22 meV/阳离子。"
        "焦绿石略低的只有两条。(SmDyHoErYb)₂Hf₂O₇为+11 meV/阳离子，无镧，δ_r=3.10%，不在经验窗内。"
        "(LaSmTmYbLu)₂Hf₂O₇为+22 meV/阳离子，是全表尺寸无序最大的一条，位于窗内。"
        "绝对值不超过50 meV/阳离子的还有(LaSmGdHoEr)₂Hf₂O₇（−22）和(YLaHoYbLu)₂Hf₂O₇（−48），近简并同时出现在窗内和窗外。"
        "ΔE与δ_r的Spearman相关为0.21，与r的相关为0.06。经验窗内中位为−95 meV/阳离子，窗外为−152 meV/阳离子，两边的中位都落在萤石一侧。"
        "因此半径比和尺寸无序都没有把本池分成“焦绿石更低”和“萤石更低”两堆。",
    )
    add_figure(
        doc,
        fig / "fig_hafnate_ladder.png",
        "图3  同计量焓差随A位尺寸无序的变化。纵轴正值表示焦绿石更低。青色为经验窗外，橙色为窗内，菱形为梯子外补算的文献单萤石。",
        width_cm=14.2,
    )
    add_para(
        doc,
        "表1  同计量焓差（meV/阳离子）。按δ_r升序；末行为梯子外补算。正值表示焦绿石更低。",
        size=10.5,
        bold=True,
        center=True,
        first=False,
        space_before=8,
    )
    add_table(
        doc,
        ["组成", "r", "δ_r / %", "经验窗", "ΔE", "更低相"],
        ladder_rows,
    )
    add_para(
        doc,
        "两根文献纤维在图3上的位置，说明“同一化学式换格子”对不上烧结相的分工。"
        "(YHoErYbLu)₂Hf₂O₇萤石低54 meV/阳离子，与文献单萤石的记录同向。"
        "(LaSmGdYLu)₂Hf₂O₇萤石低195 meV/阳离子，比单萤石纤维离简并更远，不能用同计量近简并去解释焦绿石与萤石共存。"
        "补算的(DyHoErTmLu)₂Hf₂O₇萤石低211 meV/阳离子，落在低尺寸无序、无镧的区域，与文献单萤石的记录同向。"
        "同计量这一层能够支持的说法是：在现行势和这20条梯子上，本池多数五元的无序萤石更低。它不能指出哪一条会在烧结后分成两相。",
    )
    add_para(
        doc,
        "（3）按半径劈开之后，低无序组成仍然倾向单相。18种劈法里只有2种混合物低于单相，两种劈法的对比见图4，每条母体较正的一条见图5，数值见表2。"
        "(SmDyHoErYb)₂Hf₂O₇的3+2为+34 meV/阳离子，大端Sm–Dy–Ho、小端Er–Yb。"
        "(YLaHoYbLu)₂Hf₂O₇的3+2为+24 meV/阳离子，大端Y–La–Ho、小端Yb–Lu。"
        "这两条与特殊准随机取样以及24阳离子胞对40阳离子胞的有限尺寸起伏同量级，本阶段不列为实验双相名单。"
        "其余7条母体的最佳值都为负。低尺寸无序对照最负：(YDyHoErTm)₂Hf₂O₇的2+3为−346 meV/阳离子，(DyHoErTmLu)₂Hf₂O₇的2+3为−252 meV/阳离子，(YHoErYbLu)₂Hf₂O₇的3+2为−153 meV/阳离子。"
        "含镧组成里，(LaSmGdHoEr)₂Hf₂O₇、 (LaSmTmYbLu)₂Hf₂O₇和(LaSmGdYLu)₂Hf₂O₇的最佳值分别为−20、−23和−25 meV/阳离子，(YLaSmErYb)₂Hf₂O₇为−70 meV/阳离子。"
        "文献记为焦绿石加萤石的(LaSmGdYLu)₂Hf₂O₇，在0 K辞开焓上仍偏向单相萤石。",
    )
    add_figure(
        doc,
        fig / "fig_hafnate_dual.png",
        "图4  九个母体两种半径劈法的辞开焓。横轴为零表示混合物与单相持平；正值表示大端焦绿石加小端萤石的混合物更低。",
        width_cm=15.2,
    )
    add_figure(
        doc,
        fig / "fig_hafnate_dual_best.png",
        "图5  每个母体两种劈法中辞开焓较高的一条。绿色两条为弱正，其余为单相更低。",
        width_cm=15.2,
    )
    add_para(
        doc,
        "表2  各母体最佳辞开焓（meV/阳离子）。正值表示混合物焓更低。",
        size=10.5,
        bold=True,
        center=True,
        first=False,
        space_before=8,
    )
    add_table(
        doc,
        ["总成分", "角色", "劈法", "大端焦绿石", "小端萤石", "ΔE_PF"],
        dual_rows,
        font_size=9,
    )
    add_para(
        doc,
        "（4）含镱小端会把辞开焓往负的方向压。"
        "Yb–Lu和Er–Yb的萤石能量约−24.3 eV/阳离子，不含镱的Tm–Lu、Er–Tm约−25.6至−25.7 eV/阳离子，含镱小端每阳离子高出约1.3 eV。"
        "小端被抬高后，混合物能量偏高，ΔE_PF被压低。两条弱正的小端都含镱，正值可能被低估。"
        "不含镱小端的低无序对照不受这一项影响：(YDyHoErTm)₂Hf₂O₇为−346 meV/阳离子，(DyHoErTmLu)₂Hf₂O₇为−252 meV/阳离子，仍然是单相更低。"
        "含镱条目保留在图4和图5中作对照，不参与定量名次。",
    )
    add_para(
        doc,
        "（5）管线二把同一根共存纤维放到立方超胞上，结果见图9和表3。"
        "在这组局域凸包里，单相焦绿石高度为0，单相缺陷萤石高出206 meV/阳离子，2+3高出121 meV/阳离子，3+2高出30 meV/阳离子。"
        "四条的分解都回到单相焦绿石。2+3的随机平均是+87 meV/阳离子，与特殊准随机结构相差约34 meV/阳离子，装饰起伏和劈分高度是同一量级。"
        "3+2的随机平均是+36 meV/阳离子，与特殊准随机结构接近，但小端(YLu)₂Hf₂O₇没有收到0.05 eV/Å，+30不能当作终值。"
        "和管线一对照时只取方向：管线一里这根纤维的最佳辞开是−25 meV/阳离子，含义是混合物略高于单相萤石；管线二里两种劈分都高于单相焦绿石。"
        "胞的大小和焓差正号不同，不把−25改写成+121。两条管线一起能写的是，这根文献共存纤维上，半径劈分没有低于该计算里更稳的单相。",
    )
    add_figure(
        doc,
        sqs / "mace_supply" / "report_figs" / "gclp_ehull_cation.png",
        "图9  课题1.1管线二。(LaSmGdYLu)₂Hf₂O₇在本套 MACE 结构上的局域凸包高度。0为单相焦绿石。3+2的小端尚未收敛到0.05 eV/Å。",
        width_cm=14.8,
    )
    add_para(
        doc,
        "表3  课题1.1管线二，(LaSmGdYLu)₂Hf₂O₇相对局域凸包的高度（meV/阳离子）。正值表示高于单相焦绿石。",
        size=10.5,
        bold=True,
        center=True,
        first=False,
        space_before=8,
    )
    add_table(
        doc,
        ["结构", "装饰", "相对单相焦绿石"],
        [
            ["单相焦绿石 5×2×2", "SQS", "0"],
            ["单相缺陷萤石 5×5×5", "SQS", "+206"],
            ["2+3：La–Sm 焦绿石 + Y–Gd–Lu 萤石", "SQS", "+121"],
            ["2+3，同上", "随机平均", "+87"],
            ["3+2：La–Sm–Gd 焦绿石 + Y–Lu 萤石", "SQS，小端未收敛", "+30"],
            ["3+2，同上", "随机平均", "+36"],
        ],
    )
    add_para(
        doc,
        "课题1.1本年度的结论限于0 K焓，两条管线合在一起，可供后续制备使用的边界如下。"
        "第一，管线一的十元池里，同计量优势相是无序萤石，20条中有18条，中位差距约0.13 eV/阳离子。"
        "第二，经验窗盖住了123/252条，窗内全部含镧，窗内与窗外的中位焓差都是萤石更低，窗口本身分不开双相。"
        "第三，管线一按半径拆开后，小端不含镱的低无序对照仍明显偏向单相：(YDyHoErTm)₂Hf₂O₇为−346 meV/阳离子，(DyHoErTmLu)₂Hf₂O₇为−252 meV/阳离子。"
        "第四，文献共存纤维(LaSmGdYLu)₂Hf₂O₇在管线一里偏向单相萤石，在管线二的局域凸包上单相焦绿石最低、两种劈分都更高。方向都是劈分没有成为更低的相，数值不跨表改写。"
        "计算没有包含振动熵和烧结动力学，本组本年度也没有新的衍射数据，因此不改写文献已经给出的相赋值。"
        "子课题1.2若选取对照组成，优先用低无序单萤石纤维核对单相，把管线一的两条弱正和管线二尚未收敛的3+2只作为边界观察，不按123条经验窗整盒投样。",
    )
    return doc



def main() -> None:
    fig = ROOT / "docs" / "paper" / "figures" / "hafnate"
    missing = [name for name in (
        "fig_hafnate_flow.png",
        "fig_hafnate_descriptor.png",
        "fig_hafnate_ladder.png",
        "fig_hafnate_dual.png",
        "fig_hafnate_dual_best.png",
    ) if not (fig / name).exists()]
    if missing:
        raise SystemExit("missing figures: " + ", ".join(missing))
    doc = build(fig)
    for path in OUTS:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            doc.save(path)
            print(path)
        except PermissionError:
            alt = path.with_name(path.stem + "_new" + path.suffix)
            doc.save(alt)
            print(alt)


if __name__ == "__main__":
    main()
