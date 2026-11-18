"""
Build a KDP-ready COLORING BOOK interior: 8.5 x 11 in, no bleed, single-sided pages.

Usage:  python tools/build_coloring_interior.py books/<book-id>

Reads   books/<id>/book.json  ({"title", "subtitle", "author", "pages": [{"file", "caption", "idea", "ask"}]})
        brand/art/*_line.png  (reusable Pip line art)
Writes  books/<id>/interior.pdf, books/<id>/build_report.json, books/<id>/print/*_print.png

Book order:
  title page (Pip waving)  ·  copyright  ·  "This book belongs to" (Pip holds the sign)  ·  blank
  each coloring page on a right-hand page with a "Pip says" caption, its back a color-test page
  activity pages (Pip peeking) only if needed to reach the 24-page KDP minimum
  "For grown-ups": what each machine is doing + a question to ask while they color
"""

import json
import math
import pathlib
import sys

from PIL import Image, ImageOps
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from fonts import BODY, BODY_BOLD, DISPLAY

ART = pathlib.Path(__file__).resolve().parent.parent / "brand" / "art"
PAGE_W, PAGE_H = 8.5 * inch, 11 * inch
OUTER, INNER, TOP, BOTTOM = 0.5 * inch, 0.75 * inch, 0.55 * inch, 0.55 * inch
CAPTION_H = 1.15 * inch
DPI = 300
MIN_PAGES = 24
INK = (0.13, 0.10, 0.08)
SOFT = (0.40, 0.36, 0.30)

ACTIVITIES = [
    ("Draw a robot that helps you.", "What's its name? What job does it do all day?"),
    ("Invent a gadget for Pip.", "What does it do? Who would use it?"),
    ("Teach a machine something.", "Draw the pictures you'd show it so it learns."),
    ("Map your room like a robot vacuum.", "Draw it from above. Where's your bed?"),
]


def live_box(page_no):
    """Odd pages are right-hand pages, so the gutter (inner margin) is on the left."""
    left = INNER if page_no % 2 == 1 else OUTER
    right = OUTER if page_no % 2 == 1 else INNER
    return left, BOTTOM, PAGE_W - left - right, PAGE_H - TOP - BOTTOM


def prep_lineart(src, max_w_pt, max_h_pt, out_dir, name=None):
    """Scale to 300 dpi for the space available and force pure black-and-white for crisp lines."""
    im = Image.open(src).convert("L")
    src_w, src_h = im.size
    target = (int(max_w_pt / 72 * DPI), int(max_h_pt / 72 * DPI))
    im = ImageOps.contain(im, target, Image.LANCZOS)
    im = im.point(lambda v: 255 if v > 165 else 0)
    out = out_dir / ((name or pathlib.Path(src).stem) + "_print.png")
    im.save(out, dpi=(DPI, DPI))
    native_dpi = min(src_w / (im.size[0] / DPI), src_h / (im.size[1] / DPI))
    return out, im.size, round(native_dpi)


def place_art(c, src, x, y, w, h, work, name=None, anchor="center"):
    """Draw line art inside a box (x, y = bottom-left). Returns (drawn_w, drawn_h, left, bottom)."""
    out, (pw, ph), _ = prep_lineart(src, w, h, work, name)
    dw, dh = pw / DPI * 72, ph / DPI * 72
    left = x + (w - dw) / 2
    bottom = y + (h - dh) / 2 if anchor == "center" else (y if anchor == "bottom" else y + h - dh)
    c.drawImage(ImageReader(str(out)), left, bottom, width=dw, height=dh)
    return dw, dh, left, bottom


def centered(c, lines, font, size, x_mid, y_top, leading=1.25, color=INK):
    c.setFont(font, size)
    c.setFillColorRGB(*color)
    y = y_top
    for line in lines:
        c.drawCentredString(x_mid, y, line)
        y -= size * leading
    return y


def wrap(text, font, size, width):
    return simpleSplit(text, font, size, width)


def pip_says(c, x, y, w, h, text, work):
    """Outlined speech-bubble strip with Pip's head icon (kids can color it too)."""
    c.setStrokeColorRGB(*INK)
    c.setLineWidth(2)
    c.roundRect(x, y, w, h, 16, stroke=1, fill=0)
    icon = ART / "pip_head_line.png"
    text_x = x + 18
    if icon.exists():
        dw, _, _, _ = place_art(c, icon, x + 10, y + 8, h - 16, h - 16, work, "icon_head")
        text_x = x + 10 + dw + 12
    tw = x + w - 18 - text_x
    size = 14
    lines = wrap(text, BODY, size, tw)
    while len(lines) > 3 and size > 11:
        size -= 1
        lines = wrap(text, BODY, size, tw)
    block = len(lines) * size * 1.3
    yy = y + h / 2 + block / 2 - size
    c.setFillColorRGB(*INK)
    for line in lines:
        c.setFont(BODY, size)
        c.drawString(text_x, yy, line)
        yy -= size * 1.3


def main(book_dir):
    book_dir = pathlib.Path(book_dir)
    book = json.loads((book_dir / "book.json").read_text(encoding="utf-8-sig"))
    pages = book["pages"]
    work = book_dir / "print"
    work.mkdir(exist_ok=True)

    # initialFontName: otherwise every page silently references un-embedded Helvetica (KDP rejects)
    c = canvas.Canvas(str(book_dir / "interior.pdf"), pagesize=(PAGE_W, PAGE_H), initialFontName=BODY)
    c.setTitle(book["title"])
    c.setAuthor(book.get("author", "Brightbyte Books"))
    state = {"n": 0}
    report = {"art": []}

    def finish_page():
        c.showPage()
        state["n"] += 1

    def page_no():
        return state["n"] + 1

    # 1. Title page: title + Pip waving (colorable)
    x, y, w, h = live_box(page_no())
    mid = x + w / 2
    yy = centered(c, wrap(book["title"], DISPLAY, 44, w), DISPLAY, 44, mid, y + h - 0.6 * inch)
    if book.get("subtitle"):
        yy = centered(c, [book["subtitle"]], BODY, 18, mid, yy - 4, color=SOFT)
    art = ART / "pip_wave_line.png"
    if art.exists():
        place_art(c, art, x + w * 0.15, y + 0.8 * inch, w * 0.7, yy - (y + 0.8 * inch) - 0.3 * inch, work, "title_pip")
    centered(c, [book.get("author", "Brightbyte Books")], DISPLAY, 15, mid, y + 0.3 * inch)
    finish_page()

    # 2. Copyright page
    x, y, w, h = live_box(page_no())
    year = book.get("year", "2026")
    notes = [
        book["title"],
        f"Copyright © {year} {book.get('author', 'Brightbyte Books')}. All rights reserved.",
        "Illustrations were made with the help of AI tools and checked by people.",
        "Please don't copy this book, except the pages you color. Those are yours.",
    ]
    yy = y + 1.4 * inch
    c.setFillColorRGB(*SOFT)
    for line in notes:
        for part in wrap(line, BODY, 10, w):
            c.setFont(BODY, 10)
            c.drawString(x, yy, part)
            yy -= 14
    finish_page()

    # 3. This book belongs to: Pip holds up a blank sign for the name
    x, y, w, h = live_box(page_no())
    mid = x + w / 2
    centered(c, ["This book belongs to"], DISPLAY, 34, mid, y + h - 0.5 * inch)
    centered(c, ["Write your name on Pip's sign."], BODY, 14, mid, y + h - 0.95 * inch, color=SOFT)
    art = ART / "pip_sign_line.png"
    if art.exists():
        place_art(c, art, x, y + 0.2 * inch, w, h - 1.5 * inch, work, "sign_pip")
    else:
        c.setLineWidth(2)
        c.line(x + w * 0.12, y + h * 0.5, x + w * 0.88, y + h * 0.5)
    finish_page()

    # 4. Blank back
    finish_page()

    # 5. Coloring pages (right-hand) + color-test backs
    for i, pg in enumerate(pages, 1):
        x, y, w, h = live_box(page_no())
        art_h = h - CAPTION_H - 0.15 * inch
        out, (pw, ph), native = prep_lineart(book_dir / pg["file"], w, art_h, work)
        img_w, img_h = pw / DPI * 72, ph / DPI * 72
        c.drawImage(ImageReader(str(out)), x + (w - img_w) / 2, y + CAPTION_H + 0.15 * inch + (art_h - img_h) / 2,
                    width=img_w, height=img_h)
        cap = pg.get("caption", "").strip()
        if cap:
            pip_says(c, x + 0.1 * inch, y, w - 0.2 * inch, CAPTION_H, cap, work)
        report["art"].append({"page": state["n"] + 1, "file": pg["file"], "native_dpi": native})
        finish_page()

        # back: color-test swatches (markers can bleed through; this page is for testing them)
        x, y, w, h = live_box(page_no())
        mid = x + w / 2
        centered(c, ["Test your colors here"], DISPLAY, 20, mid, y + 2.3 * inch, color=SOFT)
        r = 0.33 * inch
        n = 6
        gap = (w - 2 * r * n) / (n + 1)
        for k in range(n):
            c.setStrokeColorRGB(*SOFT)
            c.setLineWidth(1.6)
            c.circle(x + gap + r + k * (2 * r + gap), y + 1.35 * inch, r, stroke=1, fill=0)
        finish_page()

    # 6. Activity pages only if needed for the 24-page KDP minimum (keep 2 for grown-ups + back)
    needed = max(0, MIN_PAGES - (state["n"] + 2))
    for k in range(math.ceil(needed / 2)):
        title, prompt = ACTIVITIES[k % len(ACTIVITIES)]
        x, y, w, h = live_box(page_no())
        mid = x + w / 2
        centered(c, [title], DISPLAY, 26, mid, y + h - 0.3 * inch)
        centered(c, wrap(prompt, BODY, 15, w), BODY, 15, mid, y + h - 0.8 * inch, color=SOFT)
        frame_top = y + h - 2.0 * inch          # leaves room for the title, prompt and peeking Pip
        c.setStrokeColorRGB(*INK)
        c.setLineWidth(3)
        c.roundRect(x + 0.1 * inch, y + 0.1 * inch, w - 0.2 * inch, frame_top - y - 0.1 * inch, 18)
        peek = ART / "pip_peek_line.png"
        if peek.exists():
            pw_ = 1.6 * inch
            place_art(c, peek, x + w - pw_ - 0.35 * inch, frame_top - 0.1 * inch, pw_, 0.9 * inch, work,
                      "peek_pip", anchor="bottom")
        finish_page()
        finish_page()

    # 7. For grown-ups: what each machine is doing + a question to ask
    x, y, w, h = live_box(page_no())
    yy = centered(c, ["For grown-ups"], DISPLAY, 28, x + w / 2, y + h - 0.15 * inch)
    intro = ("Every picture in this book shows a machine your kid already meets, doing a small piece of "
             "AI. Here's what's going on in each one, and a question to ask while they color.")
    yy = centered(c, wrap(intro, BODY, 12.5, w * 0.9), BODY, 12.5, x + w / 2, yy - 4, color=SOFT)
    yy -= 14
    size = 14 if len(pages) <= 8 else 12 if len(pages) <= 14 else 10 if len(pages) <= 24 else 9
    lead = size * 1.32
    for i, pg in enumerate(pages, 1):
        idea = pg.get("idea") or pg.get("caption", "")
        ask = pg.get("ask", "")
        need = (len(wrap(idea, BODY, size, w - 0.35 * inch)) + (len(wrap(ask, BODY, size, w - 0.35 * inch)) if ask else 0)) * lead + 10
        if yy - need < y:
            c.setFont(BODY, size)
            c.setFillColorRGB(*SOFT)
            c.drawString(x, yy, f"(and {len(pages) - i + 1} more, one for each page)")
            break
        c.setFillColorRGB(*INK)
        c.setFont(DISPLAY, size + 2)
        c.drawString(x, yy, f"{i}")
        for part in wrap(idea, BODY, size, w - 0.35 * inch):
            c.setFont(BODY, size)
            c.setFillColorRGB(*INK)
            c.drawString(x + 0.35 * inch, yy, part)
            yy -= lead
        if ask:
            for j, part in enumerate(wrap("Ask: " + ask, BODY, size, w - 0.35 * inch)):
                if j == 0:
                    c.setFont(BODY_BOLD, size)
                    c.setFillColorRGB(*SOFT)
                    c.drawString(x + 0.35 * inch, yy, "Ask:")
                    c.setFont(BODY, size)
                    c.drawString(x + 0.35 * inch + c.stringWidth("Ask: ", BODY_BOLD, size), yy, part[5:])
                else:
                    c.setFont(BODY, size)
                    c.drawString(x + 0.35 * inch, yy, part)
                yy -= lead
        yy -= 10
    finish_page()

    if state["n"] % 2 == 1:
        finish_page()  # end on an even page

    c.save()
    report.update({
        "page_count": state["n"],
        "trim": "8.5x11",
        "bleed": False,
        "interior": "black-and-white",
        "coloring_pages": len(pages),
        "min_native_dpi": min((a["native_dpi"] for a in report["art"]), default=None),
    })
    (book_dir / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"interior.pdf: {state['n']} pages, {len(pages)} coloring pages, "
          f"lowest native art resolution {report['min_native_dpi']} dpi (printed at 300 dpi)")


if __name__ == "__main__":
    main(sys.argv[1])
