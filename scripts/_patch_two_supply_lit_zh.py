# -*- coding: utf-8 -*-
import json
from pathlib import Path

p = Path(__file__).with_name("_two_supply_pptx_zh.json")
d = json.loads(p.read_text(encoding="ascii"))

d["agenda"] = [
    "1. \u5171\u540c\u524d\u63d0\u4e0e\u6587\u732e\u56fe\u578b\u5bf9\u7167",
    "2. Supply A\uff1aS1-S7\u3001G1-G2 \u9010\u56fe",
    "3. Supply B\uff1aT1-T5\u3001K1-K2 \u9010\u56fe",
    "4. \u603b\u7ed3",
]

d["lit_agenda"] = [
    "\u6700\u4f18\u5148\uff1aFan\u76d2\u51c6\u5219\u56fe\u3001Wright kappa-\u03b4*\u3001Sci.Rep. Abeles\u793a\u610f\u3001Wang HE\u65e0\u5e8f-kappa",
    "\u5f88\u6709\u7528\uff1a\u53cc\u76f8kappa\u6587\u732e\u5bf9\u7167\u3001Frontiers\u94ea\u9178\u76d0\u76f8\u57df\u3001\u7b5b\u9009\u6f0f\u6597/\u6d41\u7a0b",
    "\u7528\u6cd5\uff1a\u7ec4\u5185PPT\u6807\u6ce8\u51fa\u5904\uff1b\u6295\u7a3f\u8bf7\u81ea\u7ed8\u540c\u578b\u56fe+\u5f15\u7528",
]

d["lit_fan"] = [
    "\u3010\u51fa\u5904\u3011Fan et al., J. Mater. Sci. Technol. 2022; pyro+fluor dual-phase design",
    "\u3010\u56fe\u578b\u3011x=r_A/r_B, y=\u03b4_r(%); box: r~1.4-1.5 and \u03b4_r>5% favors dual phase",
    "\u3010\u672c\u56fe\u3011local hafnate descriptor map with LaSmGdYLu (redraw, not Fan scan)",
    "\u3010\u4e0e\u6211\u4eec\u3011origin of Supply-B Fan hard gate; we add RE gate + \u0393_M ranking",
]

d["lit_wright"] = [
    "\u3010\u51fa\u5904\u3011Wright et al., Scripta Mater. 2020 (arXiv:1912.11734) Fig.2",
    "\u3010\u5750\u6807\u3011x=\u03b4_size (%); y=experimental kappa or E/kappa",
    "\u3010\u539f\u7406\u3011\u03b4*=sqrt(\u03b4_A^2+\u03b4_B^2); size disorder beats mixing entropy for low kappa",
    "\u3010\u73b0\u8c61\u3011kappa vs \u03b4* PCC~-0.86; high \u03b4* keeps modulus",
    "\u3010\u4e0e\u6211\u4eec\u3011supports disorder screening; we rank by Abeles \u0393 proxy (not W/mK)",
]

d["lit_scirep"] = [
    "\u3010\u51fa\u5904\u3011Sci. Rep. 14, 13315 (2024) Fig.2; Abeles/Wan formula source",
    "\u3010\u56fe\u610f\u3011left: point defect \u0394M/\u0394K/\u0394R; right: off-center / symmetry loss",
    "\u3010\u516c\u5f0f\u3011\u0393_i = mass term + (2/9)(6.4*\u03b3*(1+\u03bd)/(1-\u03bd))^2 (\u0394R/R)^2",
    "\u3010\u4e0e\u6211\u4eec\u3011K1 uses complete Abeles; default \u03b3_G=1.5, \u03bd=0.25 (not kappa-fit)",
]

d["lit_wang"] = [
    "\u3010\u51fa\u5904\u3011Wang/Lan/Song, arXiv:2405.15078 (HE ceramic disorder assessment)",
    "\u3010\u5750\u6807\u3011x=total disorder index; y=experimental kappa",
    "\u3010\u539f\u7406\u3011force-constant disorder via lattice displacement; kappa~1/(a+b\u0393); HE form \u0393_M+2\u0393_r0",
    "\u3010\u73b0\u8c61\u3011pyrochlore kappa vs disorder fit COD~0.92",
    "\u3010\u4e0e\u6211\u4eec\u3011K1 green line = HE-reduced; model choice changes numbers",
]

d["lit_dual_kappa"] = [
    "\u3010\u6587\u732e\u3011dual-phase RE zirconate/hafnate HECs (Zhao/Ren et al.): dual-phase kappa(T) often < single-phase",
    "\u3010\u4f8b\u3011non-equimolar dual-phase vs equimolar single-phase: dual-phase lower kappa at high T",
    "\u3010\u539f\u7406\u3011interface scattering + size/mass disorder; does NOT require 0 K enthalpy flip",
    "\u3010\u53f3\u56fe\u3011local hafnate best-split energy map (mix-P can stay positive)",
    "\u3010\u4e0e\u6211\u4eec\u3011T3/T4 all mix-P>0 coexists with literature dual-phase kappa benefit",
]

d["lit_frontiers"] = [
    "\u3010\u51fa\u5904\u3011Frontiers Chem. 2021: disordered fluorite stability field",
    "\u3010\u5750\u6807\u3011x=\u03c1_c (cation relative size); y=\u03c1_a (vs oxygen)",
    "\u3010\u94ea\u9178\u76d0\u3011large RE (La-Tb) -> pyro; small RE (Dy-Lu/Y) -> fluor",
    "\u3010\u4e0e\u6211\u4eec\u3011supports 3+2 split: large end pyro + small end fluor",
]

d["lit_funnel"] = [
    "\u3010\u56fe\u578b\u3011local screening funnel/flow (same story as accelerated-discovery pipelines)",
    "\u3010\u6b65\u9aa4\u3011composition space -> descriptors/Fan box -> same-stoich \u0394E -> split enthalpy",
    "\u3010\u4e0e\u6211\u4eec\u3011Supply B: Fan+gate -> \u0393_M top20 -> light MACE -> Abeles low-kappa proxy",
]

d["lit_sum"] = [
    "Fan box = phase gate; Wright = experimental kappa-disorder; Sci.Rep./Wang = \u0393 formulas",
    "Literature dual-phase kappa benefit can coexist with enthalpy favoring single pyro",
    "Frontiers phase field supports large/small RE split; funnel = screening narrative",
]

p.write_text(json.dumps(d, ensure_ascii=True, indent=2), encoding="ascii")
print("patched", p)
print("lit keys", [k for k in d if k.startswith("lit_")])
