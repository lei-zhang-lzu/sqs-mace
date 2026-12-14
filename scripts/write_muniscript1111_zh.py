"""Chinese version of docs/paper/muniscript1111.docx. Facts and numbers follow the source."""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_LINE_SPACING
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "paper" / "muniscript1111_中文.docx"

NAVY = RGBColor(0x1B, 0x3A, 0x4B)
INK = RGBColor(0x1C, 0x1C, 0x1C)


def set_run(run, size=12, bold=False, color=INK, italic=False):
    run.bold = bold
    run.italic = italic
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = "Times New Roman"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")


def add_para(doc, text, *, size=12, bold=False, center=False, space_before=0, space_after=8, first_line=True):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(space_before)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    if center:
        p.alignment = 1
    elif first_line:
        p.paragraph_format.first_line_indent = Cm(0.74)
    run = p.add_run(text)
    set_run(run, size=size, bold=bold)
    return p


def add_heading_line(doc, text, size=14):
    return add_para(doc, text, size=size, bold=True, first_line=False, space_before=12, space_after=6)


def main() -> None:
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Cm(2.54)
    section.bottom_margin = Cm(2.54)
    section.left_margin = Cm(2.54)
    section.right_margin = Cm(2.54)
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    add_para(
        doc,
        "计算引导设计具有超低热导率与极端温度柔性的高熵氧化物纳米纤维气凝胶",
        size=16,
        bold=True,
        center=True,
        first_line=False,
        space_after=10,
    )
    add_para(
        doc,
        "Xiaoke Jiang, Lei Zhang, Qiangqiang Zhang*, Guoqing Wei, Huoliang Gu, Wang Long, Bing Xiao, Jiaqi Dong, Hengzhong Fan*, Yongsheng Zhang*",
        size=12,
        center=True,
        first_line=False,
        space_after=10,
    )
    for line in (
        "X. K. Jiang, H. Z. Fan, Y. S. Zhang",
        "中国科学院兰州化学物理研究所，固体润滑国家重点实验室，兰州 730000",
        "电子邮箱：hzhfan@licp.cas.cn，zhysh@licp.cas.cn",
        "X. K. Jiang, H. Z. Fan, Y. S. Zhang",
        "中国科学院大学，材料科学与光电工程中心，北京 100049",
        "B. X., L. W.",
        "西安交通大学电气工程学院，电工材料电气绝缘全国重点实验室，陕西西安 710049",
        "Lei Zhang",
        "兰州大学土木工程与力学学院，兰州 730000",
        "电子邮箱：zhanglei2025@lzu.edu.cn",
        "Qiangqiang Zhang",
        "兰州大学，西部灾害与环境力学教育部重点实验室，兰州 730000",
        "兰州大学土木工程与力学学院，兰州 730000；电子邮箱：zhangqq@lzu.edu.cn",
        "Huoliang Gu",
        "兰州大学，稀有同位素前沿科学中心，教育部，兰州 730000",
        "兰州大学核科学与技术学院，兰州 730000",
        "电子邮箱：guhuoliang@lzu.edu.cn",
        "Jiaqi Dong",
        "兰州大学人工智能学院，兰州 730000",
        "电子邮箱：dongjiaqi@lzu.edu.cn",
    ):
        add_para(doc, line, size=10.5, center=True, first_line=False, space_after=2)

    add_heading_line(doc, "摘要")
    add_para(
        doc,
        "设计用于高温隔热的陶瓷纳米纤维气凝胶，关键困难在于找到既能形成目标相、又能阻碍晶格热输运的氧化物成分。本文用神经网络辅助的能量筛选确定缺陷萤石候选，再按阳离子质量无序对保留成分排序。五个等摩尔 ZHCYRE 成分（ZHCY = ZrHfCeY，RE = Yb、Er、Dy、Gd 或 Sm）经静电纺丝和煅烧制备，得到四种单相缺陷萤石气凝胶。排序第一的 ZHCYYb 在空气中的室温有效热导率最低，为 26.9 mW m⁻¹ K⁻¹；1000 °C 时其有效热导率达到 86.4 mW m⁻¹ K⁻¹。在名义氧缺位相同的四种气凝胶中，ZHCYYb 的缺陷相关电子顺磁共振信号最强。这一观测与计算得到的空位形成能一起表明，局域氧缺陷是萤石纤维中声子散射的又一来源。室温下，ZHCYYb 可从 98% 压缩应变恢复，并在 50% 应变下承受 1000 次压缩循环。在 −196 °C 以及约 1300 °C 火焰加热下，压缩后仍可恢复。在 1400 °C 保温 40 min 后，ZHCYYb 大体保持尺寸，压缩后亦可恢复。这些结果表明，由阳离子质量无序引导的成分选择，以及通过工艺调节局域氧缺陷，是设计超低热导率陶瓷气凝胶的两条互补途径。",
    )
    add_para(
        doc,
        "关键词：计算引导；高熵氧化物；纳米纤维气凝胶；质量无序；氧缺陷；隔热",
        first_line=False,
    )

    add_heading_line(doc, "引言")
    add_para(
        doc,
        "陶瓷气凝胶兼具低密度和低热导率，适用于航空航天热防护以及能源系统中的高温隔热[1–5]。多孔架构限制热量沿固体骨架传递[6–11]。纤维内部的界面和晶界进一步阻碍振动能量传递[12]。晶格缺陷为声子散射提供额外位点[13–15]。",
    )
    add_para(
        doc,
        "高温下，晶粒长大和纤维粗化会损害陶瓷气凝胶的力学响应[16]。高熵氧化物为调节相形成和局域成键提供了宽的成分空间[17–21]。其多阳离子晶格是获得热稳定性和低热导率的一条途径[22–31]。Wang 等把一种多阳离子烧绿石气凝胶的热–力学稳定性与晶格畸变和晶粒细化联系起来[15]。Deng 等用静电纺丝制备了高熵萤石氧化物纤维膜；该膜在 1400 °C 热处理 3 min 后仍保持柔性和强度[32]。",
    )
    add_para(
        doc,
        "核心问题是找出既能形成目标相、又能阻碍晶格热输运的氧化物成分。机器学习原子间势使大范围氧化物成分空间上的能量筛选成为可能[33]。在相能量有利的成分中，阳离子质量无序可以用来优先挑选质量涨落散射潜力更大的候选。局域氧缺陷也会通过改变局域成键环境扰动晶格振动[34–37]。",
    )
    add_para(
        doc,
        "本文用神经网络原子间势筛选等摩尔五阳离子氧化物，以形成缺陷萤石。随后按阳离子质量无序对保留成分排序。选出的五个成分经静电纺丝和煅烧，得到四种单相缺陷萤石气凝胶。含 Yb 的成分在阳离子质量无序中排第一。其气凝胶在四种单相样品中室温有效热导率最低，缺陷相关电子顺磁共振信号也最强。含 Yb 气凝胶在 1000 °C 的有效热导率为 86.4 mW m⁻¹ K⁻¹，并在深冷和火焰加热条件下压缩后均可恢复。1400 °C 保持 40 min 后，气凝胶大体保持尺寸，随后压缩亦可恢复。",
    )

    add_heading_line(doc, "2. 结果与讨论")
    add_heading_line(doc, "2.1. 计算引导的成分设计", size=12)
    add_para(
        doc,
        "图 1a 给出成分筛选和候选选取的流程。十一元池给出 462 个等摩尔五阳离子成分。其中 205 个含 Ce 成分具有完整能量描述符，进入筛选。我们把电荷补偿缺陷萤石模型的混合焓和阳离子局域能量无序合成筛选距离 ρ_C[33]。Gild 等通过放电等离子烧结及随后退火得到单相萤石 ZrHfCeYGd[38]。我们用该成分把筛选边界标定在 ρ_C = 1（图 1b）。判据 ρ_C ≤ 1 保留 129 个候选。计算步骤见支持信息。",
    )
    add_para(
        doc,
        "图 1c 用离子半径无序（Γ_r）和阳离子质量无序（Γ_M）标出保留成分。半径描述符由八配位 Shannon 离子半径计算[39]。这两个描述符用于 Ward 聚类（图 1c）。我们按阳离子质量无序对候选排序（图 1d），以优先考虑质量反差更大、从而更有利于声子散射的成分[40]。ZrHfCeYYb 排第一，其后为 ZrHfCeYEr、ZrHfCeYHo 和 ZrHfCeYDy。Gd 参照排第六，ZrHfCeYSm 也进入前十。",
    )
    add_para(
        doc,
        "质量无序最高的十个成分中，五个被选来制备。它们属于 ZrHfCeYRE 系列（RE = Sm、Gd、Dy、Er 或 Yb），在图 1d 中以绿色标出。",
    )

    add_heading_line(doc, "2.2. 高熵氧化物气凝胶的制备与结构表征", size=12)
    add_para(
        doc,
        "五个选定成分由含金属前驱体与聚环氧乙烷的静电纺丝制备[41]。随后煅烧把前驱体纤维转变为氧化物纳米纤维（图 2a）。X 射线衍射（XRD）确认四种单相缺陷萤石气凝胶，记为 ZHCYSm、ZHCYDy、ZHCYEr 和 ZHCYYb（图 2b）。含 Gd 的边界参照在同一制备路线后出现次相衍射（图 S1）。",
    )
    add_para(
        doc,
        "放大的 (111) 衍射随稀土离子半径减小向高角度移动（图 2b）。Rietveld 精修给出相应减小的晶格参数（图 S2 和表 S1）[43]。X 射线光电子能谱（XPS）全谱确认每个样品中存在五种名义阳离子（图 2c）。拉曼光谱与无序萤石晶格一致（图 2d）。",
    )
    add_para(
        doc,
        "调节静电纺丝条件得到平面纤维膜和三维气凝胶。气凝胶可被切割并折叠成不同形状（图 2e）。一块块体可以放在花瓣上（图 2f）。截面扫描电子显微镜（SEM）显示波浪状层状架构（图 2g、h），与已报道的可压缩陶瓷海绵相似[44]。更高倍数图像分辨出网络中的纤维接触（图 2i 和图 S3）。单层纤维可以从气凝胶上揭下，并且光学透明（图 S4）。代表性 ZHCYYb 纤维的元素分布显示，Zr、Hf、Ce、Y 和 Yb 分布在整个测绘区域（图 2j）。",
    )

    add_heading_line(doc, "2.3. 静态晶格畸变与局域原子动力学", size=12)
    add_para(
        doc,
        "原子分辨成像用于考察 ZHCYYb 相对平均萤石结构的局域偏离。沿 [−100] 带轴的高角环形暗场扫描透射电子显微镜（HAADF-STEM）给出 (020) 晶面间距 2.621 Å（图 3a 和图 S5）。相应傅里叶变换显示出已指标化的 (020)、(002) 和 (022) 反射。原子分辨能量色散 X 射线谱（EDS）显示，相邻阳离子列之间的元素信号强度存在差异[45]（图 3b）。环形明场 STEM（ABF-STEM）及相应逆傅里叶变换分辨出氧列的局部位移[46]（图 3c、d）。",
    )
    add_para(
        doc,
        "几何相位分析显示成像区域内应变场不均匀[47]（图 3e）。由分辨出的原子列位置提取的投影金属–氧–金属角平均为 168.6°[46]（图 3f、g）。对拟合原子列位置的分析给出，相对参考晶格的平均位移为 3.05 ± 1.82 pm[49]（图 3h）。",
    )
    add_para(
        doc,
        "ZHCYSm 的 (111) 反射比 ZHCYYb 更宽（图 3i）。Williamson–Hall 分析表明，静态微应变从 Sm 到 Yb 减小，与离子半径无序的变化趋势一致（图 3l 和图 S6）[50]。在 300 K 的从头算分子动力学模拟中，ZHCYYb 的时间平均均方根原子位移最大（图 3j、k）。因此，它同时具有最大的模拟原子位移和最低的衍射微应变。ZHCYYb 在 1600 °C 热处理 2 h 后仍保持缺陷萤石相，XRD 未检测到次相反射（图 S7）。",
    )

    add_heading_line(doc, "2.4. 局域氧缺陷化学", size=12)
    add_para(
        doc,
        "为考察稀土取代如何影响局域氧缺陷化学，我们比较了四种名义电荷补偿氧缺位相同（δ = 0.20）的单相成分。用密度泛函理论计算了若干局域构型的氧空位形成能（图 4a）。所取样的 ZHCYYb 构型，其计算氧空位形成能低于所取样的 ZHCYSm 构型（图 4b）。",
    )
    add_para(
        doc,
        "四种气凝胶都在 g = 2.003 附近出现缺陷相关电子顺磁共振（EPR）信号（图 4c）。信号强度按 ZHCYSm < ZHCYDy < ZHCYEr < ZHCYYb 增大。Ce 3d 谱包含归属于 Ce³⁺ 和 Ce⁴⁺ 的分量（图 4d）[R1]。O 1s 谱显示，晶格氧和更高结合能的表面氧物种贡献随成分变化（图 4e）。",
    )
    add_para(
        doc,
        "ZHCYYb 的 Rietveld 精修给出 R_wp = 5.39%，χ² = 2.92（图 4f）。沿 [110] 的 ABF-STEM 分辨出氧亚晶格（图 4g、h）。线轮廓和强度图显示，成像区域内氧列之间的衬度存在变化（图 4i、j）。EPR 测量和空位形成能共同表明，在相同名义氧缺位下，氧缺陷化学随成分变化。",
    )

    add_heading_line(doc, "2.5. 纤维气凝胶的力学响应", size=12)
    add_para(
        doc,
        "室温下，ZHCYYb 可从 98% 压缩应变恢复（图 5a）。在约 1300 °C 火焰加热下以及 −196 °C 液氮中，压缩后也可恢复（图 5b–d 和图 S8）。在 50% 应变下，加卸载曲线在 1000 次循环中保持相近（图 5e）。1400 °C 热处理 40 min 后，气凝胶大体保持尺寸，并在随后的压缩试验中卸载后恢复（图 S9）。",
    )
    add_para(
        doc,
        "截面 SEM 显示气凝胶中存在波浪层和弯曲纤维段（图 S11）。0%、20% 和 50% 压缩应变下的有限元模拟显示纤维逐步弯曲、层逐步压实（图 5f）。随着压缩增加，应力出现在弯曲段和纤维接触处周围。压缩与恢复过程另在支持信息中给出。",
    )
    add_para(
        doc,
        "拉伸应力在约 21% 应变时达到 12.9 kPa，样品延伸至 113.1% 应变时破坏（图 5g）。气凝胶在 98% 弯曲应变下未见明显断裂（图 5h）。在 80% 弯曲应变下，500 次循环中峰值应力变化小于 7%（图 5i）。浸入液氮后以及火焰加热过程中，气凝胶仍保持弯曲柔性（图 S13 和图 S14）。",
    )

    add_heading_line(doc, "2.6. 隔热与高温防护", size=12)
    add_para(
        doc,
        "四种单相气凝胶中，ZHCYYb 在两种环境下的室温有效热导率都最低：空气中为 26.9 mW m⁻¹ K⁻¹，真空下为 15.3 mW m⁻¹ K⁻¹（图 6a、b）。其有效热导率在 1000 °C 达到 86.4 mW m⁻¹ K⁻¹（图 6c）。图 6d 把 ZHCYYb 的室温热导率和所报道的高温表现与代表性陶瓷气凝胶比较（表 S2）[53–60]。ZHCYYb 的 1400 °C 数据点对应 40 min 热处理（图 S9）。",
    )
    add_para(
        doc,
        "在气凝胶尺度上，多孔网络限制固体传导；真空下测得的有效热导率更低，表明气相传热有贡献（图 6a、b、e）。在萤石纤维内部，阳离子质量涨落可以散射声子[34,40]。氧空位还可通过缺失的氧质量以及原子间相互作用的改变提供额外散射，稳定氧化锆中已有这一描述[R2]。四种气凝胶中，ZHCYYb 的有效热导率最低，阳离子质量无序最高。它的缺陷相关 EPR 信号也最强；所取样的含 Yb 构型，其计算氧空位形成能低于含 Sm 构型。这些观测表明，阳离子质量无序和局域氧缺陷化学是萤石纤维内声子介导热输运中的互补因素。",
    )
    add_para(
        doc,
        "我们在两种构型下用直接火焰暴露评价了 ZHCYYb 气凝胶的热屏蔽性能。持续乙炔焰加热下，背面最高温度在 2、5 和 15 min 后分别为 194.9、198.1 和 202.6 °C（图 S15 和图 S16）。图 6f 示意一种用于火箭内壁热防护的气凝胶衬层。在半圆柱金属壳的乙炔焰试验中，红外热像给出有 ZHCYYb 衬层时壁温为 44.2 °C，无衬层时为 402.3 °C（图 6g）。",
    )

    add_heading_line(doc, "3. 结论")
    add_para(
        doc,
        "综上，我们建立了一套计算引导策略，用于为隔热纳米纤维气凝胶选择高熵氧化物成分。由排序第一的含 Yb 成分制成的气凝胶，在 1000 °C 的有效热导率为 86.4 mW m⁻¹ K⁻¹。它在 1400 °C 热处理 40 min 后压缩仍可恢复。在名义氧缺位相同的四种单相气凝胶中，ZHCYYb 的缺陷相关 EPR 响应最强。计算的空位形成能进一步表明，稀土取代改变局域缺陷能量。结果把阳离子质量无序和局域氧缺陷化学作为互补的设计变量。后续设计可以用质量无序选择成分，再在固定阳离子成分下通过工艺调节局域氧缺陷。把这两步结合起来，是在氧化物气凝胶中增强声子散射、降低热导率的一条途径。",
    )

    add_heading_line(doc, "4. 实验方法")
    add_para(
        doc,
        "原料：八水合氧氯化锆（ZrOCl₂·8H₂O，99%，麦克林），八水合氧氯化铪（HfOCl₂·8H₂O，99%，阿拉丁），七水合三氯化铈（CeCl₃·7H₂O，99%，阿拉丁），六水合三氯化钇（YCl₃·6H₂O，99%，阿拉丁），六水合三氯化钐（SmCl₃·6H₂O，99%，阿拉丁），六水合氯化钆（GdCl₃·6H₂O，99%，阿拉丁），六水合三氯化镝（DyCl₃·6H₂O，99%，阿拉丁），六水合三氯化铒（ErCl₃·6H₂O，99%，阿拉丁），六水合氯化镱（YbCl₃·6H₂O，99%，阿拉丁），乙酰丙酮（CH₃COCH₂COCH₃，99%，阿拉丁），三乙醇胺／三乙胺？（原文写作 “Triethanolamine Triethylamine?”，分子式 N(CH₂CH₃)₃，99%，阿拉丁），甲醇（CH₃OH，99%，阿拉丁），丙酮（CH₃COCH₃，99%，阿拉丁），聚环氧乙烷（PEO，M_w = 1,000,000，阿拉丁）。所有化学品均为分析纯，未经进一步提纯直接使用。",
    )
    add_para(
        doc,
        "高熵氧化物气凝胶的合成：制备过程按我们先前的工作进行[61]。高熵陶瓷纳米纤维气凝胶通过静电纺丝制备。纺丝液由高熵陶瓷前驱体和 PEO 溶于甲醇得到，前驱体与甲醇的质量比固定为 1:1.2，PEO 占溶胶总质量的 0.1%。纺丝时，施加电压、供液速率和接收距离分别设为 12 kV、0.2 mm/min 和 25 cm。新鲜纳米纤维气凝胶以 1 °C/min 升温至 1000 °C 并保温 60 min，得到高熵 (ZrHfCeYRE)O₂₋δ（RE = Sm、Gd、Dy、Er、Yb）气凝胶，分别命名为 ZHCYSm、ZHCYDy、ZHCYEr 和 ZHCYYb。",
    )
    add_para(
        doc,
        "表征与测试：物相用 X 射线衍射仪（XRD，EMPYREAN）分析。晶体结构用拉曼光谱（RAMAN，LabRAM HR Evolution）确认。氧空位用电子顺磁共振谱（EPR，Bruker EMXplus-6/1）识别。用 X 射线光电子能谱（XPS，Thermo Scientific K-Alpha）分析样品表面元素价态。纤维气凝胶的形貌和元素分布用配备能谱仪的扫描电子显微镜表征（SEM-EDS，ThermoFisher Scientific）。高熵陶瓷纤维气凝胶的氧空位、晶界密度和晶格畸变用双球差校正扫描透射电子显微镜直观表征（STEM，ThermoFisher Scientific，Spectra 300）；测试样品的薄区由聚焦离子束制备。压缩性能用万能试验机评价（Shimadzu EZ-SX，日本）。不同温度下的热导率用热导率仪测量（Hot Disk-hotdisk2500s，瑞典）。样品红外图像用红外相机记录（FLIR T540，美国），成像温度范围为 25 至 1500 °C。",
    )
    add_para(
        doc,
        "计算方法：用密度泛函理论（DFT）计算 (ZrHfCeYRE)O₂₋δ（RE = Sm、Gd、Dy、Er、Yb）成分的氧空位（V_O）形成能。对每个成分构建五到六个特殊准随机结构（SQS）模型以模拟随机阳离子分布，并对其结构和总能量做完全优化。然后选取能量最低的 SQS 模型生成含空位构型。每个成分构建 16 个各含一个氧空位的 SQS 模型并做结构优化，V_O 形成能由含缺陷模型与完整模型的总能量差得到。对每个成分，选取一个总能量接近全部已构建 SQS 平均能量的模型，在 300 K 进行 1 ps 的从头算分子动力学（AIMD）。按时间和空间位置提取元素分辨的均方位移（MSD），由此得到均方根原子位移（RMSAD）。",
    )

    add_heading_line(doc, "支持信息")
    add_para(doc, "支持信息可从 Wiley Online Library 或通讯作者处获得。", first_line=False)

    add_heading_line(doc, "致谢")
    add_para(doc, "本研究得到……的资助。（原文此处为省略号。）", first_line=False)

    add_heading_line(doc, "图注")
    add_para(
        doc,
        "图 1. 高熵氧化物纳米纤维气凝胶的计算引导成分设计。(a) 机器学习辅助的成分筛选、无序作图和候选选取流程示意。(b) 电荷补偿缺陷萤石结构的混合焓（横轴）和阳离子局域能量无序（纵轴）。金色 ρ_C = 1 等值线经过文献报道的 ZrHfCeYGd 参照（星号）。等值线上及以内的 129 个成分被保留。灰色点的 ρ_C > 1。(c) 保留集合的无量纲离子半径无序 Γ_r 对阳离子质量无序 Γ_M；颜色标出 Ward 簇。(d) Γ_M 最高的十个成分。绿色条为选来制备的五个成分。",
        first_line=False,
    )
    add_para(
        doc,
        "图 2. 高熵氧化物纳米纤维气凝胶的制备与结构表征。(a) 制备气凝胶所用静电纺丝和煅烧过程示意。(b) XRD 图谱及 (111) 反射的放大图。(c) XPS 全谱。(d) 拉曼光谱。(e) 气凝胶被切割并折叠成不同形状的照片。(f) 置于花瓣上的气凝胶块体。(g、h) 波浪状层状纤维网络的截面 SEM 照片。(i) 显示纤维接触的高倍 SEM 图像。(j) ZHCYYb 纳米纤维的 SEM 图像以及 Zr、Hf、Ce、Y 和 Yb 的元素分布。",
        first_line=False,
    )
    add_para(
        doc,
        "图 3. 高熵氧化物纤维中的原子尺度晶格畸变和局域原子动力学。(a) ZHCYYb 沿 [−100] 带轴的 HAADF-STEM 图像，插图为相应 FFT 花样和晶体结构模型。(b) 显示阳离子分布的原子分辨 EDS 图。(c) 显示氧列的 ABF-STEM 图像。(d) 所选区域的伪彩色表示。(e) 同一区域的 GPA 应变图。(f) 叠加在精修原子位置上的投影金属–氧–金属角。(g) 投影角的分布。(h) 相对拟合参考晶格的原子列位移图。(i) ZHCYSm 与 ZHCYYb 的 (111) 衍射峰半高宽比较。(j) 四种成分 AIMD 计算的均方根原子位移（RMSAD）随模拟时间的变化。(k) 四种成分的时间平均 RMSAD。(l) Williamson–Hall 微应变和离子半径无序。",
        first_line=False,
    )
    add_para(
        doc,
        "图 4. (ZrHfCeYRE)O₂₋δ（RE = Sm、Dy、Er、Yb）高熵氧化物气凝胶中的氧空位能量和局域氧环境。(a) 四种成分在多个 SQS 构型上 DFT 计算氧空位形成能的分布。(b) ZHCYSm 与 ZHCYYb 氧空位形成能的比较，插图为相应弛豫晶体结构。(c) 四种成分的室温 EPR 谱。(d) Ce 3d 和 (e) O 1s XPS 谱。(f) ZHCYYb 的 XRD 图谱 Rietveld 精修。(g、h) 沿 [110] 的原子分辨 ABF-STEM 图像及其反衬度对应图。(i) 线强度轮廓和 (j) 由 (h) 中标记区域提取的三维强度图。",
        first_line=False,
    )
    add_para(
        doc,
        "图 5. ZHCYYb 气凝胶的力学响应。(a–c) 分别为室温、约 1300 °C 火焰加热和 −196 °C 下的压缩应力–应变曲线。(d) 气凝胶在 1300 °C 丁烷火焰下被压缩至 50% 和 90% 应变的照片。(e) 50% 应变下 1000 次循环的压缩曲线。(f) 0%、20% 和 50% 压缩应变下纤维网络变形和 von Mises 应力分布的有限元模拟。(g) 拉伸应力–应变曲线。(h) 不同应变下的弯曲应力–应变曲线。(i) 80% 应变下 500 次循环的弯曲曲线。",
        first_line=False,
    )
    add_para(
        doc,
        "图 6. 高熵氧化物气凝胶的热输运和高温防护。(a、b) 四种单相气凝胶分别在空气和真空中的室温有效热导率。(c) ZHCYYb 气凝胶从室温到 1000 °C 的有效热导率。(d) ZHCYYb 与代表性陶瓷气凝胶的热导率及所报道高温限度的比较。ZHCYYb 的 1400 °C 数据点对应 40 min 热处理。(e) 多孔纤维网络中的传热路径以及萤石纤维内声子散射的示意。(f) 用于火箭内壁热防护的气凝胶衬层示意。(g) 乙炔焰加热下，有（左）和无（右）ZHCYYb 气凝胶衬层的半圆柱金属壳红外热像。标出的壁温分别为 44.2 和 402.3 °C。",
        first_line=False,
    )

    add_heading_line(doc, "参考文献")
    add_para(
        doc,
        "参考文献保持原稿的英文著录，不译作者、刊名和页码。原文 [R1]、[R2] 的题名分别为：二氧化铈还原的 XPS 研究；陶瓷中氧空位对声子的散射。",
        first_line=False,
    )
    refs = [
        "[1] R. Sun, Y. Liu, F. Liu, Renewable and Sustainable Energy Reviews 2026, 233, 116865.",
        "[2] Md. S. Mohtasim, B. K. Das, Renewable and Sustainable Energy Reviews 2025, 218, 115779.",
        "[3] M. Li, J. Yuan, K. Wang, J. Zhang, H. Niu, L. Tan, Z. Miao, X. Han, Energy Storage Materials 2025, 77, 104163.",
        "[4] L. Zhang, X. Liu, Y. Yuan, B. Heidarshenas, M. Afrand, Renewable and Sustainable Energy Reviews 2026, 232, 116781.",
        "[5] C. Dang, W. Wu, Z. Liu, C. Zhang, D. Lu, L. Su, H. Wang, Extreme Materials 2026, 100031.",
        "[6] S. Zeng, Z. F. Wang, Y. Ma, H. Liu, Z. Xia, Z. Quan, Y. Wang, W. Qian, Construction and Building Materials 2025, 463, 140175.",
        "[7] Y. Zhao, X. Sun, R. Guo, H. Liu, X. Zhao, M. Huo, J. Ren, W. Fu, X. Li, Ceramics International 2025, 51, 29187.",
        "[8] C. Song, Y. Zhao, J. Chen, Z. Yan, S. Laima, G. Xue, Z. Chou, H. Zhao, Y. Deng, H. Yu, S. Dang, D. Wang, D. Liu, C. Li, J. Zhang, T. Lin, H. Zhao, S. Zhang, J. Guo, H. Li, X. Xu, Science Advances 2026.",
        "[9] H. Zhao, X. Li, H. Ji, H. Yu, B. Yu, T. Qi, Journal of the European Ceramic Society 2019, 39, 1344.",
        "[10] C.-Q. Hong, J.-C. Han, X.-H. Zhang, J.-C. Du, Scripta Materialia 2013, 68, 599.",
        "[11] C. Wang, L. Bai, H. Xu, S. Qin, Y. Li, G. Zhang, Gels 2024, 10, 286.",
        "[12] C. Wu, J. Jiang, C. Dong, L. Zhao, J. Liu, C. Liu, H. Deng, K. N. Hui, H. Pang, Y. Yan, M. Liu, Adv. Funct. Mater. 2025, 35, 2505742.",
        "[13] M. Zhu, G. Li, W. Gong, L. Yan, X. Zhang, Nano-Micro Lett. 2022, 14, 18.",
        "[14] X. Liu, J. Wang, C. Su, S. Shang, T. D. Koudama, S. Cui, Ceramics International 2023, 49, 36071.",
        "[15] D. Wang, C. Song, S. Dang, J. Guo, H. Yu, H. Zhao, Y. Zhao, J. Chen, X. Xu, ACS Appl. Mater. Interfaces 2025, 17, 18636.",
        "[16] X. Xu, S. Fu, J. Guo, H. Li, Y. Huang, X. Duan, Materials Today 2021, 42, 162.",
        "[17] Z. Liu, J. Tang, L. Zhang, F. Liu, Y. Ye, Chemical Engineering Journal 2025, 525, 169745.",
        "[18] Y. Wang, L. Qin, L. Gong, G. Liang, K. Li, X. Chen, S. Fu, Ceramics International 2025, 51, 56804.",
        "[19] S. Shang, J. Wang, M. Yuan, Q. You, Z. Song, W. Liu, X. Ye, J. Yang, S. Cui, Materials Characterization 2024, 217, 114392.",
        "[20] S. J. McCormack, A. Navrotsky, Acta Materialia 2021, 202, 1.",
        "[21] Y. Wang, J. Zhang, T. Wu, G. Huang, Journal of Materials Research and Technology 2024, 33, 398.",
        "[22] J. Yeh, S. Chen, S. Lin, J. Gan, T. Chin, T. Shun, C. Tsau, S. Chang, Advanced Engineering Materials 2004, 6, 299.",
        "[23] C. M. Rost, E. Sachet, T. Borman, A. Moballegh, E. C. Dickey, D. Hou, J. L. Jones, S. Curtarolo, J.-P. Maria, Nature Communications 2015, 6.",
        "[24] L. Xie, X. Wang, B. Yin, H. Luo, Y. Yang, Ceramics International 2026, 52, 1739.",
        "[25] W. Ma, Y. Luo, C. Li, T. Xiong, C. Sun, J. Li, X. Li, Q. Jiang, G. Wang, J. Yang, Ceramics International 2024, 50, 45862.",
        "[26] S. Shang, W. Hao, Z. Zhang, C. Zhou, J. Yang, S. S. Yoon, S. Cui, Chemical Engineering Journal 2026, 536, 175891.",
        "[27] H.-Z. Li, Y. Zhang, Y.-X. Shan, C.-Y. Shi, S.-Y. Wang, Z. Teng, Z.-J. Zhao, Ceramics International 2026, 52, 31379.",
        "[28] B. Wang, Y. Hao, M. Tang, K. Zhang, S. Yu, Y. Xu, X. Li, Ceramics International 2024, 50, 42453.",
        "[29] Q. Deng, L. Xue, M. Ma, J. Du, H. Xin, H. Chen, M. Huang, F. Yang, Journal of the European Ceramic Society 2025, 45, 117461.",
        "[30] W. Jie, L. Xuening, S. Sisi, W. Zihan, C. Yuting, C. Sheng, Journal of Alloys and Compounds 2024, 1007, 176299.",
        "[31] Y. Zhang, M. Xie, Z. Wang, X. Song, R. Mu, L. Du, S. Zhou, J. Gao, J. Bao, F. Zhou, S. An, W. Pan, Journal of Alloys and Compounds 2025, 1036, 181946.",
        "[32] Z. Deng, Y. Peng, W. W. Qin, B. Liu, G. Zhang, X. Wang, Y. Xie, L. Zhu, D. Xu, Chemical Engineering Journal 2023, 475, 146260.",
        "[33] O. A. Dicks, S. S. Aamlid, A. M. Hallas, J. Rottler, Computational Materials Science 2026, 267, 114581.",
        "[34] G. Chen, C. Li, H. Jia, Y. Zhang, B. Gong, X. Li, T. Liu, K. Chen, Journal of Advanced Ceramics 2024, 13, 1369.",
        "[35] K. Kang, Y. Liu, X. Liu, C. Wang, M. Wei, Chemical Engineering Journal 2025, 507, 159463.",
        "[36] A. J. Wright, Q. Wang, S.-T. Ko, K. M. Chung, R. Chen, J. Luo, Scripta Materialia 2020, 181, 76.",
        "[37] Z. Teng, Y. Tan, S. Zeng, Y. Meng, C. Chen, X. Han, H. Zhang, Journal of the European Ceramic Society 2021, 41, 3614.",
        "[38] J. Gild, M. Samiee, J. L. Braun, T. Harrington, H. Vega, P. E. Hopkins, K. S. Vecchio, J. Luo, Journal of the European Ceramic Society 2018, 38, 3578.",
        "[39] R. D. Shannon, Acta Crystallographica Section A 1976, 32, 751.",
        "[40] P. G. Klemens, Proceedings of the Physical Society Section A 1955, 68, 1113.",
        "[41] J. Xue, T. Wu, Y. Dai, Y. Xia, Chem. Rev. 2019, 119, 5298.",
        "[42] P. Fornasiero, G. Balducci, R. Di Monte, J. Kašpar, V. Sergo, G. Gubitosa, A. Ferrero, M. Graziani, Journal of Catalysis 1996, 164, 173.",
        "[43] J. Rodríguez-Carvajal, Physica B: Condensed Matter 1993, 192, 55.",
        "[44] C. Jia, L. Li, Y. Liu, B. Fang, H. Ding, J. Song, Y. Liu, K. Xiang, S. Lin, Z. Li, W. Si, B. Li, X. Sheng, D. Wang, X. Wei, H. Wu, Nat. Commun. 2020, 11, 3732.",
        "[45] Y. Chu, F. Gu, L. Zhuang, Z. Feng, W. Wang, H. Yu, B. Xu, Z. Chen, Nat. Commun. 2026, 17, 8456.",
        "[46] L. Su, H. Huyan, A. Sarkar, W. Gao, X. Yan, C. Addiego, R. Kruk, H. Hahn, X. Pan, Nat. Commun. 2022, 13, 2358.",
        "[47] M. J. Hÿtch, E. Snoeck, R. Kilaas, Ultramicroscopy 1998, 74, 131.",
        "[48] Z. Gu, J. Ma, F. Zhu, T. Liu, K. Wang, C.-W. Nan, Z. Li, C. Ma, Nat. Commun. 2023, 14, 1632.",
        "[49] Q. Zhang, L. Y. Zhang, C. H. Jin, Y. M. Wang, F. Lin, Ultramicroscopy 2019, 202, 114.",
        "[50] G. K. Williamson, W. H. Hall, Acta Metallurgica 1953, 1, 22.",
        "[51] J. Zhu, M. Gu, B. Liu, X. Liu, S. Huang, C. Ni, Journal of Luminescence 2012, 132, 164.",
        "[52] C. E. Choong, M. Kim, J. S. Lim, Y. J. Hong, G. J. Lee, K. H. Chae, I. W. Nah, Y. Yoon, E. H. Choi, M. Jang, Applied Catalysis B: Environmental 2024, 343, 123403.",
        "[53] M. Liu, Y. Ma, Y. Guo, X. Shen, X. Wang, J. Dai, K. Li, Q. Guo, C. Ding, X. Li, H. Belay, C. Sun, J. Yan, Advanced Materials 2026, 38, e73446.",
        "[54] F. Liu, C. He, Y. Jiang, J. Feng, L. Li, G. Tang, J. Feng, Nanomaterials 2023, 13, 1305.",
        "[55] D. Lu, L. Su, H. Wang, M. Niu, L. Xu, M. Ma, H. Gao, Z. Cai, X. Fan, ACS Appl. Mater. Interfaces 2019, 11, 45338.",
        "[56] M. He, X. Liu, P. Li, C. Wang, Z. Pei, K. Shi, F. Liu, J. Chen, X. Huang, Advanced Materials 2026, 38, e73810.",
        "[57] X. Wang, H. Li, H. Li, Z. Cui, J. Wang, D. Wei, X. Liao, H. Li, Chemical Engineering Journal 2024, 501, 157621.",
        "[58] Z. Zhou, B. Xu, N. Zhou, R. Jin, X. Wang, B. Shi, S. Fu, X. Xu, D. Fang, Materials Today 2026, 97, 103376.",
        "[59] J. Lee, H. Son, H. Kim, J. Choi, H. Kim, J. Kim, Y.-H. Choa, S. Y. Moon, Ceramics International 2026, 52, 25837.",
        "[60] Y. Han, Y. Wu, Y. Huang, Y. Wang, X. Guan, Z. Liang, X. Ye, Ceramics International 2024, 50, 48011.",
        "[61] X. Jiang, T. Du, H. Fan, J. Liu, Y. Su, P. He, H. Chen, L. Hu, Y. Zhang, Q. Zhang, Advanced Science 2025, e16840.",
        "[R1] M. Romeo, K. Bak, J. El Fallah, F. Le Normand, L. Hilaire, Surf. Interface Anal. 1993, 20, 508–512.",
        "[R2] P. G. Klemens, Physica B Condens. Matter 1999, 263–264, 102–104.",
    ]
    for ref in refs:
        add_para(doc, ref, size=10.5, first_line=False, space_after=2)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
