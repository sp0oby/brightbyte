"""Assemble "Pip finds the AI in your house" episodes from their animated clips.

    python tools/make_episode.py                 every episode whose 3 clips exist
    python tools/make_episode.py 03-tablet-cat   one episode

Reads   social/library/episodes.json and social/library/clips/<id>_<n>.mp4 (n = 1..3, any size)
Writes  social/library/out/<id>.mp4   1080x1920, 30 fps, H.264 + AAC, about 20 s:
          hook card on top the whole time · one caption line per shot · a "big idea" beat on the
          last frame · the brand end card · music from brand/music/
        social/library/out/<id>.txt   the Instagram and TikTok captions, ready to paste
        social/library/out/check_<id>.jpg  a strip of stills for a quick look
"""
import json
import pathlib
import subprocess
import sys

import imageio_ffmpeg
import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import make_social_week as sw  # noqa: E402  (brand fonts, cards, stickers, end card)

ROOT = sw.ROOT
LIB = ROOT / "social" / "library"
W, H, FPS = sw.W, sw.H, sw.FPS
FF = imageio_ffmpeg.get_ffmpeg_exe()
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def clip_frames(path, max_s=None):
    """Yield the clip's frames as 1080x1920 RGB arrays at 30 fps (cropped to fill, never stretched).
    max_s cuts the clip short (a shot's optional "max_s" in episodes.json, for clips that drift at the end)."""
    vf = f"fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    p = subprocess.Popen([FF, "-loglevel", "error", "-i", str(path)] + (["-t", str(max_s)] if max_s else []) + ["-vf", vf, "-f", "rawvideo",
                          "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE, creationflags=NOWIN)
    size = W * H * 3
    while True:
        buf = p.stdout.read(size)
        if len(buf) < size:
            break
        yield np.frombuffer(buf, dtype=np.uint8).reshape(H, W, 3)
    p.wait()


def fade_in(t, t0, d=0.35):
    return max(0.0, min(1.0, (t - t0) / d))


def build(ep, music):
    eid = ep["id"]
    clips = [LIB / "clips" / f"{eid}_{n}.mp4" for n in (1, 2, 3)]
    missing = [c.name for c in clips if not c.exists()]
    if missing:
        print(f"{eid}: skipped, missing {', '.join(missing)}")
        return None
    out = LIB / "out"
    out.mkdir(parents=True, exist_ok=True)
    hook = sw.card(sw.text_block(ep["hook"], sw.font("story", 64), 900), pad=30)
    lines = [sw.card(sw.text_block(s["line"], sw.font("story", 56), 880), pad=28) for s in ep["shots"]]
    idea_st = sw.sticker("The big idea", sw.CORAL, 60)
    idea = sw.card(sw.text_block(ep["big_idea"], sw.font("story", 78), 880), pad=40, fill=(255, 241, 214))
    end = sw.end_card_overlays(0, 99)

    target = out / f"{eid}.mp4"
    cmd = [FF, "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
           "-r", str(FPS), "-i", "-"]
    music_args = ["-i", str(music)] if music else ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
    enc = subprocess.Popen(cmd + music_args + [
        "-filter_complex", "[1:a]afade=t=in:st=0:d=0.5,volume=0.55[a]", "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(target)],
        stdin=subprocess.PIPE, creationflags=NOWIN)

    stills, n_frames, raw = [], 0, None

    def emit(img):
        nonlocal n_frames
        enc.stdin.write(np.asarray(img.convert("RGB")).tobytes())
        n_frames += 1

    for k, clip in enumerate(clips):
        for i, fr in enumerate(clip_frames(clip, ep["shots"][k].get("max_s"))):
            t = i / FPS
            raw = Image.fromarray(fr)
            base = raw.convert("RGBA")
            base.alpha_composite(hook, ((W - hook.width) // 2, 70))
            a = fade_in(t, 0.25)
            ln = lines[k] if a >= 1 else sw._fade(lines[k], a)
            base.alpha_composite(ln, ((W - ln.width) // 2, H - ln.height - 150))
            emit(base)
            if i == 60:
                stills.append(base.copy())
    # the big idea: hold the last frame, soften it, put the idea on it (2.6 s)
    held = Image.blend(raw, Image.new("RGB", (W, H), sw.CREAM), 0.55).convert("RGBA")
    for i in range(int(2.6 * FPS)):
        a = fade_in(i / FPS, 0.0, 0.4)
        f = held.copy()
        y = 760
        f.alpha_composite(idea_st if a >= 1 else sw._fade(idea_st, a), ((W - idea_st.width) // 2, y - idea_st.height - 18))
        f.alpha_composite(idea if a >= 1 else sw._fade(idea, a), ((W - idea.width) // 2, y))
        emit(f)
        if i == 40:
            stills.append(f.copy())
    # end card (3 s)
    card = Image.new("RGBA", (W, H), sw.CREAM + (255,))
    for lay, xy, *_ in end:
        card.alpha_composite(lay, (int(xy[0]), int(xy[1])))
    for _ in range(3 * FPS):
        emit(card)
    stills.append(card)
    enc.stdin.close()
    if enc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed for {eid}")

    strip = Image.new("RGB", (len(stills) * 270, 480), (60, 60, 60))
    for i, s in enumerate(stills):
        strip.paste(s.convert("RGB").resize((270, 480)), (i * 270, 0))
    strip.save(out / f"check_{eid}.jpg", quality=85)
    cap = ep.get("captions", {})
    (out / f"{eid}.txt").write_text(f"INSTAGRAM\n{cap.get('instagram', '')}\n\nTIKTOK\n{cap.get('tiktok', '')}\n",
                                    encoding="utf-8")
    secs = n_frames / FPS
    print(f"{eid}: {secs:.1f}s -> {target.relative_to(ROOT)}")
    return secs


def main(argv):
    eps = json.loads((LIB / "episodes.json").read_text(encoding="utf-8"))["episodes"]
    music = sorted((ROOT / "brand" / "music").glob("*.mp3"))
    want = set(argv)
    for i, ep in enumerate(eps):
        if want and ep["id"] not in want:
            continue
        build(ep, music[i % len(music)] if music else None)


if __name__ == "__main__":
    main(sys.argv[1:])
