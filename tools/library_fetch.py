"""Download finished library frames or clips and make a contact sheet (helper for the video library).

    python tools/library_fetch.py frames '{"0": "https://...png", ...}'   -> social/library/frames/NN.png
    python tools/library_fetch.py clips  '{"0": "https://...mp4", ...}'   -> social/library/clips/<id>_<n>.mp4
Shot index i = episode (i // 3) and shot (i % 3 + 1), in the order of social/library/episodes.json.
"""
import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
LIB = ROOT / "social" / "library"
PY = ROOT / ".venv" / "Scripts" / "python.exe"


def main(kind, mapping):
    eps = json.loads((LIB / "episodes.json").read_text(encoding="utf-8"))["episodes"]
    items = json.loads(mapping)
    sub = LIB / kind
    sub.mkdir(parents=True, exist_ok=True)
    saved = []
    for idx, url in sorted(items.items(), key=lambda kv: int(kv[0])):
        i = int(idx)
        name = f"{i:02d}.png" if kind == "frames" else f"{eps[i // 3]['id']}_{i % 3 + 1}.mp4"
        subprocess.run([str(PY), str(ROOT / "tools" / "fetch.py"), url, str(sub / name)], check=True,
                       capture_output=True)
        saved.append(sub / name)
    if kind == "frames":
        from PIL import Image
        thumbs = [Image.open(p).convert("RGB") for p in saved]
        for t in thumbs:
            t.thumbnail((240, 427))
        sheet = Image.new("RGB", (len(thumbs) * 245 + 5, 437), (70, 70, 70))
        for k, t in enumerate(thumbs):
            sheet.paste(t, (5 + k * 245, 5))
        sheet.save(ROOT / "_archive" / "scratch-previews" / "library_frames.jpg", quality=85)
    print(f"saved {len(saved)} {kind}: " + ", ".join(p.name for p in saved))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
