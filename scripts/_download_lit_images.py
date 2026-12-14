# -*- coding: utf-8 -*-
from __future__ import annotations

import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "paper" / "figures" / "lit_refs"


def dl(url: str, name: str) -> None:
    path = OUT / name
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=90) as resp:
        path.write_bytes(resp.read())
    print(f"{name}: {path.stat().st_size}", flush=True)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    dl(
        "https://media.springernature.com/full/springer-static/image/art%3A10.1038%2Fs41598-024-63302-6/MediaObjects/41598_2024_63302_Fig2_HTML.png",
        "scirep_fig2_abeles.png",
    )
    # Frontiers article figures
    html = (OUT / "frontiers_733718.html").read_text(encoding="utf-8", errors="ignore")
    urls = sorted(
        set(
            re.findall(
                r"https://www\.frontiersin\.org/files/Articles/733718/[^\"']+\.(?:jpg|png|jpeg)",
                html,
                re.I,
            )
        )
    )
    print("frontiers article images:", len(urls), flush=True)
    for i, u in enumerate(urls):
        print(u, flush=True)
        try:
            dl(u, f"frontiers_img{i}.jpg" if u.lower().endswith("jpg") else f"frontiers_img{i}.png")
        except Exception as e:
            print("fail", e, flush=True)

    # also try common Frontiers CDN pattern for g002 etc
    for n in range(1, 6):
        for ext in ("jpg", "png"):
            u = (
                f"https://www.frontiersin.org/files/Articles/733718/fchem-09-733718-HTML/"
                f"image_m/fchem-09-733718-g{n:03d}.{ext}"
            )
            try:
                dl(u, f"frontiers_g{n:03d}.{ext}")
            except Exception:
                pass

    # PMC descriptors paper OA PDF if available
    try:
        dl(
            "https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12387497/pdf/materials-18-03916.pdf",
            "descriptors_he_materials.pdf",
        )
    except Exception as e:
        print("pmc pdf fail", e, flush=True)


if __name__ == "__main__":
    main()
