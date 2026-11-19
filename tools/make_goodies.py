"""
Build one month of Pip's Mail Club goodies (deterministic, brand fonts and colors).

Usage:  python tools/make_goodies.py goodies/<YYYY-MM>

Reads   goodies.json (written by the goodies_maker agent), the coloring line art it names,
        brand/art, brand/marketing/logo_transparent.png, brand/site.json ("url", optional)
Writes  coloring_page.pdf     one big coloring page (US Letter, black and white)
        activity_sheet.pdf    this month's activity (US Letter)
        goodies_pack.pdf      Pip's letter + coloring page + activity sheet
        email.md              the email text (link to the pack filled in); tools/club_broadcast.py turns it into a Resend draft
        preview/*.png         previews for the Marketing Check agent and the Studio
        website/club/<YYYY-MM>-<8 hex>/goodies_pack.pdf   the copy subscribers download
                              (the folder name is unguessable; reused for the same month)

goodies.json:
{"month": "2026-12", "theme": "...", "big_idea": "<8 kid words>",
 "coloring": {"image": "coloring.png", "title": "<optional page title>", "pip_line": "..."},
 "activity": {"title": "...", "for_grownups": "...", "you_need": "<optional>", "steps": ["3-6 steps"],
              "box_label": "<optional label for the draw/write box>"},
 "letter": "<Pip's 60-90 word letter to families>",
 "email": {"subject": "...", "preview_text": "...", "body_md": "... {{PACK_URL}} ..."}}
"""

import calendar
import io
import json
import pathlib
import re
import secrets
import shutil
import sys

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from fonts import BODY, BODY_BOLD, DISPLAY, STORY

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART = ROOT / "brand" / "art"
LOGO = ROOT / "brand" / "marketing" / "logo_transparent.png"
CLUB = ROOT / "website" / "club"
W, H = LETTER = (8.5 * inch, 11 * inch)
M = 0.75 * inch                                    # page margin
INK, SOFT = (33, 26, 20), (102, 92, 77)
CREAM, SUN, MINT, CORAL = (255, 246, 230), (255, 240, 212), (21, 193, 154), (255, 107, 92)


def rgb(c):
    return [v / 255 for v in c]


def month_label(ym):
    y, m = ym.split("-")[:2]
    return f"{calendar.month_name[int(m)]} {y}"


def img_reader(im):
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    buf.seek(0)
    return ImageReader(buf)


def draw_image(c, im, x, y, w, h, dpi=300, align="center"):
    """Fit a PIL image inside the box (x, y = bottom-left, points). Returns the drawn rect."""
    im = ImageOps.contain(im, (int(w / 72 * dpi), int(h / 72 * dpi)), Image.LANCZOS)
    dw, dh = im.size[0] / dpi * 72, im.size[1] / dpi * 72
    ox = x + (w - dw) / 2 if align == "center" else (x + w - dw if align == "right" else x)
    oy = y + (h - dh) / 2
    mask = "auto" if im.mode == "RGBA" else None
    c.drawImage(img_reader(im), ox, oy, width=dw, height=dh, mask=mask)
    return ox, oy, dw, dh


def lineart(path):
    im = Image.open(path).convert("L")
    return im.point(lambda v: 255 if v > 165 else 0)


def trimmed(path, thresh=40):
    im = Image.open(path).convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda a: 255 if a > thresh else 0).getbbox())


def white_to_alpha(path):
    """Line art on white -> transparent background, so it can sit on any fill."""
    g = Image.open(path).convert("L")
    g = g.crop(ImageOps.invert(g).point(lambda v: 255 if v > 60 else 0).getbbox())
    a = ImageOps.invert(g).point(lambda v: 255 if v > 60 else 0)
    out = Image.new("RGBA", g.size, INK + (0,))
    out.putalpha(a)
    return out


def sticker(c, x, y, w, h, fill=SUN, r=14, shadow=5, line=2):
    """Brand sticker card: ink outline + offset solid shadow."""
    c.setFillColorRGB(*rgb(INK))
    c.roundRect(x + shadow, y - shadow, w, h, r, stroke=0, fill=1)
    c.setFillColorRGB(*rgb(fill))
    c.setStrokeColorRGB(*rgb(INK))
    c.setLineWidth(line)
    c.roundRect(x, y, w, h, r, stroke=1, fill=1)


def text_block(c, text, font, size, x, y, w, color=INK, lead=1.4, align="left"):
    """Draw wrapped paragraphs (blank-line separated) from the top at y. Returns the new y."""
    c.setFillColorRGB(*rgb(color))
    c.setFont(font, size)
    for para in [p.strip() for p in str(text).split("\n") if p.strip()]:
        for line in simpleSplit(para, font, size, w):
            if align == "center":
                c.drawCentredString(x + w / 2, y, line)
            else:
                c.drawString(x, y, line)
            y -= size * lead
        y -= size * 0.45
    return y


def footer(c, label):
    c.setStrokeColorRGB(*rgb((233, 220, 196)))
    c.setLineWidth(1)
    c.line(M, 0.72 * inch, W - M, 0.72 * inch)
    c.setFont(BODY, 9)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawString(M, 0.5 * inch, f"Brightbyte Books  ·  Pip's Mail Club  ·  {label}")
    c.drawRightString(W - M, 0.5 * inch, "Free to print for home and class")


def page_letter(c, g, label):
    y = H - 0.55 * inch
    if LOGO.exists():
        _, oy, _, _ = draw_image(c, trimmed(LOGO), M, y - 1.15 * inch, W - 2 * M, 1.15 * inch, dpi=200)
        y = oy - 0.32 * inch
    c.setFont(BODY_BOLD, 10.5)
    c.setFillColorRGB(*rgb(MINT))
    c.drawCentredString(W / 2, y, f"PIP'S MAIL CLUB  ·  {label.upper()}")
    y -= 0.5 * inch
    y = text_block(c, g.get("theme", ""), DISPLAY, 30, M, y, W - 2 * M, align="center", lead=1.15)
    y -= 0.12 * inch

    # the letter, on a cream sticker card
    lines = []
    for para in [p.strip() for p in g.get("letter", "").split("\n") if p.strip()]:
        lines += simpleSplit(para, STORY, 15, W - 2 * M - 0.9 * inch) + [""]
    lines = lines[:-1]
    text_h = sum(15 * 1.45 if ln else 15 * 0.5 for ln in lines)
    card_h = 0.55 * inch + text_h + 0.75 * inch          # top pad + letter + signature and bottom pad
    card_top = y
    sticker(c, M, card_top - card_h, W - 2 * M - 5, card_h, fill=CREAM, r=18)
    ty = card_top - 0.55 * inch
    c.setFillColorRGB(*rgb(INK))
    for line in lines:
        if line:
            c.setFont(STORY, 15)
            c.drawString(M + 0.45 * inch, ty, line)
            ty -= 15 * 1.45
        else:
            ty -= 15 * 0.5
    c.setFont(DISPLAY, 17)
    c.drawString(M + 0.45 * inch, ty - 0.08 * inch, "Your friend, Pip")
    y = card_top - card_h - 0.45 * inch

    # big idea + what's inside (left), Pip (right)
    col_w = W - 2 * M - 2.3 * inch
    c.setFillColorRGB(*rgb(MINT))
    c.rect(M, y - 0.42 * inch, 5, 0.58 * inch, stroke=0, fill=1)
    c.setFont(BODY_BOLD, 10.5)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawString(M + 14, y, "THIS MONTH'S BIG IDEA")
    y = text_block(c, g.get("big_idea", ""), DISPLAY, 20, M + 14, y - 26, col_w, lead=1.2)
    y -= 0.15 * inch
    c.setFont(BODY_BOLD, 10.5)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawString(M + 14, y, "INSIDE")
    y -= 20
    act = (g.get("activity") or {}).get("title", "An activity to do together")
    for n, item in enumerate([(g.get("coloring") or {}).get("title") or "A coloring page", act], 1):
        c.setFillColorRGB(*rgb(CORAL))
        c.circle(M + 24, y + 4, 9, stroke=0, fill=1)
        c.setFillColorRGB(1, 1, 1)
        c.setFont(DISPLAY, 11)
        c.drawCentredString(M + 24, y, str(n))
        y = text_block(c, item, BODY, 12.5, M + 42, y, col_w - 30, lead=1.3) - 4
    pip = ART / "pip_spot_color.png"
    if pip.exists():
        draw_image(c, trimmed(pip), W - M - 2.2 * inch, 0.95 * inch, 2.1 * inch,
                   min(2.9 * inch, card_top - card_h - 1.15 * inch), dpi=220)
    footer(c, label)


def page_coloring(c, g, d, label):
    col = g.get("coloring") or {}
    title = col.get("title") or "Color it in!"
    y = H - 0.95 * inch
    c.setFont(DISPLAY, 28)
    c.setFillColorRGB(*rgb(INK))
    c.drawCentredString(W / 2, y, title)
    bubble_h = 0.95 * inch
    top, bottom = y - 0.3 * inch, 0.95 * inch + bubble_h + 0.25 * inch
    src = d / col.get("image", "coloring.png")
    if src.exists():
        draw_image(c, lineart(src), M - 0.15 * inch, bottom, W - 2 * M + 0.3 * inch, top - bottom)
    # "Pip says" bubble along the bottom, in outline only (it's a coloring page)
    bx, by, bw = M + 1.05 * inch, 0.95 * inch, W - 2 * M - 1.05 * inch
    c.setStrokeColorRGB(*rgb(INK))
    c.setLineWidth(2)
    c.setFillColorRGB(1, 1, 1)
    c.roundRect(bx, by, bw, bubble_h, 16, stroke=1, fill=1)
    p = c.beginPath()                                   # little tail pointing at Pip
    p.moveTo(bx, by + bubble_h * 0.62)
    p.lineTo(bx - 14, by + bubble_h * 0.5)
    p.lineTo(bx, by + bubble_h * 0.38)
    c.drawPath(p, stroke=1, fill=1)
    c.setStrokeColorRGB(1, 1, 1)
    c.setLineWidth(3)
    c.line(bx, by + bubble_h * 0.6, bx, by + bubble_h * 0.4)
    head = ART / "pip_head_line.png"
    if head.exists():
        draw_image(c, white_to_alpha(head), M - 0.1 * inch, by - 0.02 * inch, 0.98 * inch, bubble_h + 0.1 * inch)
    c.setFont(BODY_BOLD, 9.5)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawString(bx + 16, by + bubble_h - 18, "PIP SAYS")
    text_block(c, col.get("pip_line", ""), BODY, 13, bx + 16, by + bubble_h - 36, bw - 32, lead=1.3)
    footer(c, label)


def page_activity(c, g, label):
    a = g.get("activity") or {}
    x, w = M, W - 2 * M
    y = H - 0.95 * inch
    y = text_block(c, a.get("title", "Try it together"), DISPLAY, 28, x, y, w, lead=1.15) + 0.12 * inch
    c.setFont(BODY_BOLD, 11)
    c.setFillColorRGB(*rgb(MINT))
    c.drawString(x, y, f"BIG IDEA:  {g.get('big_idea', '').upper()}")
    y -= 0.32 * inch

    # for grown-ups: a cream sticker card
    note = a.get("for_grownups", "")
    if a.get("you_need"):
        note += "\nYou need: " + a["you_need"]
    lines = sum((simpleSplit(p, BODY, 11.5, w - 0.6 * inch) for p in note.split("\n") if p.strip()), [])
    card_h = 0.5 * inch + len(lines) * 11.5 * 1.38
    sticker(c, x, y - card_h, w - 5, card_h, fill=CREAM, r=14, shadow=4)
    c.setFont(BODY_BOLD, 9.5)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawString(x + 0.3 * inch, y - 0.28 * inch, "FOR GROWN-UPS")
    text_block(c, note, BODY, 11.5, x + 0.3 * inch, y - 0.5 * inch, w - 0.6 * inch, lead=1.38)
    y -= card_h + 0.6 * inch

    # numbered steps, each with a tick box for the child
    c.setFont(BODY_BOLD, 8.5)
    c.setFillColorRGB(*rgb(SOFT))
    c.drawCentredString(W - M - 12, y + 0.26 * inch, "DONE?")
    for n, step in enumerate(a.get("steps", [])[:6], 1):
        lines = simpleSplit(step, BODY, 13.5, w - 1.25 * inch)
        c.setStrokeColorRGB(*rgb(INK))
        c.setLineWidth(2)
        c.setFillColorRGB(*rgb(SUN))
        c.circle(x + 14, y + 4, 14, stroke=1, fill=1)
        c.setFillColorRGB(*rgb(INK))
        c.setFont(DISPLAY, 15)
        c.drawCentredString(x + 14, y - 1, str(n))
        c.setFillColorRGB(1, 1, 1)
        c.roundRect(W - M - 22, y - 6, 20, 20, 5, stroke=1, fill=1)     # the "done!" box
        text_block(c, step, BODY, 13.5, x + 0.55 * inch, y, w - 1.25 * inch, lead=1.32)
        y -= max(len(lines) * 13.5 * 1.32, 22) + 0.2 * inch

    # whatever room is left: a box to draw or write in, with Pip peeking over its top edge
    box_top, box_bottom = y - 0.2 * inch, 0.95 * inch
    if box_top - box_bottom > 1.6 * inch:
        peek = ART / "pip_peek_line.png"
        peek_h = 1.1 * inch
        c.setStrokeColorRGB(*rgb(INK))
        c.setLineWidth(2)
        c.setFillColorRGB(1, 1, 1)
        c.roundRect(x, box_bottom, w, box_top - box_bottom - peek_h * 0.55, 16, stroke=1, fill=1)
        if peek.exists():
            im = white_to_alpha(peek)
            im = im.crop((0, 0, im.width, int(im.height * 0.93)))     # drop the ledge line under his mittens
            draw_image(c, im, W - M - 2.2 * inch, box_top - box_bottom - peek_h * 0.55 + box_bottom - 6,
                       1.7 * inch, peek_h, dpi=300)
        c.setFont(BODY_BOLD, 10)
        c.setFillColorRGB(*rgb(SOFT))
        c.drawString(x + 0.25 * inch, box_top - peek_h * 0.55 - 0.32 * inch,
                     a.get("box_label", "Draw or write it here").upper())
    footer(c, label)


def build_one(path, draw):
    c = canvas.Canvas(str(path), pagesize=LETTER, initialFontName=BODY)
    c.setTitle(path.stem.replace("_", " ").title())
    c.setAuthor("Brightbyte Books")
    draw(c)
    c.save()


def web_copy(d, month, pack):
    CLUB.mkdir(parents=True, exist_ok=True)
    existing = sorted(p for p in CLUB.glob(f"{month}-*") if p.is_dir())
    folder = existing[0] if existing else CLUB / f"{month}-{secrets.token_hex(4)}"
    folder.mkdir(exist_ok=True)
    shutil.copyfile(pack, folder / "goodies_pack.pdf")
    return (folder / "goodies_pack.pdf").relative_to(ROOT / "website").as_posix()


def site_url():
    f = ROOT / "brand" / "site.json"
    try:
        return json.loads(f.read_text(encoding="utf-8-sig")).get("url", "").rstrip("/") or "{{SITE_URL}}"
    except Exception:
        return "{{SITE_URL}}"


def smart_quotes(s):
    """Typewriter quotes -> printer's quotes (straight ones look cheap in the story font)."""
    s = re.sub(r'(^|[\s(\[\u2014])"', "\\1\u201c", s)
    s = s.replace('"', "\u201d")
    s = re.sub(r"(^|[\s(\[\u2014])'", "\\1\u2018", s)
    return s.replace("'", "\u2019")


def printable(g):
    """A copy of goodies.json with smart quotes in everything that gets printed."""
    p = json.loads(json.dumps(g))
    p["letter"] = smart_quotes(p.get("letter", ""))
    p["theme"] = smart_quotes(p.get("theme", ""))
    for k in ("title", "pip_line"):
        if (p.get("coloring") or {}).get(k):
            p["coloring"][k] = smart_quotes(p["coloring"][k])
    a = p.get("activity") or {}
    for k in ("title", "for_grownups", "you_need", "box_label"):
        if a.get(k):
            a[k] = smart_quotes(a[k])
    a["steps"] = [smart_quotes(s) for s in a.get("steps", [])]
    return p


def main(month_dir):
    d = pathlib.Path(month_dir)
    gpath = d / "goodies.json"
    raw = json.loads(gpath.read_text(encoding="utf-8-sig"))
    g = printable(raw)
    month = g.get("month") or d.name[:7]
    label = month_label(month)

    build_one(d / "coloring_page.pdf", lambda c: page_coloring(c, g, d, label))
    build_one(d / "activity_sheet.pdf", lambda c: page_activity(c, g, label))
    build_one(d / "_letter.pdf", lambda c: page_letter(c, g, label))
    pack = PdfWriter()
    for part in ("_letter.pdf", "coloring_page.pdf", "activity_sheet.pdf"):
        for page in PdfReader(str(d / part)).pages:
            pack.add_page(page)
    pack.add_metadata({"/Title": f"Pip's Mail Club - {label}", "/Author": "Brightbyte Books"})
    with open(d / "goodies_pack.pdf", "wb") as f:
        pack.write(f)
    (d / "_letter.pdf").unlink()

    import pymupdf
    pv = d / "preview"
    pv.mkdir(exist_ok=True)
    for old in pv.glob("*.png"):
        old.unlink()
    for i, pg in enumerate(pymupdf.open(str(d / "goodies_pack.pdf")), 1):
        pg.get_pixmap(dpi=72).save(str(pv / f"pack_{i}.png"))

    web_path = web_copy(d, month, d / "goodies_pack.pdf")
    raw["web_path"] = web_path
    gpath.write_text(json.dumps(raw, ensure_ascii=False, indent=2), encoding="utf-8")

    e = g.get("email") or {}
    url = f"{site_url()}/{web_path}"
    body = e.get("body_md", "").replace("{{PACK_URL}}", url)
    body = re.sub(r"\*\*|__|^#+\s*", "", body, flags=re.M)      # plain text: the email is built from it, not rendered markdown
    (d / "email.md").write_text(
        f"Subject: {e.get('subject', '')}\nPreview text: {e.get('preview_text', '')}\n\n{body}\n", encoding="utf-8")

    warn = []
    if "{{SITE_URL}}" in url:
        warn.append("brand/site.json has no \"url\" yet: the email link still says {{SITE_URL}}")
    if "{{PACK_URL}}" not in e.get("body_md", ""):
        warn.append("the email body has no {{PACK_URL}} link to the pack")
    words = len(g.get("letter", "").split())
    if not 40 <= words <= 110:
        warn.append(f"Pip's letter is {words} words (aim for 60-90)")
    print(f"goodies {month}: coloring_page.pdf, activity_sheet.pdf, goodies_pack.pdf (3 pages), email.md, "
          f"{len(list(pv.glob('*.png')))} previews; web copy website/{web_path}")
    for w in warn:
        print("  WARNING:", w)


if __name__ == "__main__":
    main(sys.argv[1])
