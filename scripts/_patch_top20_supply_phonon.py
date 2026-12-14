"""Patch top-20 supply Chinese JSON with phonon-scattering pages."""
from __future__ import annotations

import json
from pathlib import Path

ZH = Path(__file__).with_name("_top20_supply_zh.json")

obj = json.loads(ZH.read_text(encoding="ascii"))

# extend method
extra_method = [
    "",
    "\u58f0\u5b50\u65e0\u5e8f\u6563\u5c04\uff08\u5b8c\u6574 Abeles/Wan \u70b9\u7f3a\u9677\uff09\uff1a",
    "  Gamma_Abeles = sum x_i[(dM/M)^2 + (2/9)(6.4*gamma_G*(1+nu)/(1-nu))^2 (dR/R)^2]",
    "  \u9ed8\u8ba4 nu=0.25\uff0cgamma_G=1.5\uff08\u6587\u732e\u53d6\u503c\u626b\u63cf\uff0c\u975e\u5b9e\u6d4b kappa \u62df\u5408\uff09\u3002",
    "  \u5bf9\u6bcf\u6761\u7ec4\u6210\u7528 MACE \u6700\u4f18\u62c6\u5206\u7684\u5927/\u5c0f\u7aef\u534a\u80de\u8ba1\u7b97 Gamma\uff0c",
    "  \u518d\u505a\u4f53\u79ef\u52a0\u6743 halves_Gamma\uff1bGamma \u8d8a\u5927\u8868\u793a\u65e0\u5e8f\u6563\u5c04\u8d8a\u5f3a\u3001\u4f4e kappa \u4ee3\u7406\u8d8a\u9760\u524d\u3002",
    "  \u53c2\u8003\uff1aAbeles 1963\uff1bSci. Rep. 2024\uff1barXiv:2405.15078\uff08HE \u7b80\u5316\u5f0f\u4f5c\u5bf9\u7167\uff09\u3002",
]
# insert before last two lines if not already present
if not any("Abeles/Wan" in line or "Abeles" in line for line in obj["method"]):
    # replace the "no GCLP" note to keep phonon note; keep figures note
    obj["method"] = [line for line in obj["method"] if "GCLP" not in line]
    # find English title line index
    for i, line in enumerate(obj["method"]):
        if "\u56fe\u4e2d\u82f1\u6587" in line:
            obj["method"] = obj["method"][:i] + extra_method + [""] + obj["method"][i:]
            break
    else:
        obj["method"].extend(extra_method)

obj["captions"]["figure_k1.png"] = (
    "K1  \u8bfb\u56fe\uff1a\u6a2a\u8f74\u4e3a\u5047\u5b9a Gruneisen gamma_G\uff0c\u7eb5\u8f74\u4e3a\u70b9\u7f3a\u9677 Gamma\u3002\n"
    "\u7ea2=LaSmGdYLu \u5355\u76f8 Abeles/Wan\uff1b\u84dd=3+2 \u52a0\u6743\u534a\u80de\uff1b\u7eff=HE \u7b80\u5316\u5f0f\u3002\n"
    "\u7ed3\u8bba\uff1a\u5b8c\u6574\u5f0f\u4e0b\u5e94\u53d8/\u5c3a\u5bf8\u9879\u53ef\u5360\u4e3b\uff1bgamma_G=1.5 \u65f6\u5355\u76f8 Gamma\u7ea6 0.235\uff0c\n"
    "3+2 \u52a0\u6743\u7ea6 0.113\uff08\u7ea6\u6bcd\u76f8 48%\uff09\u3002\u4e0d\u662f\u7edd\u5bf9 W/mK\u3002"
)
obj["captions"]["figure_k2.png"] = (
    "K2  \u8bfb\u56fe\uff1a\u6309\u5404\u7ec4\u6210 MACE \u6700\u4f18\u62c6\u5206\u7684\u52a0\u6743\u534a\u80de Gamma_Abeles \u6392\u5e8f\uff1b\n"
    "\u8d8a\u9760\u4e0a/\u6570\u503c\u8d8a\u5927\uff0c\u65e0\u5e8f\u6563\u5c04\u8d8a\u5f3a\uff0c\u4f4e kappa \u4ee3\u7406\u8d8a\u9760\u524d\u3002\u7ea2\u4e3a LaSmGdYLu\u3002\n"
    "\u7ed3\u8bba\uff1a\u77ed\u540d\u5355\u5185\u4f4e kappa \u4ee3\u7406\u524d\u5217\u4e3a YLaGdDyLu\u3001YLaGdHoLu\u3001YLaSmDyLu \u7b49\uff1b\n"
    "LaSmGdYLu \u7ea6\u7b2c 16 \u540d\u3002\u4ec5\u4f5c\u76f8\u5bf9\u6392\u5e8f\uff0c\u5047\u8bbe\u672c\u5e95 Umklapp \u76f8\u8fd1\u3002"
)

# extend summary
phonon_summary = [
    "7. \u58f0\u5b50\u6563\u5c04\u91c7\u7528 Abeles/Wan \u5b8c\u6574\u5f0f\uff08\u975e Gamma_M+Gamma_r \u76f4\u52a0\uff09\uff1b",
    "   gamma_G=1.5\u3001nu=0.25\u3002Gamma \u8d8a\u5927\u8d8a\u504f\u4f4e kappa\uff08\u4ee3\u7406\uff09\u3002",
    "8. \u6309\u6700\u4f18\u62c6\u5206\u52a0\u6743 Gamma\uff1a\u4f4e kappa \u4ee3\u7406\u524d\u4e09\u4e3a YLaGdDyLu\u3001YLaGdHoLu\u3001YLaSmDyLu\uff1b",
    "   LaSmGdYLu \u7ea6\u7b2c 16/20\u3002\u672a\u542b\u76f8\u754c Kapitza\uff0c\u4e0d\u662f\u5b9e\u6d4b W/mK\u3002",
]
# remove old duplicate 7/8 if re-run
obj["summary"] = [line for line in obj["summary"] if not line.startswith("7. \u58f0\u5b50") and not line.startswith("8. \u6309\u6700\u4f18") and "Kapitza" not in line]
# insert before ??
out = []
for line in obj["summary"]:
    if line.startswith("\u9650\u5236"):
        out.extend(phonon_summary)
        out.append("")
    out.append(line)
if not any("Abeles/Wan" in line for line in out):
    out.extend([""] + phonon_summary)
obj["summary"] = out

# also update method last note about supply scope
for i, line in enumerate(obj["method"]):
    if "\u4e0d\u5199 energies.json" in line:
        obj["method"][i] = (
            "\u672c supply \u4e0d\u5199 energies.json\uff1b\u58f0\u5b50\u90e8\u5206\u4e3a Abeles/Wan \u4ee3\u7406\uff0c"
            "\u4e0d\u662f phono3py/BTE\u3002"
        )

ZH.write_text(json.dumps(obj, ensure_ascii=True, indent=2), encoding="ascii")
print("patched", ZH)
print("captions", list(obj["captions"]))
