"""
Build a KDP-ready PICTURE BOOK interior: 8.5 x 8.5 in trim, premium color, full bleed.

Usage:  python tools/build_picture_interior.py books/<book-id>

Reads   books/<id>/book.json
          {"title", "subtitle", "author", "ages", "dedication",
           "spreads": [{"file": "art/01.png", "text": "...", "text_position": "top"|"bottom"}],
           "grownups": {"idea": "...", "asks": ["...", "..."]}}
        brand/art/  (Pip spot + line art)
Writes  interior.pdf, build_report.json, print/*.jpg

Every story page = one full-bleed illustration with the words in a soft cream panel placed where the
art director left calm space. Bleed: KDP adds 0.125 in to the outside edge, top and bottom; odd
(right-hand) pages bleed on the right, even (left-hand) pages on the left.
"""

import json
import pathlib
import sys

from PIL import Image, ImageOps
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from book_specs import BLEED, SPECS, interior_page_size
from fonts import BODY, BODY_BOLD, DISPLAY, STORY, TYPO

ART = pathlib.Path(__file__).resolve().parent.parent / "brand" / "art"
SPEC = SPECS["picture"]
PW_IN, PH_IN = interior_page_size(SPEC)
PAGE_W, PAGE_H = PW_IN * inch, PH_IN * inch
TRIM_W, TRIM_H = SPEC["trim_w"] * inch, SPEC["trim_h"] * inch
SAFE_OUT, SAFE_GUTTER = 0.5 * inch, 0.65 * inch      # keep words well inside the trim
MIN_PAGES = 24
INK = (0.13, 0.10, 0.08)
SOFT = (0.40, 0.36, 0.30)
CREAM = (1.0, 0.965, 0.90)
TEXT_SIZE = 19


def brand_site():
    """brand/site.json (the website address), or {} if the brand has no website yet."""
    p = ART.parent / "site.json"
    try:
        return json.loads(p.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}


def trim_box(page_no):
    """(x, y, w, h) of the TRIMMED page inside the bleed page. Odd = right-hand page."""
    x = 0 if page_no % 2 == 1 else BLEED * inch
    return x, BLEED * inch, TRIM_W, TRIM_H


def live_box(page_no):
    x, y, w, h = trim_box(page_no)
    left = SAFE_GUTTER if page_no % 2 == 1 else SAFE_OUT
    right = SAFE_OUT if page_no % 2 == 1 else SAFE_GUTTER
    return x + left, y + SAFE_OUT, w - left - right, h - 2 * SAFE_OUT


def full_bleed(c, src, work, name):
    """Cover-fit the art over the whole page, bleed included. Returns native dpi."""
    im = Image.open(src).convert("RGB")
    sw, sh = im.size
    im = ImageOps.fit(im, (int(PW_IN * 300), int(PH_IN * 300)), Image.LANCZOS, centering=(0.5, 0.5))
    out = work / f"{name}.jpg"
    im.save(out, quality=93, dpi=(300, 300))
    c.drawImage(ImageReader(str(out)), 0, 0, width=PAGE_W, height=PAGE_H)
    return round(min(sw / PW_IN, sh / PH_IN))


def fill(c, color):
    c.setFillColorRGB(*color)
    c.rect(0, 0, PAGE_W, PAGE_H, stroke=0, fill=1)


def centered(c, lines, font, size, x_mid, y_top, leading=1.3, color=INK):
    c.setFont(font, size)
    c.setFillColorRGB(*color)
    y = y_top
    for line in lines:
        c.drawCentredString(x_mid, y, line)
        y -= size * leading
    return y


def smart_quotes(text):
    """Book typography: curly quotes and apostrophes instead of typewriter marks."""
    import re
    text = re.sub(r"(\w)'(\w)", "\\1\u2019\\2", text)          # don't, it's
    text = re.sub(r"(^|[\s(\[\u2014-])'", "\\1\u2018", text)  # opening single
    text = text.replace("'", "\u2019")                          # closing single / trailing apostrophe
    out, open_q = [], True
    for ch in text:
        if ch == '"':
            out.append("\u201c" if open_q else "\u201d")
            open_q = not open_q
        else:
            out.append(ch)
    return "".join(out)


def text_panel(c, page_no, text, position):
    """Brand story text on a soft cream fade at the top or bottom of the painting.
    Always the brand story font at the brand size (no shrinking). Returns (text_area_fraction, lines,
    overflow) so the build report can flag pages whose words are too long for the picture."""
    x, y, w, h = live_box(page_no)
    size, lead_k = TYPO["story_size_pt"], TYPO["story_leading"]
    text = smart_quotes(text)
    lines = []
    for para in text.split("\n"):
        if para.strip():
            lines += simpleSplit(para.strip(), STORY, size, w - 0.3 * inch)
    lead = size * lead_k
    block = len(lines) * lead
    edge = BLEED * inch + 0.45 * inch                 # page edge (incl. bleed) to the first/last line
    fade = 0.45 * inch
    solid = edge + block + 0.22 * inch                # cream behind the words
    band = solid + fade / 2                           # what actually hides art (the fade is see-through)
    steps = 40
    c.saveState()
    c.setFillColorRGB(*CREAM)
    if position == "top":
        c.setFillAlpha(0.88)
        c.rect(0, PAGE_H - solid, PAGE_W, solid, stroke=0, fill=1)
        for k in range(steps):                        # fade downward into the painting
            c.setFillAlpha(0.88 * (steps - k) / steps)
            c.rect(0, PAGE_H - solid - fade * (k + 1) / steps, PAGE_W, fade / steps + 0.5, stroke=0, fill=1)
        yy = PAGE_H - edge - size * 0.85
    else:
        c.setFillAlpha(0.88)
        c.rect(0, 0, PAGE_W, solid, stroke=0, fill=1)
        for k in range(steps):                        # fade upward into the painting
            c.setFillAlpha(0.88 * (steps - k) / steps)
            c.rect(0, solid + fade * k / steps, PAGE_W, fade / steps + 0.5, stroke=0, fill=1)
        yy = edge + block - size * 0.85
    c.restoreState()
    c.setFillColorRGB(*TYPO["story_color"])
    for line in lines:
        c.setFont(STORY, size)
        c.drawCentredString(x + w / 2, yy, line)
        yy -= lead
    frac = band / PAGE_H
    overflow = len(lines) > TYPO["story_max_lines"] or frac > TYPO["story_max_text_area"]
    return round(frac, 3), len(lines), overflow


def place_image(c, src, x, y, w, h, mask=None):
    iw, ih = Image.open(src).size
    s = min(w / iw, h / ih)
    dw, dh = iw * s, ih * s
    c.drawImage(ImageReader(str(src)), x + (w - dw) / 2, y + (h - dh) / 2, width=dw, height=dh, mask=mask)


def main(book_dir):
    d = pathlib.Path(book_dir)
    book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
    spreads = book["spreads"]
    work = d / "print"
    work.mkdir(exist_ok=True)
    c = canvas.Canvas(str(d / "interior.pdf"), pagesize=(PAGE_W, PAGE_H), initialFontName=BODY)
    c.setTitle(book["title"])
    c.setAuthor(book.get("author", "Brightbyte Books"))
    st = {"n": 0}
    report = {"art": []}

    def done():
        c.showPage()
        st["n"] += 1

    def pno():
        return st["n"] + 1

    # 1. Title page
    fill(c, CREAM)
    x, y, w, h = live_box(pno())
    yy = centered(c, simpleSplit(book["title"], DISPLAY, 40, w), DISPLAY, 40, x + w / 2, y + h - 0.35 * inch)
    if book.get("subtitle"):
        yy = centered(c, [book["subtitle"]], BODY, 17, x + w / 2, yy - 2, color=SOFT)
    spot = ART / "pip_spot_color.png"
    if spot.exists():
        place_image(c, spot, x, y + 0.55 * inch, w, yy - y - 0.9 * inch, mask="auto")
    centered(c, [book.get("author", "Brightbyte Books")], DISPLAY, 15, x + w / 2, y + 0.1 * inch)
    done()

    # 2. Copyright
    x, y, w, h = live_box(pno())
    notes = [book["title"],
             f"Copyright © {book.get('year', '2026')} {book.get('author', 'Brightbyte Books')}. All rights reserved.",
             "Words and pictures were made with the help of AI tools and checked by people.",
             "No part of this book may be copied without permission."]
    yy = y + 1.2 * inch
    c.setFillColorRGB(*SOFT)
    for line in notes:
        for part in simpleSplit(line, BODY, 9.5, w):
            c.setFont(BODY, 9.5)
            c.drawString(x, yy, part)
            yy -= 13
    done()

    # 3. Dedication
    x, y, w, h = live_box(pno())
    ded = book.get("dedication", "For every kid who asks how it works.")
    centered(c, simpleSplit(ded, BODY, 17, w * 0.7), BODY, 17, x + w / 2, y + h * 0.58, color=SOFT)
    done()

    # 4+. Story: one full-bleed illustration per page, words in a panel
    for i, sp in enumerate(spreads, 1):
        native = full_bleed(c, d / sp["file"], work, f"story_{i:02d}")
        entry = {"page": pno(), "story_page": i, "file": sp["file"], "native_dpi": native}
        if sp.get("text", "").strip():
            frac, nlines, over = text_panel(c, pno(), sp["text"].strip(), sp.get("text_position", "bottom"))
            entry.update({"text_area": frac, "text_lines": nlines, "text_overflow": over,
                          "words": len(sp["text"].split())})
        report["art"].append(entry)
        done()

    backmatter = []

    # The End
    fill(c, CREAM)
    x, y, w, h = live_box(pno())
    centered(c, ["The End"], DISPLAY, 44, x + w / 2, y + h - 0.5 * inch)
    both = ART / "pip_remi_spot_color.png"
    if both.exists():
        place_image(c, both, x, y + 0.2 * inch, w, h - 1.4 * inch, mask="auto")
    backmatter.append("the_end")
    done()

    # For grown-ups
    g = book.get("grownups", {})
    fill(c, CREAM)
    x, y, w, h = live_box(pno())
    yy = centered(c, ["For grown-ups"], DISPLAY, 28, x + w / 2, y + h - 0.2 * inch)
    yy -= 10
    gs = 15.5
    for part in simpleSplit(g.get("idea", ""), BODY, gs, w):
        c.setFont(BODY, gs)
        c.setFillColorRGB(*INK)
        c.drawString(x, yy, part)
        yy -= gs * 1.4
    if g.get("asks"):
        yy -= 12
        c.setFont(BODY_BOLD, gs + 1)
        c.drawString(x, yy, "Talk about it")
        yy -= gs * 1.5
        for q in g["asks"]:
            for j, part in enumerate(simpleSplit(q, BODY, gs, w - 0.3 * inch)):
                c.setFont(BODY, gs)
                if j == 0:
                    c.drawString(x, yy, "•")
                c.drawString(x + 0.3 * inch, yy, part)
                yy -= gs * 1.4
            yy -= 6
    backmatter.append("grownups")
    done()

    def heading(title, page_no, size=30):
        x, y, w, h = live_box(page_no)
        lines = simpleSplit(title, DISPLAY, size, w)
        return centered(c, lines, DISPLAY, size, x + w / 2, y + h - 0.2 * inch)

    # Words to know (this book's tech words, for kids)
    words = book.get("words") or []
    if words:
        fill(c, CREAM)
        x, y, w, h = live_box(pno())
        yy = heading("Words to know", pno()) - 14
        ws = 18 if len(words) <= 5 else 16
        for item in words[:6]:
            c.setFillColorRGB(*INK)
            c.setFont(DISPLAY, ws + 5)
            c.drawString(x, yy, item.get("word", ""))
            yy -= (ws + 5) * 1.25
            for part in simpleSplit(item.get("meaning", ""), BODY, ws, w):
                c.setFont(BODY, ws)
                c.drawString(x, yy, part)
                yy -= ws * 1.35
            yy -= ws * 0.9
        backmatter.append("words")
        done()

    # Try it at home (a safe activity tied to the AI idea)
    t = book.get("try_it") or {}
    if t.get("steps"):
        fill(c, CREAM)
        x, y, w, h = live_box(pno())
        yy = heading(t.get("title", "Try it at home"), pno()) - 14
        ts = 18 if len(t["steps"]) <= 5 else 16
        for n_, step in enumerate(t["steps"][:6], 1):
            lines = simpleSplit(step, BODY, ts, w - 0.5 * inch)
            c.setFillColorRGB(*INK)
            c.setFont(DISPLAY, ts + 4)
            c.drawString(x, yy, f"{n_}")
            for part in lines:
                c.setFont(BODY, ts)
                c.drawString(x + 0.5 * inch, yy, part)
                yy -= ts * 1.38
            yy -= ts * 0.7
        backmatter.append("try_it")
        done()

    # Color the story! (line-art versions of this book's own scenes)
    for k, cp in enumerate(book.get("coloring") or []):
        src = d / cp["file"]
        if not src.exists():
            continue
        x, y, w, h = live_box(pno())
        label = "Color the story!" + (f"  ·  page {cp['from_page']}" if cp.get("from_page") else "")
        top = heading(label, pno(), size=24)
        im = Image.open(src).convert("L")
        im = ImageOps.contain(im, (int(w / 72 * 300), int((top - y - 6) / 72 * 300)), Image.LANCZOS)
        im = im.point(lambda v: 255 if v > 165 else 0)
        out = work / f"color_story_{k:02d}.png"
        im.save(out, dpi=(300, 300))
        dw, dh = im.size[0] / 300 * 72, im.size[1] / 300 * 72
        c.drawImage(ImageReader(str(out)), x + (w - dw) / 2, y + (top - y - 6 - dh) / 2, width=dw, height=dh)
        backmatter.append(f"color:{cp['file']}")
        done()

    def draw_page(prompt, kind):
        x, y, w, h = live_box(pno())
        top = heading(prompt, pno(), size=26)
        frame_top = top - 0.85 * inch
        c.setStrokeColorRGB(*INK)
        c.setLineWidth(3)
        c.roundRect(x, y, w, frame_top - y, 18)
        peek = ART / "pip_peek_line.png"
        if peek.exists():                       # Pip peeks over the frame's top edge, below the heading
            pw_ = 1.5 * inch
            iw, ih = Image.open(peek).size
            ph_ = pw_ * ih / iw
            c.drawImage(ImageReader(str(peek)), x + w - pw_ - 0.3 * inch, frame_top - ph_ * 0.12,
                        width=pw_, height=ph_)
        backmatter.append(kind)
        done()

    # Drawing pages with prompts from this story
    for k, prompt in enumerate((book.get("draw_prompts") or [])[:3]):
        draw_page(prompt, f"draw:{k}")

    # Meet Pip and Remi
    fill(c, CREAM)
    x, y, w, h = live_box(pno())
    heading("Meet Pip and Remi", pno())
    bios = [(ART / "pip_spot_color.png", "Pip", "A little robot who loves questions more than answers. "
             "When he doesn't know something, he says so. Then he finds out."),
            (ART / "remi_spot_color.png", "Remi", "Six years old, curious about everything, and very good "
             "at spotting clues. He knows cables are a grown-up job.")]
    colw = (w - 0.4 * inch) / 2
    for k, (img, name, bio) in enumerate(bios):
        cx = x + k * (colw + 0.4 * inch)
        if img.exists():
            place_image(c, img, cx, y + 2.2 * inch, colw, h - 3.2 * inch, mask="auto")
        centered(c, [name], DISPLAY, 24, cx + colw / 2, y + 1.9 * inch)
        centered(c, simpleSplit(bio, BODY, 13.5, colw), BODY, 13.5, cx + colw / 2, y + 1.5 * inch, color=SOFT)
    site = brand_site()
    if site.get("display"):  # the free printables live on the brand website
        centered(c, [f"Free coloring pages and activities: {site['display']}{site.get('free_path', '/free')}"],
                 BODY_BOLD, 12, x + w / 2, y + 0.22 * inch, color=INK)
    backmatter.append("meet")
    done()

    # Still short of the KDP minimum? Two distinct creative pages, then (rarely) blank pages.
    if st["n"] < MIN_PAGES:
        x, y, w, h = live_box(pno())
        top = heading("Write your own Pip and Remi story", pno(), size=26)
        c.setStrokeColorRGB(0.75, 0.70, 0.62)
        c.setLineWidth(1)
        yy = top - 0.5 * inch
        while yy > y + 0.2 * inch:
            c.line(x, yy, x + w, yy)
            yy -= 0.5 * inch
        backmatter.append("write_story")
        done()
    if st["n"] < MIN_PAGES:
        draw_page("Now draw the cover for your story.", "draw_cover")
    blanks = 0
    while st["n"] < MIN_PAGES or st["n"] % 2 == 1:
        blanks += 1
        backmatter.append("blank")
        done()

    c.save()
    report["backmatter"] = backmatter
    report["blank_pages"] = blanks
    report.update({"product": "picture", "page_count": st["n"], "trim": "8.5x8.5", "bleed": True,
                   "interior": SPEC["interior"], "story_pages": len(spreads),
                   "min_native_dpi": min((a["native_dpi"] for a in report["art"]), default=None)})
    (d / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    over = [a for a in report["art"] if a.get("text_overflow")]
    report["text_overflow_pages"] = [a["story_page"] for a in over]
    (d / "build_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"interior.pdf: {st['n']} pages ({len(spreads)} story pages), 8.5x8.5 with bleed, "
          f"lowest native art resolution {report['min_native_dpi']} dpi")
    for a in over:
        print(f"  TOO MUCH TEXT on story page {a['story_page']}: {a['words']} words, {a['text_lines']} lines, "
              f"covers {a['text_area']:.0%} of the page (max {TYPO['story_max_lines']} lines / "
              f"{TYPO['story_max_text_area']:.0%}). Trim the words.")


if __name__ == "__main__":
    main(sys.argv[1])
