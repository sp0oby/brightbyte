"""
Build a book's marketing kit (deterministic, brand fonts and colors).

Usage:  python tools/make_marketing.py books/<book-id>

Reads   book.json, marketing/marketing.json (copy written by the Marketing Strategist), the book's art,
        brand/art, interior.pdf
Writes  marketing/aplus/*.png         A+ Content images (header 970x600 + @2x, banner 970x300, 4 squares 600x600)
        marketing/aplus/aplus_copy.md what to paste into each A+ module
        marketing/printable_coloring_page.pdf   free printable (US Letter)
        marketing/teacher_activity_sheet.pdf     classroom sheet (US Letter)
        marketing/reviewer_copy.pdf              interior watermarked "Advance reader copy"
        marketing/preview/*.png                  previews for the Marketing Check agent
        brand/marketing/logo_600x180.png         brand logo (once)
"""

import io
import json
import pathlib
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pypdf import PdfReader, PdfWriter
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas

from fonts import BODY, BODY_BOLD, DISPLAY, TYPO

ROOT = pathlib.Path(__file__).resolve().parent.parent
ART, FONTS = ROOT / "brand" / "art", ROOT / "brand" / "fonts"
CREAM, INK, SOFT, MINT = (255, 246, 230), (33, 26, 20), (102, 92, 77), (21, 193, 154)
LETTER = (8.5 * inch, 11 * inch)


def pil_font(kind, size):
    name = {"display": TYPO["display_font"], "body": TYPO["body_font"],
            "bold": TYPO["body_bold_font"], "story": TYPO["story_font"]}[kind]
    return ImageFont.truetype(str(FONTS / name), size)


def wrap_px(draw, text, font, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=font) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def paste_fit(base, im, box, mode="contain"):
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    im = (ImageOps.fit if mode == "cover" else ImageOps.contain)(im, (w, h), Image.LANCZOS)
    ox, oy = x0 + (w - im.width) // 2, y0 + (h - im.height) // 2
    if im.mode == "RGBA":
        base.paste(im, (ox, oy), im)
    else:
        base.paste(im, (ox, oy))
    return ox, oy, im.width, im.height


def framed(base, im, box, mode="contain"):
    """Brand sticker frame: ink outline + offset shadow."""
    d = ImageDraw.Draw(base)
    x0, y0, x1, y1 = box
    s = max(6, (x1 - x0) // 60)
    ox, oy, w, h = paste_fit(Image.new("RGB", (1, 1)), im, box, mode)   # measure
    d.rounded_rectangle((ox + s, oy + s, ox + w + s, oy + h + s), radius=s * 2, fill=INK)
    paste_fit(base, im, box, mode)
    d.rounded_rectangle((ox, oy, ox + w, oy + h), radius=s * 2, outline=INK, width=max(3, s // 2))


def save_both(im, out, size):
    im.save(out.with_name(out.stem + "@2x.png"), optimize=True)
    im.resize(size, Image.LANCZOS).save(out, optimize=True)


def samples(d, book, n=4):
    """Pick n images spread through the book; crop away the calm text area on picture pages."""
    items = book.get("spreads") or book.get("pages") or []
    if not items:
        return []
    idx = sorted({round(i * (len(items) - 1) / max(1, n - 1)) for i in range(n)})
    out = []
    for i in idx:
        it = items[i]
        im = Image.open(d / it["file"]).convert("RGB")
        W, H = im.size
        pos = it.get("text_position")
        if pos == "bottom":
            im = im.crop((0, 0, W, int(H * 0.68)))
        elif pos == "top":
            im = im.crop((0, int(H * 0.32), W, H))
        out.append(im)
    return out


def logo():
    """Brand logo sizes, all cut from the hand-lettered master (brand/marketing/logo_master.png,
    transparent). The wordmark is never re-typeset in a font: that looked generic."""
    mk = ROOT / "brand" / "marketing"
    out = mk / "logo_600x180.png"
    master = Image.open(mk / "logo_master.png").convert("RGBA")
    # trim on visible pixels only (faint soft-shadow alpha would leave huge empty margins)
    master = master.crop(master.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())
    master.save(mk / "logo_transparent.png", optimize=True)
    im = Image.new("RGBA", (1200, 360), CREAM + (255,))
    paste_fit(im, master, (40, 24, 1160, 336))
    im.convert("RGB").resize((600, 180), Image.LANCZOS).save(out, optimize=True)
    return out


def aplus(d, book, mk, outdir):
    outdir.mkdir(parents=True, exist_ok=True)
    head = mk.get("aplus", {}).get("header", {})
    cover = Image.open(d / book["cover_art"]).convert("RGB")

    # 1. Header 970x600 (built at 2x)
    im = Image.new("RGB", (1940, 1200), CREAM)
    framed(im, cover, (70, 70, 900, 1130))
    dr = ImageDraw.Draw(im)
    y = 170
    for line in wrap_px(dr, head.get("headline", book["title"]), pil_font("display", 96), 900):
        dr.text((990, y), line, font=pil_font("display", 96), fill=INK)
        y += 112
    y += 30
    for line in wrap_px(dr, head.get("subhead", ""), pil_font("body", 50), 880):
        dr.text((994, y), line, font=pil_font("body", 50), fill=SOFT)
        y += 66
    dr.text((994, 1050), f"{book.get('ages', 'Ages 3 to 8')}  ·  {book.get('author', 'Brightbyte Books')}",
            font=pil_font("bold", 40), fill=INK)
    save_both(im, outdir / "01_header_970x600.png", (970, 600))

    # 2. Banner 970x300: Pip and Remi + tagline
    im = Image.new("RGB", (1940, 600), CREAM)
    both = Image.open(ART / "pip_remi_spot_color.png").convert("RGBA")
    paste_fit(im, both.crop(both.getbbox()), (40, 30, 760, 570))
    dr = ImageDraw.Draw(im)
    tag = mk.get("aplus", {}).get("banner", "Pip doesn't know everything. That's the fun part.")
    y = 150
    for line in wrap_px(dr, tag, pil_font("display", 80), 1100):
        dr.text((800, y), line, font=pil_font("display", 80), fill=INK)
        y += 96
    dr.text((804, y + 20), "A Pip and Remi book from Brightbyte Books", font=pil_font("body", 44), fill=SOFT)
    save_both(im, outdir / "02_banner_970x300.png", (970, 300))

    # 3-6. Square samples 600x600 (no text: A+ text goes in the module's text fields)
    for k, s in enumerate(samples(d, book), 3):
        im = Image.new("RGB", (1200, 1200), CREAM)
        framed(im, s, (50, 50, 1130, 1130), mode="cover")
        save_both(im, outdir / f"{k:02d}_sample_600x600.png", (600, 600))

    # A+ copy sheet
    lines = [f"# A+ Content for \"{book['title']}\"", "",
             "Upload in KDP: Marketing → A+ Content Manager → Start creating A+ content. "
             "If a module asks for a different size, ask Claude to resize; the images are made by a tool.", ""]
    for m in mk.get("aplus", {}).get("modules", []):
        lines += [f"## {m.get('module', 'Module')}", f"- Image: `{m.get('image', '')}`"]
        for k in ("headline", "body"):
            if m.get(k):
                lines.append(f"- {k.title()}: {m[k]}")
        lines.append("")
    (outdir / "aplus_copy.md").write_text("\n".join(lines), encoding="utf-8")


def lineart(src, w_pt, h_pt):
    im = Image.open(src).convert("L")
    im = ImageOps.contain(im, (int(w_pt / 72 * 300), int(h_pt / 72 * 300)), Image.LANCZOS)
    return im.point(lambda v: 255 if v > 165 else 0)


def printable(d, book, mk, out):
    c = canvas.Canvas(str(out), pagesize=LETTER, initialFontName=BODY)
    W, H = LETTER
    p = mk.get("printable", {})
    c.setFont(DISPLAY, 30)
    c.setFillColorRGB(*[v / 255 for v in INK])
    c.drawCentredString(W / 2, H - 0.9 * inch, p.get("title", "Color Pip and Remi!"))
    src = None
    if book.get("coloring"):
        src = d / book["coloring"][0]["file"]
    elif book.get("pages"):
        src = d / book["pages"][0]["file"]
    if not src or not src.exists():
        src = ART / "pip_wave_line.png"
    im = lineart(src, W - 1.2 * inch, H - 2.6 * inch)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    buf.seek(0)
    dw, dh = im.size[0] / 300 * 72, im.size[1] / 300 * 72
    c.drawImage(ImageReader(buf), (W - dw) / 2, 1.2 * inch + (H - 2.6 * inch - dh) / 2, width=dw, height=dh)
    c.setFont(BODY, 11)
    c.setFillColorRGB(*[v / 255 for v in SOFT])
    foot = p.get("footer", f"From “{book['title']}” by {book.get('author', 'Brightbyte Books')}. "
                           "Find the whole book on Amazon.")
    for i, line in enumerate(simpleSplit(foot, BODY, 11, W - 1.4 * inch)):
        c.drawCentredString(W / 2, 0.75 * inch - i * 14, line)
    c.save()


def teacher_sheet(d, book, mk, out):
    c = canvas.Canvas(str(out), pagesize=LETTER, initialFontName=BODY)
    W, H = LETTER
    x, w = 0.8 * inch, W - 1.6 * inch
    t = mk.get("teacher", {})
    g = book.get("grownups", {})
    st = {"y": H - 0.8 * inch}

    def need(h):
        if st["y"] - h < 0.9 * inch:
            footer()
            c.showPage()
            st["y"] = H - 0.8 * inch

    def para(text, font=BODY, size=12, color=INK, gap=6):
        lines = simpleSplit(text, font, size, w)
        need(len(lines) * size * 1.35)
        c.setFillColorRGB(*[v / 255 for v in color])
        for line in lines:
            c.setFont(font, size)
            c.drawString(x, st["y"], line)
            st["y"] -= size * 1.35
        st["y"] -= gap

    def heading(text):
        need(40)
        st["y"] -= 6
        c.setFillColorRGB(*[v / 255 for v in MINT])
        c.rect(x, st["y"] - 4, 4, 18, stroke=0, fill=1)
        c.setFillColorRGB(*[v / 255 for v in INK])
        c.setFont(DISPLAY, 16)
        c.drawString(x + 12, st["y"], text)
        st["y"] -= 26

    def footer():
        c.setFont(BODY, 9)
        c.setFillColorRGB(*[v / 255 for v in SOFT])
        c.drawString(x, 0.5 * inch, f"Free classroom sheet · “{book['title']}” · "
                                    f"{book.get('author', 'Brightbyte Books')} · May be copied for classroom use.")

    c.setFont(DISPLAY, 24)
    c.setFillColorRGB(*[v / 255 for v in INK])
    for line in simpleSplit(t.get("title", "Classroom activity"), DISPLAY, 24, w):
        c.drawString(x, st["y"], line)
        st["y"] -= 28
    para(f"From “{book['title']}”  ·  {t.get('grade', 'Pre-K to Grade 3')}  ·  "
         f"{t.get('time', '20 minutes')}", BODY_BOLD, 12, SOFT, 10)
    heading("What students learn")
    para(t.get("objective", book.get("ai_idea", "")))
    if g.get("idea") or t.get("background"):
        heading("Background for teachers")
        para(t.get("background", g.get("idea", "")))
    steps = t.get("steps") or (book.get("try_it") or {}).get("steps") or []
    if steps:
        heading(t.get("activity_title") or (book.get("try_it") or {}).get("title", "Activity"))
        if t.get("materials"):
            para("You need: " + t["materials"], BODY_BOLD, 12)
        for n, s in enumerate(steps, 1):
            para(f"{n}.  {s}")
    if book.get("words"):
        heading("Words to know")
        for wd in book["words"]:
            para(f"{wd['word']}: {wd['meaning']}", gap=2)
    asks = t.get("questions") or g.get("asks") or []
    if asks:
        heading("Talk about it")
        for q in asks:
            para("•  " + q, gap=2)
    footer()
    c.save()


def reviewer_copy(d, out):
    """Email-sized preview of the interior (screen resolution JPEG pages, ~a few MB) with the
    'Advance reader copy' line burned into every page. Not for print."""
    import pymupdf
    src = d / "interior.pdf"
    if not src.exists():
        return False
    doc, outdoc = pymupdf.open(str(src)), pymupdf.open()
    font = pil_font("bold", 22)
    for page in doc:
        pix = page.get_pixmap(dpi=110)
        im = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        dr = ImageDraw.Draw(im)
        label = "ADVANCE READER COPY  ·  NOT FOR SALE"
        tw = dr.textlength(label, font=font)
        dr.rounded_rectangle(((im.width - tw) / 2 - 14, 10, (im.width + tw) / 2 + 14, 46), radius=10,
                             fill=(255, 255, 255))
        dr.text(((im.width - tw) / 2, 14), label, font=font, fill=(200, 60, 45))
        buf = io.BytesIO()
        im.save(buf, format="JPEG", quality=78)
        p = outdoc.new_page(width=page.rect.width, height=page.rect.height)
        p.insert_image(p.rect, stream=buf.getvalue())
    outdoc.save(str(out), deflate=True)
    return True


def previews(mdir):
    import pymupdf
    pv = mdir / "preview"
    pv.mkdir(exist_ok=True)
    for name in ("printable_coloring_page", "teacher_activity_sheet"):
        pdf = mdir / f"{name}.pdf"
        if pdf.exists():
            doc = pymupdf.open(str(pdf))
            for i, pg in enumerate(doc):
                pg.get_pixmap(dpi=60).save(str(pv / f"{name}_{i + 1}.png"))


def main(book_dir):
    d = pathlib.Path(book_dir)
    book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
    mdir = d / "marketing"
    mdir.mkdir(exist_ok=True)
    mpath = mdir / "marketing.json"
    mk = json.loads(mpath.read_text(encoding="utf-8-sig")) if mpath.exists() else {}
    made = []
    made.append(logo())
    aplus(d, book, mk, mdir / "aplus")
    made += sorted((mdir / "aplus").glob("*.png"))
    printable(d, book, mk, mdir / "printable_coloring_page.pdf")
    teacher_sheet(d, book, mk, mdir / "teacher_activity_sheet.pdf")
    made += [mdir / "printable_coloring_page.pdf", mdir / "teacher_activity_sheet.pdf"]
    if reviewer_copy(d, mdir / "reviewer_copy.pdf"):
        made.append(mdir / "reviewer_copy.pdf")
    previews(mdir)
    big = [p.name for p in (mdir / "aplus").glob("*.png") if "@2x" not in p.name and p.stat().st_size > 2_000_000]
    print(f"marketing kit: {len(made)} files in {mdir}")
    if big:
        print(f"  WARNING: A+ images over 2 MB (KDP limit): {big}")


if __name__ == "__main__":
    main(sys.argv[1])
