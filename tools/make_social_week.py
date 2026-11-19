"""Render one week of Brightbyte social posts from social/<week>/week.json (no AI, no credits).

    python tools/make_social_week.py social/2026-W48

Animated-page videos (1080x1920, H.264 + AAC, 30 fps) are made from art we already own: Remi's
house (the machine posts) and finished book pages (the "From the books" posts), with a slow
camera move, brand-font captions, music from brand/music/ if any, and an end card.
Image posts are 1080x1350 (Instagram) and 1000x1500 (Pinterest), saved as JPG.

week.json (written by the social_director agent):
{"week": "2026-W48", "monday": "2026-11-23",
 "posts": [
  {"day": "mon", "kind": "machine", "machine": "robot_vacuum",           # speaker | robot_vacuum | tablet | router | bird_window
   "hook": "How does the robot vacuum know where the couch is?",         # max ~70 chars, a question a kid asks
   "lines": ["It bumps, turns, and remembers.", "Bump by bump, it draws a map."],   # 1-3 short lines
   "ask": "Ask at dinner: what would trick it?",
   "captions": {"instagram": "...", "tiktok": "...", "pinterest_title": "...", "pinterest_description": "..."}},
  {"day": "wed", "kind": "printable", "image": "website/free/remi-and-the-ai-bot/printable-coloring-page.webp",
   "hook": "Free coloring page: spot the copycat bird", "captions": {...}},
  {"day": "fri", "kind": "book_page", "book": "books/remi-and-the-ai-bot-picture-1118-1155", "pages": [6, 9],
   "hook": "A robot who doesn't know everything", "line": "Pip guesses. Remi looks.", "captions": {...}}]}
Writes social/<week>/out/ (videos, images, previews) and returns the file list in out/manifest.json.
"""
import json
import pathlib
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
FONTS = ROOT / "brand" / "fonts"
W, H, FPS = 1080, 1920, 30
CREAM, PAPER, INK, SOFT = (255, 246, 230), (251, 235, 208), (43, 33, 26), (107, 91, 75)
CORAL, MINT, GOLD = (217, 102, 74), (63, 132, 104), (226, 174, 72)
SPOTS = {"speaker": (14, 75), "robot_vacuum": (51.5, 82.5), "tablet": (29, 34.5),
         "router": (66, 27.5), "bird_window": (88.5, 66)}       # same spots as the website's house tour
SITE = "brightbytestudio.com"


def font(kind, size):
    return ImageFont.truetype(str(FONTS / {"story": "BBStory-Fraunces.ttf", "display": "LilitaOne-Regular.ttf",
                                           "body": "Andika-Regular.ttf", "bold": "Andika-Bold.ttf"}[kind]), size)


def wrap(draw, text, f, width):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if draw.textlength(t, font=f) <= width:
            cur = t
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def text_block(text, f, width, color=INK, align="center", leading=1.18, max_lines=4):
    """A transparent RGBA image holding wrapped text."""
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    size = f.size
    while True:
        lines = wrap(probe, text, f, width)
        if len(lines) <= max_lines or size <= 30:
            break
        size -= 4
        f = ImageFont.truetype(f.path, size)
    lh = int(f.size * leading)
    im = Image.new("RGBA", (width, lh * len(lines) + int(f.size * 0.35)), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, ln in enumerate(lines):
        tw = d.textlength(ln, font=f)
        x = (width - tw) / 2 if align == "center" else 0
        d.text((x, i * lh), ln, font=f, fill=color)
    return im


def card(content, pad=34, fill=CREAM, outline=INK, radius=36, shadow=True):
    w, h = content.width + pad * 2, content.height + pad * 2
    im = Image.new("RGBA", (w + 8, h + 10), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if shadow:
        d.rounded_rectangle((6, 9, w + 6, h + 9), radius=radius, fill=INK + (255,))
    d.rounded_rectangle((0, 0, w, h), radius=radius, fill=fill + (255,), outline=outline + (255,), width=5)
    im.paste(content, (pad, pad), content)
    return im


def sticker(text, fill=CORAL, size=46):
    f = font("display", size)
    probe = ImageDraw.Draw(Image.new("RGBA", (10, 10)))
    tw = int(probe.textlength(text, font=f))
    im = Image.new("RGBA", (tw + 64, size + 44), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 4, tw + 60, size + 40), radius=(size + 36) // 2, fill=INK + (255,))
    d.rounded_rectangle((0, 0, tw + 60, size + 34), radius=(size + 34) // 2, fill=fill + (255,), outline=INK + (255,), width=4)
    d.text((30, 10), text, font=f, fill=(255, 255, 255))
    return im.rotate(-3, expand=True, resample=Image.BICUBIC)


def cutout(path):
    im = Image.open(ROOT / path).convert("RGBA")
    return im.crop(im.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox())


def logo():
    return cutout("brand/marketing/logo_master.png")


# ---------------------------------------------------------------- the camera
class Shot:
    """A slow camera move over one source image: from rect a to rect b (x, y, w, h in source px)."""

    def __init__(self, src, a, b, seconds, box):
        self.src, self.a, self.b, self.n, self.box = src, a, b, int(seconds * FPS), box

    def frame(self, i):
        t = i / max(1, self.n - 1)
        t = t * t * (3 - 2 * t)                                   # ease in-out
        r = [self.a[k] + (self.b[k] - self.a[k]) * t for k in range(4)]
        return self.src.resize(self.box[2:], Image.BICUBIC, box=(r[0], r[1], r[0] + r[2], r[1] + r[3]))


def zoom_rects(img, cx, cy, aspect, start=1.0, end=0.55):
    """Rects of the given aspect, from `start` to `end` of the image height, drifting toward (cx, cy)."""
    iw, ih = img.size
    out = []
    for s in (start, end):
        h = ih * s
        w = h * aspect
        if w > iw:
            w = iw; h = w / aspect
        x = min(max(cx - w / 2, 0), iw - w)
        y = min(max(cy - h / 2, 0), ih - h)
        out.append((x, y, w, h))
    return out


# ---------------------------------------------------------------- video
def render_video(segments, out_path, music=None):
    """segments: list of (Shot or still RGBA frame-maker, overlays[(rgba, (x,y), t_in, t_out)], seconds)."""
    total = sum(s["seconds"] for s in segments)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error",
           "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if music and music.exists():
        cmd += ["-i", str(music), "-filter_complex",
                f"[1:a]atrim=0:{total},afade=t=in:st=0:d=0.6,afade=t=out:st={max(0, total - 1.2)}:d=1.2,volume=0.55[a]",
                "-map", "0:v", "-map", "[a]", "-c:a", "aac", "-b:a", "128k"]
    else:   # silent track so every platform accepts the file (and you can add a sound in the app)
        cmd += ["-f", "lavfi", "-t", str(total), "-i", "anullsrc=r=44100:cl=stereo",
                "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "96k"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "21",
            "-movflags", "+faststart", "-shortest", str(out_path)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    for seg in segments:
        n = int(seg["seconds"] * FPS)
        for i in range(n):
            t = i / FPS
            base = Image.new("RGBA", (W, H), CREAM + (255,))
            if seg.get("shot"):
                shot = seg["shot"]
                fr = shot.frame(min(i, shot.n - 1)).convert("RGBA")
                base.paste(fr, shot.box[:2])
            for rgba, xy, t_in, t_out in seg.get("overlays", []):
                if t_in <= t <= t_out:
                    a = min(1.0, (t - t_in) / 0.35, (t_out - t) / 0.35) if t_out - t_in > 0.7 else 1.0
                    lay = rgba if a >= 0.999 else _fade(rgba, a)
                    base.alpha_composite(lay, (int(xy[0]), int(xy[1])))
            p.stdin.write(np.asarray(base.convert("RGB")).tobytes())
    p.stdin.close()
    if p.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {out_path.name}")
    return total


def _fade(rgba, a):
    r = rgba.copy()
    r.putalpha(rgba.getchannel("A").point(lambda v: int(v * a)))
    return r


def end_card_overlays(t0, seconds):
    """The last few seconds: logo, Pip and Remi, and where the free printables are."""
    lg = logo(); lg.thumbnail((860, 380), Image.LANCZOS)
    pair = cutout("brand/art/pip_remi_spot_color.png"); pair.thumbnail((620, 620), Image.LANCZOS)
    tag = text_block("Free printables and Pip's monthly letter", font("story", 50), 1000, INK)
    url = sticker(SITE, MINT, 50)
    panel = Image.new("RGBA", (W, H), CREAM + (255,))
    return [(panel, (0, 0), t0, t0 + seconds),
            (lg, ((W - lg.width) / 2, 300), t0, t0 + seconds),
            (pair, ((W - pair.width) / 2, 700), t0, t0 + seconds),
            (tag, ((W - tag.width) / 2, 1360), t0, t0 + seconds),
            (url, ((W - url.width) / 2, 1520), t0, t0 + seconds)]


# ---------------------------------------------------------------- post types
def machine_post(post, out, music):
    house = Image.open(ROOT / "brand/web-art/house.png").convert("RGB")
    px, py = SPOTS[post["machine"]]
    cx, cy = house.width * px / 100, house.height * py / 100
    box = (0, 360, W, 1350)                        # art area: 1080 x 1350 (4:5) under the hook
    a, b = zoom_rects(house, cx, cy, W / 1350, 1.0, 0.5)
    shot = Shot(house, a, b, 0, box)
    hook = card(text_block(post["hook"], font("story", 66), 900), pad=30)
    lines = post.get("lines", [])[:3]
    ask = post.get("ask", "")
    t = 0.0
    overlays = [(hook, ((W - hook.width) / 2, 60), 0.3, 99)]
    t = 3.2
    for ln in lines:
        c = card(text_block(ln, font("story", 58), 860), pad=28)
        overlays.append((c, ((W - c.width) / 2, 1430), t, t + 2.6)); t += 2.8
    if ask:
        c = card(text_block(ask, font("story", 54), 880), pad=28, fill=(255, 241, 214))
        overlays.append((c, ((W - c.width) / 2, 1430), t, t + 3.0)); t += 3.2
    art_secs = t + 0.3
    shot.n = int(art_secs * FPS)
    end = 3.0
    segs = [{"shot": shot, "overlays": overlays, "seconds": art_secs},
            {"overlays": end_card_overlays(0, end), "seconds": end}]
    files = {}
    dur = render_video(segs, out / f"{post['day']}_video.mp4", music)
    files["video"] = f"{post['day']}_video.mp4"

    # Instagram carousel: 3 slides, 1080x1350
    crop = house.crop(tuple(int(v) for v in (b[0], b[1], b[0] + b[2], b[1] + b[3]))).resize((1080, 1350), Image.LANCZOS).convert("RGBA")
    s1 = crop.copy(); s1.alpha_composite(card(text_block(post["hook"], font("story", 62), 900), pad=28), (int((W - 1000) / 2), 50))
    s2 = Image.new("RGBA", (1080, 1350), CREAM + (255,))
    pip = cutout("brand/web-art/pip_sure.png"); pip.thumbnail((520, 640), Image.LANCZOS)
    s2.alpha_composite(pip, ((1080 - pip.width) // 2, 640))
    body = text_block(" ".join(lines), font("story", 58), 900, INK, max_lines=6)
    s2.alpha_composite(body, ((1080 - body.width) // 2, 140))
    s3 = Image.new("RGBA", (1080, 1350), PAPER + (255,))
    st = sticker("Ask at dinner", CORAL, 48); s3.alpha_composite(st, ((1080 - st.width) // 2, 170))
    qtext = ask.replace("Ask at dinner:", "").strip() or ask
    qtext = qtext[:1].upper() + qtext[1:]
    q = text_block(qtext, font("story", 72), 900, INK, max_lines=5)
    s3.alpha_composite(q, ((1080 - q.width) // 2, 360))
    lg = logo(); lg.thumbnail((620, 280), Image.LANCZOS); s3.alpha_composite(lg, ((1080 - lg.width) // 2, 960))
    u = text_block(SITE, font("bold", 40), 900, SOFT); s3.alpha_composite(u, ((1080 - u.width) // 2, 1250))
    for i, s in enumerate((s1, s2, s3), 1):
        s.convert("RGB").save(out / f"{post['day']}_slide{i}.jpg", quality=88, optimize=True)
    files["slides"] = [f"{post['day']}_slide{i}.jpg" for i in (1, 2, 3)]
    pin = Image.new("RGBA", (1000, 1500), CREAM + (255,))
    pc = crop.resize((1000, 1250), Image.LANCZOS); pin.paste(pc, (0, 250))
    pin.alpha_composite(text_block(post["hook"], font("story", 58), 920, INK, max_lines=3), (40, 40))
    pin.convert("RGB").save(out / f"{post['day']}_pin.jpg", quality=88, optimize=True)
    files["pin"] = f"{post['day']}_pin.jpg"
    return files, dur


def printable_post(post, out):
    page = Image.open(ROOT / post["image"]).convert("RGB")
    def compose(w, h, name):
        im = Image.new("RGBA", (w, h), PAPER + (255,))
        st = sticker("Free printable", CORAL, 50)
        im.alpha_composite(st, ((w - st.width) // 2, 50))
        hook = text_block(post["hook"], font("story", 60), w - 120, INK, max_lines=3)
        im.alpha_composite(hook, ((w - hook.width) // 2, 70 + st.height))
        top = 110 + st.height + hook.height
        p = page.copy(); p.thumbnail((w - 220, h - top - 170), Image.LANCZOS)
        sh = Image.new("RGBA", (p.width + 16, p.height + 16), INK + (255,))
        im.alpha_composite(sh, ((w - p.width) // 2 + 6, top + 10))
        im.paste(p, ((w - p.width) // 2, top))
        u = text_block(SITE + "/free", font("bold", 42), w - 100, SOFT)
        im.alpha_composite(u, ((w - u.width) // 2, h - 110))
        im.convert("RGB").save(out / name, quality=88, optimize=True)
    compose(1080, 1350, f"{post['day']}_image.jpg")
    compose(1000, 1500, f"{post['day']}_pin.jpg")
    return {"image": f"{post['day']}_image.jpg", "pin": f"{post['day']}_pin.jpg"}, 0


def book_page_post(post, out, music):
    d = ROOT / post["book"]
    pages = [Image.open(d / "preview" / f"page_{n:02d}.png").convert("RGB") for n in post["pages"][:3]]
    box = (0, 420, W, W)                           # the square page, under the hook
    hook = card(text_block(post["hook"], font("story", 64), 900), pad=30)
    title = json.loads((d / "book.json").read_text(encoding="utf-8-sig")).get("title", "")
    from_book = sticker(f"From the book: {title}" if title else "From the book", MINT, 40)
    segs, t = [], 0.0
    for k, pg in enumerate(pages):
        a = (0, 0, pg.width, pg.height)
        m = pg.width * 0.07
        b = (m * (1 if k % 2 == 0 else 0.4), m, pg.width - 2 * m, pg.height - 2 * m)
        secs = 5.0
        ov = [(hook, ((W - hook.width) / 2, 80), 0.3 if k == 0 else 0, 99),
              (from_book, ((W - from_book.width) / 2, 1528), 0.6 if k == 0 else 0, 99)]
        segs.append({"shot": Shot(pg, a, b, secs, box), "overlays": ov, "seconds": secs})
    line = card(text_block(post.get("line", ""), font("story", 76), 900), pad=34, fill=(255, 241, 214))
    if post.get("line"):
        last = segs[-1]
        last["overlays"].append((line, ((W - line.width) / 2, 1655), 1.2, 99))
        last["seconds"] += 1.0; last["shot"].n = int(last["seconds"] * FPS)
    segs.append({"overlays": end_card_overlays(0, 3.0), "seconds": 3.0})
    dur = render_video(segs, out / f"{post['day']}_video.mp4", music)
    pin = Image.new("RGBA", (1000, 1500), CREAM + (255,))
    p = pages[0].resize((1000, 1000), Image.LANCZOS); pin.paste(p, (0, 300))
    pin.alpha_composite(text_block(post["hook"], font("story", 60), 920, INK, max_lines=3), (40, 50))
    u = text_block(SITE, font("bold", 40), 900, SOFT); pin.alpha_composite(u, ((1000 - u.width) // 2, 1360))
    pin.convert("RGB").save(out / f"{post['day']}_pin.jpg", quality=88, optimize=True)
    return {"video": f"{post['day']}_video.mp4", "pin": f"{post['day']}_pin.jpg"}, dur


def preview_frames(video, out, stem, seconds):
    """Three stills (start / middle / end) so the Marketing Check can look at the video."""
    n = int(seconds * FPS)
    want = {int(n * 0.15): "start", n // 2: "middle", max(0, n - 20): "end"}
    reader = imageio_ffmpeg.read_frames(str(video))
    info = next(reader)
    w, h = info["size"]
    for i, fr in enumerate(reader):                      # stream: never hold more than one frame
        if i in want:
            arr = np.frombuffer(fr, dtype=np.uint8).reshape(h, w, 3)
            Image.fromarray(arr).resize((540, 960)).save(out / f"check_{stem}_{want[i]}.jpg", quality=85)
    reader.close()


def main(week_dir):
    wd = pathlib.Path(week_dir)
    if not wd.is_absolute():
        wd = ROOT / wd
    week = json.loads((wd / "week.json").read_text(encoding="utf-8-sig"))
    out = wd / "out"
    out.mkdir(exist_ok=True)
    music_files = sorted((ROOT / "brand" / "music").glob("*.m4a")) + sorted((ROOT / "brand" / "music").glob("*.mp3"))
    manifest = []
    for i, post in enumerate(week["posts"]):
        music = music_files[(sum(map(ord, week["week"])) + i) % len(music_files)] if music_files else None
        kind = post["kind"]
        if kind == "machine":
            files, dur = machine_post(post, out, music)
        elif kind == "printable":
            files, dur = printable_post(post, out)
        elif kind == "book_page":
            files, dur = book_page_post(post, out, music)
        else:
            raise SystemExit(f"unknown post kind: {kind}")
        if files.get("video"):
            preview_frames(out / files["video"], out, post["day"], dur)
        manifest.append({"day": post["day"], "kind": kind, "files": files, "seconds": round(dur, 1),
                         "music": music.name if music else None})
        print(f"{post['day']}: {kind} -> {', '.join(sum([v if isinstance(v, list) else [v] for v in files.values()], []))}"
              + (f" ({dur:.1f}s video)" if dur else ""))
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
