# -*- coding: utf-8 -*-
from pathlib import Path
import fitz

OUT = Path(__file__).resolve().parent.parent / "docs" / "paper" / "figures" / "lit_refs"

for pdf_name, prefix in (
    ("wright_1912.11734.pdf", "wright"),
    ("wang_2405.15078.pdf", "wang"),
):
    doc = fitz.open(OUT / pdf_name)
    print("====", pdf_name, "pages", doc.page_count, flush=True)
    for i in range(doc.page_count):
        imgs = doc[i].get_images(full=True)
        print(f"p{i+1}: {len(imgs)} images", flush=True)
        # also save page render for figure pages
        if i >= 2:
            pix = doc[i].get_pixmap(matrix=fitz.Matrix(2.2, 2.2), alpha=False)
            path = OUT / f"{prefix}_page{i+1}.png"
            pix.save(str(path))
            print(" page", path.name, pix.width, pix.height, flush=True)
        for j, img in enumerate(imgs):
            xref = img[0]
            try:
                d = doc.extract_image(xref)
            except Exception as e:
                print("  fail", e, flush=True)
                continue
            p = OUT / f"{prefix}_full_p{i+1}_img{j}.{d['ext']}"
            p.write_bytes(d["image"])
            print(" ", p.name, len(d["image"]), d.get("width"), d.get("height"), flush=True)
    doc.close()

# SciRep Fig2 full-size alternate
import urllib.request

urls = [
    (
        "https://media.springernature.com/full/springer-static/image/art%3A10.1038%2Fs41598-024-63302-6/MediaObjects/41598_2024_63302_Fig2_HTML.png",
        "scirep_fig2_full.png",
    ),
    (
        "https://media.springernature.com/lw685/springer-static/image/art%3A10.1038%2Fs41598-024-63302-6/MediaObjects/41598_2024_63302_Fig2_HTML.png",
        "scirep_fig2_lw685.png",
    ),
]
for url, name in urls:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        (OUT / name).write_bytes(data)
        print(name, len(data), flush=True)
    except Exception as e:
        print("fail", name, e, flush=True)
