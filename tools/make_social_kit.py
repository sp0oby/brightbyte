"""Brand-level social media images for Brightbyte Books (one look on every platform).

    python tools/make_social_kit.py

Writes brand/social/:
  profile_1080.png             profile picture for every platform (Pip, centered for circle crops)
  banner_youtube_2560x1440.png YouTube channel art (logo inside YouTube's 1546x423 safe area)
  banner_facebook_1640x624.png Facebook page cover
  banner_x_1500x500.png        X / Threads-style header
  pinterest_cover_1920x1080.png Pinterest profile cover (big logo and tagline)
  pin_board_*.png  (1000x1500) Pinterest board covers
The words to paste (bios, pinned posts, posting rhythm) live in brand/social/README.md.
"""
import pathlib

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "brand" / "social"
FONTS = ROOT / "brand" / "fonts"
CREAM, PAPER, INK, SOFT = (255, 246, 230), (251, 235, 208), (43, 33, 26), (107, 91, 75)
MINT, CORAL, GOLD = (63, 132, 104), (217, 102, 74), (226, 174, 72)


def font(name, size):
    return ImageFont.truetype(str(FONTS / name), size)


def cut(path):
    im = Image.open(ROOT / path).convert("RGBA")
    im.putalpha(im.getchannel("A").point(lambda a: 0 if a <= 40 else a))   # near-invisible specks add up to a pale box
    return im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())


def fit(im, w, h):
    im = im.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    return im


def paste_center(base, im, cx, cy):
    base.paste(im, (int(cx - im.width / 2), int(cy - im.height / 2)), im)


def shadow(base, im, x, y, blur=18, offset=10, alpha=70):
    pad = blur * 3                     # room for the blur to fade out; without it the shadow ends in a hard box edge
    mask = Image.new("L", (im.width + 2 * pad, im.height + 2 * pad), 0)
    mask.paste(im.getchannel("A").point(lambda a: alpha if a > 40 else 0), (pad, pad))
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    base.paste(Image.new("RGBA", mask.size, INK + (255,)), (x - pad, y + offset - pad), mask)


def text_center(d, xy, text, f, fill=INK):
    w = d.textlength(text, font=f)
    d.text((xy[0] - w / 2, xy[1]), text, font=f, fill=fill)


def profile(logo, pip):
    im = Image.new("RGBA", (1080, 1080), CREAM + (255,))
    d = ImageDraw.Draw(im)
    d.ellipse((90, 90, 990, 990), fill=PAPER)
    upper = pip.crop((0, 0, pip.width, int(pip.height * 0.66)))      # head and chest read best small
    upper = fit(upper, 860, 860)
    paste_center(im, upper, 560, 590)
    im.convert("RGB").save(OUT / "profile_1080.png", optimize=True)


def banner(logo, pair, w, h, safe_h, name, tagline=True):
    im = Image.new("RGBA", (w, h), CREAM + (255,))
    house = Image.open(ROOT / "brand/web-art/house.png").convert("RGB")
    bg = house.resize((w, int(house.height * w / house.width)), Image.LANCZOS)
    bg = bg.crop((0, (bg.height - h) // 2, w, (bg.height - h) // 2 + h)).filter(ImageFilter.GaussianBlur(6))
    im.paste(Image.blend(bg, Image.new("RGB", (w, h), CREAM), 0.62).convert("RGBA"))
    lg = fit(logo, int(w * 0.46), int(safe_h * 0.62))
    ch = fit(pair, int(w * 0.22), int(safe_h * 0.98))
    gap = int(w * 0.02)
    total = lg.width + gap + ch.width
    x0 = (w - total) // 2
    ytxt = 0
    tag = "Picture books about the AI in your house."
    if tagline:
        size = max(22, int(safe_h * 0.11))
        f = font("BBStory-Fraunces.ttf", size)
        probe = ImageDraw.Draw(im)
        while size > 18 and probe.textlength(tag, font=f) > lg.width * 0.98:   # never wider than the logo
            size -= 2
            f = font("BBStory-Fraunces.ttf", size)
        ytxt = int(f.size * 1.5)
    ly = (h - lg.height - ytxt) // 2
    shadow(im, ch, x0 + lg.width + gap, (h - ch.height) // 2, blur=14, offset=8, alpha=45)
    im.paste(lg, (x0, ly), lg)
    im.paste(ch, (x0 + lg.width + gap, (h - ch.height) // 2), ch)
    if tagline:
        d = ImageDraw.Draw(im)
        text_center(d, (x0 + lg.width / 2, ly + lg.height + int(f.size * 0.3)), tag, f, INK)
    im.convert("RGB").save(OUT / name, optimize=True)


def pinterest_cover(logo, pair, name="pinterest_cover_1920x1080.png"):
    """Pinterest profile cover (16:9): the whole frame shows, so the logo and tagline can be big."""
    w, h = 1920, 1080
    im = Image.new("RGBA", (w, h), CREAM + (255,))
    house = Image.open(ROOT / "brand/web-art/house.png").convert("RGB")
    bg = house.resize((w, int(house.height * w / house.width)), Image.LANCZOS)
    bg = bg.crop((0, (bg.height - h) // 2, w, (bg.height - h) // 2 + h)).filter(ImageFilter.GaussianBlur(6))
    im.paste(Image.blend(bg, Image.new("RGB", (w, h), CREAM), 0.62).convert("RGBA"))
    lg = fit(logo, int(w * 0.50), 400)
    ch = fit(pair, 560, int(h * 0.80))
    f = font("BBStory-Fraunces.ttf", 82)
    lines = ["Picture books about", "the AI in your house."]
    gap, lead = 80, int(f.size * 1.22)
    block_h = lg.height + 40 + lead * len(lines)
    x0 = (w - (lg.width + gap + ch.width)) // 2
    ly = (h - block_h) // 2
    im.paste(lg, (x0, ly), lg)
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        text_center(d, (x0 + lg.width / 2, ly + lg.height + 40 + i * lead), ln, f, INK)
    cx, cy = x0 + lg.width + gap, (h - ch.height) // 2 + 20
    shadow(im, ch, cx, cy, blur=16, offset=10, alpha=45)
    im.paste(ch, (cx, cy), ch)
    im.convert("RGB").save(OUT / name, optimize=True)


def pin_cover(title, sub, art, name, tint):
    w, h = 1000, 1500
    im = Image.new("RGBA", (w, h), CREAM + (255,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((40, 40, w - 40, h - 40), radius=48, fill=PAPER, outline=INK, width=6)
    d.rounded_rectangle((40, 40, w - 40, 520), radius=48, fill=tint)
    d.rectangle((40, 470, w - 40, 520), fill=tint)
    ft = font("BBStory-Fraunces.ttf", 92)
    words, lines, cur = title.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if d.textlength(trial, font=ft) > w - 180:
            lines.append(cur); cur = wd
        else:
            cur = trial
    lines.append(cur)
    y = 280 - len(lines) * 55
    for ln in lines:
        text_center(d, (w / 2, y), ln, ft, (255, 250, 240)); y += 112
    a = fit(cut(art), 640, 760)
    shadow(im, a, (w - a.width) // 2, 560 + (780 - a.height) // 2, blur=16, offset=10, alpha=40)
    paste_center(im, a, w / 2, 560 + 390)
    fs = font("Andika-Bold.ttf", 40)
    text_center(d, (w / 2, 1370), sub, fs, SOFT)
    im.convert("RGB").save(OUT / name, optimize=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    logo = cut("brand/marketing/logo_master.png")
    pip = cut("brand/art/pip_spot_color.png")
    pair = cut("brand/art/pip_remi_spot_color.png")
    word = logo.crop((int(logo.width * 0.27), 0, logo.width, logo.height))   # lettering only (Pip is in the pair art)
    # drop the sliver of Pip's mitten: start at the first column where the tall lettering begins
    a = word.getchannel("A").point(lambda v: 255 if v > 40 else 0)
    first = next(x for x in range(word.width)
                 if sum(1 for y in range(0, word.height, 2) if a.getpixel((x, y))) > word.height * 0.12)
    word = word.crop((max(0, first - 6), 0, word.width, word.height))
    word = word.crop(word.getchannel("A").point(lambda v: 255 if v > 40 else 0).getbbox())
    profile(logo, pip)
    banner(word, pair, 2560, 1440, 423, "banner_youtube_2560x1440.png")
    banner(word, pair, 1640, 624, 560, "banner_facebook_1640x624.png")
    banner(word, pair, 1500, 500, 440, "banner_x_1500x500.png")
    pinterest_cover(word, pair)
    pin_cover("Free AI printables for kids", "brightbytestudio.com/free", "brand/web-art/pip_letter.png", "pin_board_printables.png", CORAL)
    pin_cover("AI for kids, explained simply", "Pip and Remi picture books", "brand/web-art/pip_listen.png", "pin_board_ai_for_kids.png", MINT)
    pin_cover("Classroom activities about AI", "Pre-K to Grade 2", "brand/web-art/remi_binoculars.png", "pin_board_classroom.png", GOLD)
    pin_cover("Pip and Remi books", "Picture books, ages 3 to 7", "brand/web-art/pip_remi_reading.png", "pin_board_books.png", INK)
    # "Which machine is it?" posts: a 4:5 crop of Remi's house around each gadget (same spots as the website)
    house = Image.open(ROOT / "brand/web-art/house.png").convert("RGB")
    W, H = house.size
    ch, cw = int(H * 0.62), int(H * 0.62 * 4 / 5)
    for name, (px, py) in {"speaker": (14, 75), "robot_vacuum": (51.5, 82.5), "tablet": (29, 34.5),
                           "router": (66, 27.5), "bird_window": (88.5, 66)}.items():
        cx, cy = W * px / 100, H * py / 100
        x0 = int(min(max(cx - cw / 2, 0), W - cw)); y0 = int(min(max(cy - ch / 2, 0), H - ch))
        house.crop((x0, y0, x0 + cw, y0 + ch)).resize((1080, 1350), Image.LANCZOS).save(OUT / f"post_machine_{name}.png", optimize=True)
    for p in sorted(OUT.glob("*.png")):
        print(p.name, Image.open(p).size)


if __name__ == "__main__":
    main()
