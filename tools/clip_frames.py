"""
Pull 3 still frames (start, middle, end) out of each marketing clip so a vision agent can check them.

Usage:  python tools/clip_frames.py books/<book-id>
Reads   books/<id>/marketing/videos/clip_*.mp4
Writes  books/<id>/marketing/videos/check_<clip>_<start|middle|end>.png  (+ prints duration/size)
"""

import pathlib
import sys

import imageio.v3 as iio
from PIL import Image


def main(book_dir):
    vdir = pathlib.Path(book_dir) / "marketing" / "videos"
    clips = sorted(vdir.glob("clip_*.mp4"))
    if not clips:
        print("no clips found")
        return
    for clip in clips:
        frames = list(iio.imiter(str(clip)))
        n = len(frames)
        for label, i in (("start", 0), ("middle", n // 2), ("end", n - 1)):
            im = Image.fromarray(frames[i])
            im.thumbnail((540, 960))
            im.save(vdir / f"check_{clip.stem}_{label}.png")
        h, w = frames[0].shape[:2]
        print(f"{clip.name}: {n} frames, {w}x{h}, saved start/middle/end stills")


if __name__ == "__main__":
    main(sys.argv[1])
