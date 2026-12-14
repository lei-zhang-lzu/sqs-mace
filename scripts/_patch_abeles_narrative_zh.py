# -*- coding: utf-8 -*-
"""Patch Chinese captions so low-kappa figures narrate Abeles/Wan."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main() -> None:
    # supply captions
    zh_path = ROOT / "_top20_supply_zh.json"
    zh = json.loads(zh_path.read_text(encoding="ascii"))
    zh["figure_t1.png"] = (
        "T1  \u8bfb\u56fe\uff1a\u6a2a\u8f74\u4e3a Abeles/Wan \u4f4e kappa \u4ee3\u7406\u540d\u6b21\uff0c"
        "\u67f1\u9ad8\u4e3a\u6700\u4f18\u62c6\u5206\u52a0\u6743 halves_Gamma_Abeles\u3002\u6a59=\u6837\u4f8b LaSmGdYLu\u3002\n"
        "\u77ed\u540d\u5355\u4ecd\u7531 Fan+RE+\u0393_M \u5165\u9009\uff1b\u672c\u56fe\u5728\u540c 20 \u6761\u4e0a\u6309 Abeles \u91cd\u6392\u3002\n"
        "\u7ed3\u8bba\uff1a\u4f4e kappa \u4ee3\u7406\u524d\u5217 YLaGdDyLu \u7b49\uff1b\u6837\u4f8b\u7ea6\u7b2c 16\u3002"
        "\u4e0d\u662f\u7194\u70b9\uff0c\u4e5f\u4e0d\u662f\u53cc\u76f8\u7113\u3002"
    )
    zh["figure_t5.png"] = (
        "T5  \u8bfb\u56fe\uff1a\u6a2a\u8f74 halves_Gamma_Abeles\uff08\u4f4e kappa \u4ee3\u7406\uff09\uff0c"
        "\u7eb5\u8f74\u66f4\u4f18\u62c6\u6cd5 mix-P\u3002\u6a59=3+2\uff0c\u84dd=2+3\u3002\n"
        "\u7ed3\u8bba\uff1a\u9ad8 Abeles \u0393 \u4e0d\u81ea\u52a8\u5bf9\u5e94\u4f4e\u62c6\u5206\u60e9\u7f5a\u3002\n"
        "\u4f4e\u70ed\u5bfc\u4ee3\u7406\u4e0e\u53cc\u76f8\u7113\u662f\u4e24\u9053\u95f8\uff0c\u4e0d\u80fd\u4e58\u6210\u4e00\u4e2a\u6807\u91cf\u6700\u4f18\u3002"
    )
    # conclusions that mentioned Gamma_M as the low-k axis
    conc = zh.get("conclusions", [])
    new_conc = []
    for line in conc:
        if "Gamma_M \u9ad8\u4e0d\u7b49\u4e8e mix-P" in line:
            new_conc.append(
                "6. Abeles \u0393 \u9ad8\u4e0d\u7b49\u4e8e mix-P \u4f4e\uff1b\u4f4e\u70ed\u5bfc\u4ee3\u7406\u4e0e\u53cc\u76f8\u7113\u8981\u5206\u5f00\u62a5\u3002"
            )
        else:
            new_conc.append(line)
    if new_conc:
        zh["conclusions"] = new_conc
    zh_path.write_text(json.dumps(zh, ensure_ascii=True, indent=2), encoding="ascii")
    print("patched", zh_path)

    ppt = ROOT / "_two_supply_pptx_zh.json"
    T = json.loads(ppt.read_text(encoding="ascii"))
    T["t1"] = [
        "\u3010\u600e\u4e48\u6765\u3011\u540c Fan+RE \u77ed\u540d\u5355\uff0c\u6309\u6700\u4f18\u62c6\u5206\u52a0\u6743 \u0393_Abeles \u964d\u5e8f",
        "\u3010\u5750\u6807\u3011\u6a2a=Abeles \u4f4e\u03ba\u4ee3\u7406\u540d\u6b21\uff1b\u7eb5=halves_Gamma_Abeles",
        "\u3010\u539f\u7406\u3011\u5b8c\u6574 Abeles/Wan\uff08\u8d28\u91cf+\u5e94\u53d8\uff09\uff1b\u03b3_G=1.5\uff0c\u03bd=0.25",
        "\u3010\u73b0\u8c61\u3011\u524d\u5217 YLaGdDyLu\u3001YLaGdHoLu\u3001YLaSmDyLu\u2026\uff1b\u6837\u4f8b~16/20",
        "\u3010\u7ed3\u8bba\u3011\u5165\u9009\u4ecd\u7528\u0393_M\uff1b\u4f4e\u03ba\u53d9\u4e8b\u4e0e\u6392\u5e8f\u6539\u7528 Abeles",
    ]
    T["t5"] = [
        "\u3010\u600e\u4e48\u6765\u3011\u6a2a=halves_Gamma_Abeles\uff0c\u7eb5=best mix-E_P\uff1b\u8272=\u6700\u4f18\u62c6\u6cd5",
        "\u3010\u539f\u7406\u3011\u4e24\u9053\u95f8\uff1aAbeles \u4f4e\u03ba\u4ee3\u7406 vs \u62c6\u5206\u7113",
        "\u3010\u73b0\u8c61\u3011\u9ad8 Abeles \u0393 \u4e0d\u81ea\u52a8\u5bf9\u5e94\u4f4e mix-P",
        "\u3010\u7ed3\u8bba\u3011\u4e0d\u80fd\u4e58\u6210\u4e00\u4e2a\u6807\u91cf\u6700\u4f18\uff1b\u4e0e K2 \u53e3\u5f84\u4e00\u81f4",
    ]
    T["supply_b_intro"] = [
        "\u786c\u95e8\uff1aFan(r\u2208[1.4,1.5], \u03b4_r>5%) + \u22652\u4e2a{La,Sm,Gd} + \u22651\u4e2a{Y,Yb,Lu}",
        "\u5165\u9009\u4ecd\u6309 \u0393_M \u53d6\u524d20\uff1b\u4f4e\u03ba\u53d9\u4e8b/\u51fa\u56fe\u6539\u7528 Abeles/Wan",
        "T1/T5/K1/K2\uff1ahalves_Gamma_Abeles\uff08\u03b3_G=1.5\uff09\uff1bT2-T4\u4ecd\u4e3a\u7113\u95e8",
        "\u0393_M \u4ec5\u4f5c\u5386\u53f2\u5165\u9009\u8bb0\u5f55\uff0c\u4e0d\u518d\u4f5c\u4f4e\u03ba\u56fe\u7684\u6a2a\u8f74",
    ]
    T["supply_b_sum"] = [
        "20/20\uff1a\u6bcd\u76f8pyro\u4f4e\u4e8efluor\uff1b\u6700\u4f18\u62c6\u5206\u4ecd\u9ad8\u4e8epyro",
        "\u8fd1\u7b80\u5e76\uff1aYLaGdTmLu / YLaSmTmLu (3+2)",
        "Abeles \u4f4e\u03ba\u4ee3\u7406\u524d\u5217\uff1aYLaGdDyLu\u3001YLaGdHoLu\u3001YLaSmDyLu\u2026",
        "LaSmGdYLu\uff1aAbeles ~16/20\uff08\u5165\u9009\u65f6 \u0393_M \u4e3a 20/20\uff09",
    ]
    # final bullet about Abeles
    final = []
    for line in T.get("final", []):
        if "\u0393_M" in line and "\u4e24\u9053\u95f8" in line:
            final.append(
                "4. \u4f4e\u03ba\u4ee3\u7406\u5168\u7528 Abeles/Wan\uff0c\u6309\u6700\u4f18\u62c6\u5206\u52a0\u6743 \u0393\u6392\u5e8f\uff1b\u4e0e\u53cc\u76f8\u7113\u662f\u4e24\u9053\u95f8"
            )
        else:
            final.append(line)
    # ensure bullet 4 is Abeles wording
    if len(final) >= 4:
        final[3] = (
            "4. \u4f4e\u03ba\u4ee3\u7406\u5168\u7528 Abeles/Wan\uff0c\u6309\u6700\u4f18\u62c6\u5206\u52a0\u6743 \u0393\u6392\u5e8f\uff1b\u4e0e\u53cc\u76f8\u7113\u662f\u4e24\u9053\u95f8"
        )
    T["final"] = final
    if "lit_funnel" in T and T["lit_funnel"]:
        T["lit_funnel"][-1] = (
            "\u3010\u4e0e\u6211\u4eec\u3011Supply B: Fan+gate -> \u0393_M\u5165\u9009 -> light MACE -> Abeles \u4f4e\u03ba\u51fa\u56fe"
        )
    ppt.write_text(json.dumps(T, ensure_ascii=True, indent=2), encoding="ascii")
    print("patched", ppt)


if __name__ == "__main__":
    main()
