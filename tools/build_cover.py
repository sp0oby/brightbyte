"""
Build the full-wrap KDP paperback cover (back + spine + front) as cover.pdf.

Usage:  python tools/build_cover.py books/<book-id>

Needs   book.json  (title, subtitle, author, blurb, back_heading, cover_art, pages, optional "ages")
        build_report.json  (page_count, from build_coloring_interior.py)
Writes  cover.pdf and adds cover facts to build_report.json

FRONT: full-bleed art, title sticker, round "N pages to color / ages" badge, publisher pill.
BACK:  heading, blurb, "Inside this book" strip of 3 sample pages, fact chips, mission line,
       clear barcode box.  SPINE: brand color; title text only at 79+ pages (KDP rule).
KDP math: width = bleed + back + spine + front + bleed; height = trim + 2 x bleed.
Spine (white paper, black-and-white interior) = pages x 0.002252 in.
"""

import json
import pathlib
import sys

from PIL import Image, ImageOps
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from book_specs import spec_for
from fonts import BODY, BODY_BOLD, DISPLAY

BRAND_ART = pathlib.Path(__file__).resolve().parent.parent / "brand" / "art"
TRIM_W, TRIM_H = 8.5, 11.0
BLEED = 0.125
SPINE_PER_PAGE = 0.002252
SAFE = 0.3                      # keep text this far inside the trim edge
SPINE_TEXT_MIN_PAGES = 79
CREAM = (1.0, 0.965, 0.90)
INK = (0.13, 0.10, 0.08)
MINT = (0.08, 0.76, 0.60)
GRAPE = (0.55, 0.36, 0.96)
GOLD = (1.0, 0.75, 0.18)
WHITE = (1, 1, 1)


def sticker(c, x, y, w, h, radius=16, shadow=6, fill=CREAM, line=3):
    """Brand 'sticker' panel: filled, thick ink outline, offset ink shadow."""
    c.setFillColorRGB(*INK)
    c.roundRect(x + shadow, y - shadow, w, h, radius, stroke=0, fill=1)
    c.setFillColorRGB(*fill)
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(line)
    c.roundRect(x, y, w, h, radius, stroke=1, fill=1)


def round_badge(c, cx, cy, r, lines):
    """Round gold sticker badge with stacked text lines [(text, font, size), ...]."""
    c.setFillColorRGB(*INK)
    c.circle(cx + 5, cy - 5, r, stroke=0, fill=1)
    c.setFillColorRGB(*GOLD)
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(3)
    c.circle(cx, cy, r, stroke=1, fill=1)
    total = sum(s * 1.05 for _, _, s in lines)
    y = cy + total / 2
    c.setFillColorRGB(*INK)
    for text, font, size in lines:
        y -= size * 1.05
        c.setFont(font, size)
        c.drawCentredString(cx, y + size * 0.22, text)


def pill(c, cx, y, text, font=BODY_BOLD, size=12, fill=WHITE):
    w = c.stringWidth(text, font, size) + 28
    sticker(c, cx - w / 2, y, w, size + 16, radius=(size + 16) / 2, shadow=3, fill=fill, line=2)
    c.setFillColorRGB(*INK)
    c.setFont(font, size)
    c.drawCentredString(cx, y + 9, text)
    return w


def lineart_thumb(src, out, w_in, h_in):
    im = Image.open(src).convert("L")
    im = ImageOps.contain(im, (int(w_in * 300), int(h_in * 300)), Image.LANCZOS)
    im = im.point(lambda v: 255 if v > 165 else 0).convert("RGB")
    canvas_img = Image.new("RGB", (int(w_in * 300), int(h_in * 300)), "white")
    canvas_img.paste(im, ((canvas_img.width - im.width) // 2, (canvas_img.height - im.height) // 2))
    canvas_img.save(out, quality=92, dpi=(300, 300))
    return out


def color_thumb(src, out, w_in, h_in, text_position=None):
    """Picture-book sample: drop the calm third left empty for words, keep the action."""
    im = Image.open(src).convert("RGB")
    W, H = im.size
    if text_position == "bottom":
        im = im.crop((0, 0, W, int(H * 0.68)))
    elif text_position == "top":
        im = im.crop((0, int(H * 0.32), W, H))
    im = ImageOps.fit(im, (int(w_in * 300), int(h_in * 300)), Image.LANCZOS)
    im.save(out, quality=92, dpi=(300, 300))
    return out


def main(book_dir):
    global TRIM_W, TRIM_H, SPINE_PER_PAGE
    d = pathlib.Path(book_dir)
    book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
    spec = spec_for(book)                     # coloring 8.5x11 B&W  |  picture 8.5x8.5 color
    TRIM_W, TRIM_H, SPINE_PER_PAGE = spec["trim_w"], spec["trim_h"], spec["spine_per_page"]
    report_path = d / "build_report.json"
    report = json.loads(report_path.read_text(encoding="utf-8-sig"))
    pages = report["page_count"]
    color_pages = book.get("pages", [])
    ages = book.get("ages", "Ages 3–8")
    spine = round(pages * SPINE_PER_PAGE, 4)
    W = BLEED + TRIM_W + spine + TRIM_W + BLEED
    H = TRIM_H + 2 * BLEED
    back_x = BLEED                           # left edge of the back cover's trim area
    spine_x = BLEED + TRIM_W
    front_x = spine_x + spine                # left edge of the front cover's trim area
    front_w_bleed = TRIM_W + BLEED
    work = d / "print"
    work.mkdir(exist_ok=True)

    # initialFontName: otherwise the page silently references un-embedded Helvetica (KDP rejects)
    c = canvas.Canvas(str(d / "cover.pdf"), pagesize=(W * inch, H * inch), initialFontName=BODY)
    c.setTitle(f"{book['title']} cover")
    c.setFillColorRGB(*CREAM)
    c.rect(0, 0, W * inch, H * inch, stroke=0, fill=1)

    # ---------------- FRONT ----------------
    art = Image.open(d / book["cover_art"]).convert("RGB")
    src_w, src_h = art.size
    art = ImageOps.fit(art, (int(front_w_bleed * 300), int(H * 300)), Image.LANCZOS, centering=(0.5, 0.5))
    art_path = work / "cover_front_print.jpg"
    art.save(art_path, quality=95, dpi=(300, 300))
    c.drawImage(ImageReader(str(art_path)), front_x * inch, 0, width=front_w_bleed * inch, height=H * inch)
    native_dpi = round(min(src_w / front_w_bleed, src_h / H))

    if not book.get("title_in_art"):
        draw_typeset_front(c, book, front_x, color_pages, ages)

    finish_spine_and_back(c, d, book, report, report_path, pages, spine, W, H, back_x, spine_x,
                          color_pages, ages, native_dpi, work)


def draw_typeset_front(c, book, front_x, color_pages, ages):
    """Fallback when the art has no lettered title: title sticker, badge, pills."""
    tx, tw = (front_x + SAFE) * inch, (TRIM_W - 2 * SAFE) * inch
    title_lines = simpleSplit(book["title"], DISPLAY, 44, tw - 0.5 * inch)
    sub_lines = simpleSplit(book.get("subtitle", ""), BODY_BOLD, 17, tw - 0.6 * inch) if book.get("subtitle") else []
    box_h = 0.35 * inch + len(title_lines) * 50 + len(sub_lines) * 22 + 0.25 * inch
    top = (BLEED + TRIM_H - SAFE) * inch
    sticker(c, tx, top - box_h, tw, box_h)
    yy = top - 0.3 * inch - 36
    c.setFillColorRGB(*INK)
    for line in title_lines:
        c.setFont(DISPLAY, 44)
        c.drawCentredString(tx + tw / 2, yy, line)
        yy -= 50
    c.setFillColorRGB(*GRAPE)
    for line in sub_lines:
        c.setFont(BODY_BOLD, 17)
        c.drawCentredString(tx + tw / 2, yy + 14, line)
        yy -= 22

    # round badge, tucked under the title's bottom-right corner
    if color_pages:
        r = 0.72 * inch
        cx = (front_x + TRIM_W - SAFE) * inch - r - 4
        cy = top - box_h - r * 0.55
        round_badge(c, cx, cy, r, [(str(len(color_pages)), DISPLAY, 34),
                                   ("PAGES TO", BODY_BOLD, 10.5), ("COLOR!", BODY_BOLD, 10.5)])

    # bottom: age pill + publisher pill
    by = (BLEED + SAFE) * inch
    pill(c, (front_x + TRIM_W / 2) * inch, by, book.get("author", "Brightbyte Books"), size=13)
    pill(c, (front_x + SAFE) * inch + 0.75 * inch, by + 0.55 * inch, ages, font=DISPLAY, size=13, fill=GOLD)


def finish_spine_and_back(c, d, book, report, report_path, pages, spine, W, H, back_x, spine_x,
                          color_pages, ages, native_dpi, work):
    # ---------------- SPINE ----------------
    c.setFillColorRGB(*MINT)
    c.rect(spine_x * inch, 0, spine * inch, H * inch, stroke=0, fill=1)
    if pages >= SPINE_TEXT_MIN_PAGES:
        c.saveState()
        c.translate((spine_x + spine / 2) * inch, (H / 2) * inch)
        c.rotate(-90)
        c.setFillColorRGB(*INK)
        c.setFont(DISPLAY, min(14, spine * 72 * 0.6))
        c.drawCentredString(0, -4, book["title"])
        c.restoreState()

    # ---------------- BACK ----------------
    # Calm, book-like back: heading, blurb, sample pages, one plain line of facts. No chips/taglines.
    bx, bw = (back_x + SAFE + 0.15) * inch, (TRIM_W - 2 * SAFE - 0.3) * inch
    yy = (BLEED + TRIM_H - SAFE - 0.45) * inch
    c.setFillColorRGB(*INK)
    c.setFont(DISPLAY, 32)
    c.drawString(bx, yy, book.get("back_heading", ""))
    yy -= 34
    for para in book.get("blurb", "").split("\n"):
        if not para.strip():
            continue
        for line in simpleSplit(para.strip(), BODY, 14.5, bw):
            c.setFont(BODY, 14.5)
            c.drawString(bx, yy, line)
            yy -= 21
        yy -= 9

    # inside-this-book strip: 3 sample pages (line art for coloring books, color for picture books)
    is_picture = bool(book.get("spreads"))
    aspect = spec_for(book)["thumb_aspect"]
    src_pages = book.get("spreads") if is_picture else color_pages
    samples = []
    if src_pages:
        idx = sorted({0, len(src_pages) // 2, len(src_pages) - 1})
        samples = [src_pages[i] for i in idx][:3]
    if samples:
        yy -= 4
        gap = 0.3 * inch
        tw_in = (bw - gap * (len(samples) - 1)) / len(samples) / inch
        th_in = min(tw_in * aspect, 3.0 if not is_picture else 2.1)
        tw_in = th_in / aspect
        row_w = len(samples) * tw_in * inch + gap * (len(samples) - 1)
        x0 = bx + (bw - row_w) / 2
        y0 = yy - th_in * inch
        tilts = [-2.5, 1.5, -1.0]
        for i, pg in enumerate(samples):
            if is_picture:
                thumb = color_thumb(d / pg["file"], work / f"back_sample_{i}.jpg", tw_in, th_in,
                                    pg.get("text_position"))
            else:
                thumb = lineart_thumb(d / pg["file"], work / f"back_sample_{i}.jpg", tw_in, th_in)
            x = x0 + i * (tw_in * inch + gap)
            c.saveState()
            c.translate(x + tw_in * inch / 2, y0 + th_in * inch / 2)
            c.rotate(tilts[i % 3])
            w, h = tw_in * inch, th_in * inch
            sticker(c, -w / 2, -h / 2, w, h, radius=8, shadow=4, fill=WHITE, line=2.5)
            c.drawImage(ImageReader(str(thumb)), -w / 2 + 5, -h / 2 + 5, width=w - 10, height=h - 10)
            c.restoreState()
        yy = y0 - 0.35 * inch

    # one plain line of facts
    facts = ages + ("  ·  A Pip and Remi story" if is_picture else
                    (f"  ·  {len(color_pages)} pages to color" if color_pages else ""))
    c.setFillColorRGB(*INK)
    c.setFont(BODY_BOLD, 13)
    c.drawString(bx, yy, facts)
    yy -= 22
    if book.get("mission_line"):        # optional; off by default (reads like marketing)
        for line in simpleSplit(book["mission_line"], BODY, 12, bw - 2.3 * inch):
            c.setFont(BODY, 12)
            c.drawString(bx, yy, line)
            yy -= 17

    # barcode area (KDP prints the barcode here; keep it clear): 2 x 1.2 in, bottom right
    bc_w, bc_h = 2.0 * inch, 1.2 * inch
    bc_x = (back_x + TRIM_W - SAFE) * inch - bc_w
    bc_y = (BLEED + SAFE) * inch
    c.setFillColorRGB(*WHITE)
    c.rect(bc_x, bc_y, bc_w, bc_h, stroke=0, fill=1)
    # Pip spot illustration bottom-left (brand asset, reused on every back cover) + publisher name
    spot = BRAND_ART / "pip_spot_color.png"
    name_x = bx
    floor = (BLEED + SAFE) * inch
    spot_h = min(2.9 * inch, yy - 14 - floor)
    if spot.exists() and spot_h > 1.0 * inch:
        sw, sh = Image.open(spot).size
        spot_w = spot_h * sw / sh
        c.drawImage(ImageReader(str(spot)), bx - 6, floor, width=spot_w, height=spot_h, mask="auto")
        name_x = bx + spot_w + 0.15 * inch
    c.setFillColorRGB(*INK)
    c.setFont(DISPLAY, 17)
    c.drawString(name_x, bc_y + 10, book.get("author", "Brightbyte Books"))

    c.save()
    report["cover"] = {
        "width_in": round(W, 4), "height_in": round(H, 4), "spine_in": spine,
        "spine_text": pages >= SPINE_TEXT_MIN_PAGES, "front_art_native_dpi": native_dpi,
    }
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"cover.pdf: {W:.3f} x {H:.3f} in, spine {spine} in "
          f"({'with' if pages >= SPINE_TEXT_MIN_PAGES else 'no'} spine text), front art {native_dpi} dpi native")


if __name__ == "__main__":
    main(sys.argv[1])
