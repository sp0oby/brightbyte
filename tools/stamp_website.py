"""Give the website's CSS and JS links a version stamp (?v=<hash of the file>), so browsers always
fetch a changed stylesheet or script instead of reusing an old saved copy.

    python tools/stamp_website.py

Run it after editing website/assets/css or website/assets/js (it's safe to run any time; unchanged
files keep the same stamp).
"""
import hashlib
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
WEB = ROOT / "website"
ASSETS = ["assets/css/site.css", "assets/js/site.js", "assets/js/config.js"]


def main():
    stamps = {a: hashlib.sha256((WEB / a).read_bytes()).hexdigest()[:10] for a in ASSETS}
    changed = 0
    for page in WEB.rglob("*.html"):
        s = page.read_text(encoding="utf-8")
        new = s
        for a, h in stamps.items():
            new = re.sub(rf'(["\'])/{re.escape(a)}(\?v=[0-9a-f]*)?\1', rf'\1/{a}?v={h}\1', new)
        if new != s:
            page.write_text(new, encoding="utf-8")
            changed += 1
            print("stamped", page.relative_to(ROOT))
    print(f"{changed} page(s) updated; " + ", ".join(f"{pathlib.Path(a).name}={h}" for a, h in stamps.items()))


if __name__ == "__main__":
    main()
