"""Prepare every image and download the website uses, from the brand art and the finished books.

    python tools/build_website_assets.py

Writes website/assets/img/*.webp (small, fast, transparent where the art is a cutout), the social
share image, the favicons, and copies each book's free printables into website/free/.
Run it again after adding a book or new brand art; it overwrites its own outputs only.
"""
import json
import pathlib
import shutil

from PIL import Image, ImageDraw

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "website"
IMG = WEB / "assets" / "img"
CREAM = (255, 246, 230)

# cutouts: (source, output name, max size of the longest side in px)
CUTOUTS = [
    ("brand/marketing/logo_master.png", "logo", 1400),
    ("brand/art/pip_remi_spot_color.png", "pip-remi-wave", 1300),
    ("brand/art/pip_spot_color.png", "pip-wave", 900),
    ("brand/art/remi_spot_color.png", "remi-wave", 900),
    ("brand/web-art/pip_listen.png", "pip-listen", 1000),
    ("brand/web-art/pip_sure.png", "pip-sure", 1000),
    ("brand/web-art/pip_letter.png", "pip-letter", 1000),
    ("brand/web-art/remi_binoculars.png", "remi-binoculars", 1000),
    ("brand/web-art/pip_remi_reading.png", "pip-remi-reading", 1200),
]

# full paintings (no transparency): (source, output name, longest side)
PAINTINGS = [
    ("brand/web-art/house.png", "house", 2400),
]

# the books on the shelf, newest last
BOOKS = [
    {"dir": "books/remi-and-the-ai-bot-picture-1118-1155", "slug": "remi-and-the-ai-bot",
     "pages": [3, 6, 9, 10, 15, 16]},
]


def trim(im):
    box = im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    return im.crop(box)


def save_webp(im, out, longest, quality=86):
    im = im.copy()
    im.thumbnail((longest, longest), Image.LANCZOS)
    im.save(out, "WEBP", quality=quality, method=6)
    return im.size


def main():
    IMG.mkdir(parents=True, exist_ok=True)
    sizes = {}
    for src, name, longest in CUTOUTS:
        im = trim(Image.open(ROOT / src).convert("RGBA"))
        sizes[name] = save_webp(im, IMG / f"{name}.webp", longest)

    for src, name, longest in PAINTINGS:
        sizes[name] = save_webp(Image.open(ROOT / src).convert("RGB"), IMG / f"{name}.webp", longest, quality=84)

    shelf = []
    for b in BOOKS:
        d = ROOT / b["dir"]
        book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
        bdir = IMG / b["slug"]
        bdir.mkdir(exist_ok=True)
        cover = Image.open(d / book["cover_art"]).convert("RGB")
        sizes[f"{b['slug']}/cover"] = save_webp(cover, bdir / "cover.webp", 1100)
        for n in b["pages"]:  # finished pages WITH their words, exactly as printed
            pg = Image.open(d / "preview" / f"page_{n:02d}.png").convert("RGB")
            save_webp(pg, bdir / f"page-{n:02d}.webp", 1000, quality=82)
        free = WEB / "free" / b["slug"]
        free.mkdir(parents=True, exist_ok=True)
        for f in ("printable_coloring_page.pdf", "teacher_activity_sheet.pdf"):
            if (d / "marketing" / f).exists():
                shutil.copy2(d / "marketing" / f, free / f.replace("_", "-"))
        for p in (d / "marketing" / "preview").glob("*_1.png"):
            save_webp(Image.open(p).convert("RGB"), free / (p.stem.replace("_1", "").replace("_", "-") + ".webp"), 700)
        shelf.append({"slug": b["slug"], "title": book["title"], "big_idea": book.get("big_idea", "")})

    # social share card 1200x630: cream paper, the hand-lettered logo, Pip and Remi
    card = Image.new("RGB", (1200, 630), CREAM)
    logo = trim(Image.open(ROOT / "brand/marketing/logo_master.png").convert("RGBA"))
    logo.thumbnail((1040, 420), Image.LANCZOS)
    card.paste(logo, ((1200 - logo.width) // 2, (630 - logo.height) // 2), logo)
    card.save(IMG / "share-card.jpg", quality=88)

    # email images: PNG, because many email apps can't show WebP
    mail = WEB / "assets" / "email"
    mail.mkdir(parents=True, exist_ok=True)
    for src, name, longest in [("brand/marketing/logo_master.png", "logo.png", 600),
                               ("brand/web-art/pip_letter.png", "pip-letter.png", 330)]:
        im = trim(Image.open(ROOT / src).convert("RGBA"))
        im.thumbnail((longest, longest), Image.LANCZOS)
        im.save(mail / name, optimize=True)

    # favicons from Pip's head (top of the spot art)
    pip = trim(Image.open(ROOT / "brand/art/pip_spot_color.png").convert("RGBA"))
    head = pip.crop((0, 0, pip.width, int(pip.height * 0.52)))
    head = trim(head)
    side = max(head.size)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(head, ((side - head.width) // 2, (side - head.height) // 2), head)
    sq.resize((32, 32), Image.LANCZOS).save(WEB / "favicon-32.png")
    touch = Image.new("RGBA", (180, 180), CREAM + (255,))
    t = sq.resize((150, 150), Image.LANCZOS)
    touch.paste(t, (15, 15), t)
    touch.convert("RGB").save(WEB / "apple-touch-icon.png")

    (IMG / "sizes.json").write_text(json.dumps({"sizes": sizes, "shelf": shelf}, indent=2), encoding="utf-8")
    for k, v in sizes.items():
        print(f"{k:28s} {v[0]}x{v[1]}")


if __name__ == "__main__":
    main()
