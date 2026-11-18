"""Brand fonts for every Brightbyte PDF, read from brand/typography.json. TrueType files are
EMBEDDED (KDP requires it). All brand fonts are SIL OFL; Windows fonts are only a fallback."""

import json
import pathlib

from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

BRAND = pathlib.Path(__file__).resolve().parent.parent / "brand"
LOCAL = BRAND / "fonts"
SYSTEM = pathlib.Path(r"C:\Windows\Fonts")
TYPO = json.loads((BRAND / "typography.json").read_text(encoding="utf-8-sig"))


def _register(name, candidates):
    for folder in (LOCAL, SYSTEM):
        for fname in candidates:
            path = folder / fname
            if path.exists():
                pdfmetrics.registerFont(TTFont(name, str(path)))
                return name
    raise SystemExit(f"No font found for {name}. Tried {candidates} in {LOCAL} and {SYSTEM}.")


DISPLAY = _register("BB-Display", [TYPO["display_font"], "LilitaOne-Regular.ttf", "arialbd.ttf"])
BODY = _register("BB-Body", [TYPO["body_font"], "Andika-Regular.ttf", "segoeui.ttf"])
BODY_BOLD = _register("BB-BodyBold", [TYPO["body_bold_font"], "Andika-Bold.ttf", "segoeuib.ttf"])
STORY = _register("BB-Story", [TYPO["story_font"], "Andika-Regular.ttf"])   # the brand read-aloud font
