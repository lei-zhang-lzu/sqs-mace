"""Read Fig.3 ellipses from the editable PPTX and write an Excel workbook.

Sheets: ellipse parameters in (Γ_r, Γ_M), closed outlines, and every passer point.

    python scripts/export_fig3_ellipses_excel.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from pptx import Presentation
from pptx.util import Emu

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import export_fig6_ellipses_origin as origin  # noqa: E402
from make_gamma_r_gamma_m_clusters_pptx import (  # noqa: E402
    AX_BOTTOM,
    AX_LEFT,
    AX_RIGHT,
    AX_TOP,
    PIC_H,
    PIC_L,
    PIC_T,
    PIC_W,
    XLIM,
    YLIM,
)

PPTX = ROOT / "docs" / "paper" / "figures" / "dicks" / "dicks_C_gamma_r_vs_gamma_M_editable.pptx"
POINTS = (
    ROOT / "outputs" / "he_ceramic_screen" / "dicks_c_synth" / "gamma_r_gamma_M_clusters_pass_C.csv"
)
OUT = ROOT / "docs" / "paper" / "tables" / "图3_Γr_ΓM_椭圆与点坐标.xlsx"


def plot_box() -> tuple[float, float, float, float]:
    left = PIC_L + AX_LEFT * PIC_W
    top = PIC_T + (1.0 - AX_TOP) * PIC_H
    width = (AX_RIGHT - AX_LEFT) * PIC_W
    height = (AX_TOP - AX_BOTTOM) * PIC_H
    return left, top, width, height


def inch_to_data(sx: float, sy: float, box: tuple[float, float, float, float]) -> tuple[float, float]:
    left, top, width, height = box
    x = XLIM[0] + (sx - left) / width * (XLIM[1] - XLIM[0])
    y = YLIM[1] - (sy - top) / height * (YLIM[1] - YLIM[0])
    return float(x), float(y)


def main() -> None:
    if not PPTX.is_file():
        raise SystemExit(f"missing {PPTX}")
    box = plot_box()
    sx, sy = origin.data_scales(XLIM, YLIM)
    prs = Presentation(str(PPTX))
    params = []
    outlines = []
    for sh in prs.slides[0].shapes:
        if not sh.name.startswith("ellipse_"):
            continue
        label = sh.name[len("ellipse_") :]
        left = Emu(sh.left).inches
        top = Emu(sh.top).inches
        width = Emu(sh.width).inches
        height = Emu(sh.height).inches
        rot = float(sh.rotation) % 360.0
        cx_in = left + width / 2.0
        cy_in = top + height / 2.0
        a_in, b_in = width / 2.0, height / 2.0
        xc, yc = inch_to_data(cx_in, cy_in, box)
        semi_major, semi_minor, angle = origin.ellipse_axes(a_in, b_in, rot, sx, sy)
        curve = origin.outline(xc, yc, semi_major, semi_minor, angle, n=361)
        params.append(
            {
                "簇名称": label,
                "中心_Γ_r": xc,
                "中心_Γ_M": yc,
                "半长轴": semi_major,
                "半短轴": semi_minor,
                "长轴角度_度": angle,
            }
        )
        for i, (x, y) in enumerate(curve):
            outlines.append(
                {
                    "簇名称": label,
                    "i": i,
                    "theta_deg": i,
                    "Γ_r": float(x),
                    "Γ_M": float(y),
                }
            )
        print(
            f"{label:14s}  xc={xc:.6f}  yc={yc:.6f}  "
            f"a={semi_major:.6f}  b={semi_minor:.6f}  ang={angle:7.3f}"
        )

    if not params:
        raise SystemExit(f"no ellipse_* shapes in {PPTX}")

    param_df = pd.DataFrame(params).sort_values("中心_Γ_M", ascending=False).reset_index(drop=True)
    outline_df = pd.DataFrame(outlines)
    order = param_df["簇名称"].tolist()
    outline_df["簇名称"] = pd.Categorical(outline_df["簇名称"], categories=order, ordered=True)
    outline_df = outline_df.sort_values(["簇名称", "i"]).reset_index(drop=True)

    wide = {}
    for label in order:
        sub = outline_df[outline_df["簇名称"] == label]
        wide[f"{label}__Γ_r"] = sub["Γ_r"].to_numpy()
        wide[f"{label}__Γ_M"] = sub["Γ_M"].to_numpy()
    wide_df = pd.DataFrame(wide)

    pts = pd.read_csv(POINTS)
    point_df = pd.DataFrame(
        {
            "簇名称": pts["commonality"],
            "组成": pts["metals"],
            "Γ_r": pts["gamma_r"],
            "Γ_M": pts["gamma_M"],
            "尺寸无序_SD_A": pts["radius_SD_A"] if "radius_SD_A" in pts.columns else np.nan,
            "ρ_C": pts["rho_C"] if "rho_C" in pts.columns else np.nan,
        }
    ).sort_values(["簇名称", "Γ_M"], ascending=[True, False], kind="mergesort")
    point_df["簇名称"] = pd.Categorical(point_df["簇名称"], categories=order, ordered=True)
    point_df = point_df.sort_values(["簇名称", "Γ_M"], ascending=[True, False], kind="mergesort").reset_index(drop=True)

    outline_out = outline_df.copy()
    outline_out["簇名称"] = outline_out["簇名称"].astype(str)
    outline_out = outline_out[["簇名称", "i", "theta_deg", "Γ_r", "Γ_M"]]
    point_out = point_df.copy()
    point_out["簇名称"] = point_out["簇名称"].astype(str)
    notes = pd.DataFrame(
        {
            "项": ["来源", "横轴", "纵轴", "椭圆公式", "角度", "点数"],
            "说明": [
                str(PPTX.relative_to(ROOT)).replace("\\", "/"),
                "Γ_r：等摩尔尺寸无序，无量纲",
                "Γ_M：等摩尔质量无序，无量纲",
                "Γ_r = xc + a·cos(t)·cos(φ) − b·sin(t)·sin(φ)；Γ_M = yc + a·cos(t)·sin(φ) + b·sin(t)·cos(φ)",
                "φ 为长轴相对 +Γ_r 轴的逆时针角度，单位度，范围 (−90, 90]；t 为 0 到 360 度",
                f"各点坐标 {len(point_out)} 行，与过关聚类表一致",
            ],
        }
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    with pd.ExcelWriter(OUT, engine="openpyxl") as writer:
        notes.to_excel(writer, sheet_name="说明", index=False)
        param_df.to_excel(writer, sheet_name="椭圆参数", index=False)
        outline_out.to_excel(writer, sheet_name="椭圆轮廓", index=False)
        wide_df.to_excel(writer, sheet_name="分列轮廓", index=False)
        point_out.to_excel(writer, sheet_name="各点坐标", index=False)
    print(f"Wrote {OUT}  ellipses={len(param_df)}  points={len(point_out)}")


if __name__ == "__main__":
    main()
