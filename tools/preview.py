"""
Render small PNG previews of a book so people (and the critic agents) can look at it.

Usage:  python tools/preview.py books/<book-id>
Writes  books/<id>/preview/cover.png and books/<id>/preview/interior_sheet.png (contact sheet)
"""

import pathlib
import sys

import pymupdf as fitz
from PIL import Image


def main(book_dir):
    d = pathlib.Path(book_dir)
    out = d / "preview"
    out.mkdir(exist_ok=True)

    cover = d / "cover.pdf"
    if cover.exists():
        doc = fitz.open(cover)
        doc[0].get_pixmap(dpi=70).save(out / "cover.png")
        print(f"saved {out / 'cover.png'}")

    interior = d / "interior.pdf"
    if interior.exists():
        doc = fitz.open(interior)
        thumbs = []
        for page in doc:
            pix = page.get_pixmap(dpi=28)
            thumbs.append(Image.frombytes("RGB", (pix.width, pix.height), pix.samples))
        cols = 6
        tw, th = thumbs[0].size
        pad = 8
        rows = (len(thumbs) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + pad) + pad, rows * (th + pad) + pad), (210, 205, 195))
        for i, t in enumerate(thumbs):
            sheet.paste(t, (pad + (i % cols) * (tw + pad), pad + (i // cols) * (th + pad)))
        sheet.save(out / "interior_sheet.png")
        print(f"saved {out / 'interior_sheet.png'} ({len(thumbs)} pages)")

        # Picture books: one readable image per finished story page, for the Page Check agent
        import json
        rep = d / "build_report.json"
        if rep.exists():
            report = json.loads(rep.read_text(encoding="utf-8-sig"))
            last_story = 0
            for a in report.get("art", []):
                if "story_page" in a:
                    p = out / f"page_{a['story_page']:02d}.png"
                    doc[a["page"] - 1].get_pixmap(dpi=80).save(p)
                    last_story = max(last_story, a["page"])
                    print(f"saved {p}")
            # every page after the story (back matter) too, so Page Check sees them all
            if last_story:
                for old in out.glob("extra_*.png"):
                    old.unlink()
                for k, i in enumerate(range(last_story, len(doc)), 1):
                    p = out / f"extra_{k:02d}.png"
                    doc[i].get_pixmap(dpi=60).save(p)
                print(f"saved {len(doc) - last_story} back-page previews (extra_NN.png)")


if __name__ == "__main__":
    main(sys.argv[1])
