"""Make a picture book's Kindle eBook files from its finished print interior.

    python tools/build_ebook.py books/<book>

Writes BOOK/ebook/:
  ebook.pdf   square pages without bleed, ready to import into Amazon's free Kindle Create
              ("Comics / Kids' Books / fixed layout" → import PDF). Keeps the front matter, every
              story page and the back pages that work on a screen (The End, grown-ups, words to
              know, try it at home, meet Pip and Remi); drops coloring, drawing and blank pages.
  cover.jpg   the front cover, 2560 x 2560, for KDP's eBook cover upload.
  pages/      the same pages as JPGs (handy for Kindle Create's "folder of images" import).
It keeps the file small on purpose: Amazon charges a delivery fee per MB on 70%-royalty eBooks.
"""
import json
import pathlib
import sys

import pymupdf as fitz
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from book_specs import BLEED, SPECS  # noqa: E402

KEEP_BACK = {"the_end", "grownups", "words", "try_it", "meet"}
PX = 1280          # page width/height in pixels (sharp on tablets, small files)
QUALITY = 78


def main(book_dir):
    d = pathlib.Path(book_dir)
    book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
    report = json.loads((d / "build_report.json").read_text(encoding="utf-8-sig"))
    if report.get("product") != "picture":
        sys.exit("eBooks are only made for picture books (coloring books stay paperback-only).")
    spec = SPECS["picture"]
    total, story, back = report["page_count"], report["story_pages"], report["backmatter"]
    front = total - story - len(back)
    keep = list(range(1, front + story + 1))                                   # front matter + story
    keep += [front + story + 1 + i for i, kind in enumerate(back) if kind in KEEP_BACK]

    out = d / "ebook"
    pages_dir = out / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    for old in pages_dir.glob("*.jpg"):
        old.unlink()

    src = fitz.open(d / "interior.pdf")
    trim_w, trim_h = spec["trim_w"] * 72, spec["trim_h"] * 72
    files = []
    for n, page_no in enumerate(keep, 1):
        page = src[page_no - 1]
        x0 = 0 if page_no % 2 == 1 else BLEED * 72          # bleed sits on the outside edge only
        y0 = (page.rect.height - trim_h) / 2
        clip = fitz.Rect(x0, y0, x0 + trim_w, y0 + trim_h)
        pix = page.get_pixmap(clip=clip, matrix=fitz.Matrix(PX / trim_w, PX / trim_w), alpha=False)
        f = pages_dir / f"{n:02d}.jpg"
        Image.frombytes("RGB", (pix.width, pix.height), pix.samples).resize((PX, PX), Image.LANCZOS).save(f, "JPEG", quality=QUALITY, optimize=True, progressive=True)
        files.append(f)

    doc = fitz.open()
    for f in files:
        pg = doc.new_page(width=trim_w, height=trim_h)
        pg.insert_image(pg.rect, filename=str(f))
    doc.save(out / "ebook.pdf", deflate=True, garbage=3)

    cover = Image.open(d / book["cover_art"]).convert("RGB")
    side = min(cover.size)
    cover = cover.crop(((cover.width - side) // 2, (cover.height - side) // 2,
                        (cover.width + side) // 2, (cover.height + side) // 2)).resize((2560, 2560), Image.LANCZOS)
    cover.save(out / "cover.jpg", "JPEG", quality=90, optimize=True)

    mb = (out / "ebook.pdf").stat().st_size / 1e6
    print(f"ebook.pdf: {len(files)} pages (kept {front} front, {story} story, "
          f"{len(keep) - front - story} back; dropped {len(back) - (len(keep) - front - story)} print-only pages), "
          f"{mb:.1f} MB")
    print(f"cover.jpg: 2560x2560, {(out / 'cover.jpg').stat().st_size / 1e6:.1f} MB")
    if mb > 8:
        print("WARNING: over 8 MB; Amazon's 70%-royalty delivery fee grows with size. Lower PX or QUALITY.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
