import json
from pathlib import Path

out = Path(__file__).resolve().parent.parent / "outputs" / "a2b2o7_hafnate_top20_gamma_mace" / "disorder_scatter"
p = json.loads((out / "LaSmGdYLu_disorder_scatter.json").read_text(encoding="utf-8"))
ratio = p["split_3p2_weighted_half_avg"]["gamma_pd"] / p["parent"]["gamma_pd"]
p["verdict"] = {
    "parent_gamma_M": p["parent"]["gamma_M"],
    "parent_gamma_pd": p["parent"]["gamma_pd"],
    "weighted_halves_gamma_pd": p["split_3p2_weighted_half_avg"]["gamma_pd"],
    "ratio_halves_over_parent": ratio,
    "interpretation_zh": (
        "\u5355\u76f8 Gamma_pd\approx0.0452\uff1b3+2 \u52a0\u6743\u5e73\u5747\approx0.0453\uff08\u51e0\u4e4e\u76f8\u7b49\uff09\u3002"
        "\u65e0\u5e8f\u91cd\u5206\u914d\uff1aLaSmGd \u5f88\u5f31\uff080.0043\uff09\uff0cYLu \u5f88\u5f3a\uff080.1068\uff09\u3002"
        "\u4f53\u79ef\u52a0\u6743\u603b\u91cf\u4e0d\u589e\uff1b\u76f8\u5185\u90e8\u5f3a\u5ea6\u91cd\u5206\u5e03\u3002\u672a\u542b\u76f8\u754c\u3002"
    ),
}
(out / "LaSmGdYLu_disorder_scatter.json").write_text(json.dumps(p, indent=2), encoding="utf-8")
pct = 100.0 * p["relative_tau_PD_inv_vs_parent"]["weighted_halves"]
lines = [
    "\u65e0\u5e8f\u6563\u5c04\uff08Klemens\uff09\u2014 (LaSmGdYLu)2Hf2O7",
    "",
    "\u6a21\u578b\uff1aA \u4f4d\u7b49\u6469\u5c14\uff1bB=Hf \u56fa\u5b9a\u3002",
    "  Gamma_M = sum x_i (1 - M_i/Mbar)^2",
    "  Gamma_r = sum x_i (1 - r_i/rbar)^2",
    "  Gamma_pd = Gamma_M + Gamma_r",
    "  tau_PD^{-1} ~ Gamma_pd * omega^4 (\u76f8\u5bf9\u5f3a\u5ea6\uff0c\u975e\u7edd\u5bf9 kappa)",
    "",
    f"\u5355\u76f8: Gamma_M={p['parent']['gamma_M']:.5f}, Gamma_r={p['parent']['gamma_r']:.5f}, Gamma_pd={p['parent']['gamma_pd']:.5f}",
    f"3+2 \u5927\u7aef LaSmGd: Gamma_pd={p['split_3p2_large']['gamma_pd']:.5f}",
    f"3+2 \u5c0f\u7aef YLu: Gamma_pd={p['split_3p2_small']['gamma_pd']:.5f}",
    f"3+2 \u52a0\u6743\u5e73\u5747: Gamma_pd={p['split_3p2_weighted_half_avg']['gamma_pd']:.5f} ({pct:.1f}% of parent)",
    "",
    f"Fan Gamma_M \u540d\u6b21: {p['fan_rank']['rank_gamma_M']}/123",
    f"Fan Gamma_pd \u540d\u6b21: {p['fan_rank']['rank_gamma_pd']}/123",
    "",
    "\u7ed3\u8bba\uff1a\u5355\u76f8\u4e0e 3+2 \u52a0\u6743 Gamma_pd \u51e0\u4e4e\u76f8\u7b49\uff08~0.045\uff09\u3002",
    "\u65e0\u5e8f\u96c6\u4e2d\u5230 YLu \u534a\u80de\uff1bLaSmGd \u534a\u80de\u5f88\u5f31\u3002\u672a\u542b\u76f8\u754c\uff1b\u975e W/mK\u3002",
]
(out / "LaSmGdYLu_disorder_scatter.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
print("updated", pct)
