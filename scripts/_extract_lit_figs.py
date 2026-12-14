# -*- coding: utf-8 -*-
"""Extract useful literature figures for the two-supply PPT."""

from __future__ import annotations

import re
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "docs" / "paper" / "figures" / "lit_refs"
OUT.mkdir(parents=True, exist_ok=True)


def extract_pdf_pages(pdf_name: str, pages: list[int], prefix: str) -> None:
    import fitz

    pdf = OUT / pdf_name
    doc = fitz.open(pdf)
    for i in pages:
        page = doc[i]
        # high-res pixmap of full page; crop later if needed
        pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
        path = OUT / f"{prefix}_p{i+1}.png"
        pix.save(str(path))
        print(f"wrote {path.name}  {pix.width}x{pix.height}", flush=True)
        # also dump embedded images on that page
        for img_i, img in enumerate(page.get_images(full=True)):
            xref = img[0]
            try:
                data = doc.extract_image(xref)
            except Exception:
                continue
            ext = data.get("ext", "png")
            blob = data["image"]
            ip = OUT / f"{prefix}_p{i+1}_img{img_i}.{ext}"
            ip.write_bytes(blob)
            print(f"  embedded {ip.name}  {len(blob)} bytes", flush=True)
    doc.close()


def scrape_urls(html_name: str) -> list[str]:
    t = (OUT / html_name).read_text(encoding="utf-8", errors="ignore")
    urls = sorted(set(re.findall(r"https?://[^\"']+\.(?:png|jpg|jpeg|gif)", t, re.I)))
    return urls


def download(url: str, name: str) -> None:
    path = OUT / name
    if path.exists() and path.stat().st_size > 5000:
        print(f"skip {name}", flush=True)
        return
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        path.write_bytes(resp.read())
    print(f"dl {name} {path.stat().st_size}", flush=True)


def main() -> None:
    # Wright: kappa vs size disorder is typically Fig 2 around page 3-4
    extract_pdf_pages("wright_1912.11734.pdf", [0, 1, 2, 3, 4], "wright")
    # Wang: Fig 7 near end
    extract_pdf_pages("wang_2405.15078.pdf", [0, 5, 6, 7, 8, 9], "wang")

    print("---- scirep urls ----", flush=True)
    for u in scrape_urls("scirep_63302.html")[:60]:
        print(u, flush=True)
    print("---- frontiers urls ----", flush=True)
    for u in scrape_urls("frontiers_733718.html")[:60]:
        print(u, flush=True)


if __name__ == "__main__":
    main()
