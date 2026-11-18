"""
Machine-check a finished book against KDP paperback rules. Never modifies files.

Usage:  python tools/preflight.py books/<book-id>
Writes  books/<id>/preflight.md   (exit code 1 if anything FAILS)
"""

import json
import pathlib
import sys

from pypdf import PdfReader

from book_specs import cover_size, interior_page_size, spec_for

TOL = 0.02   # inches


def fonts_embedded(reader):
    missing = set()
    for page in reader.pages:
        res = page.get("/Resources")
        if res is None:
            continue
        fonts = res.get_object().get("/Font")
        if not fonts:
            continue
        for _, ref in fonts.get_object().items():
            font = ref.get_object()
            if font.get("/Subtype") == "/Type0":
                font = font["/DescendantFonts"][0].get_object()
            desc = font.get("/FontDescriptor")
            if desc is None:
                missing.add(str(font.get("/BaseFont")))
                continue
            desc = desc.get_object()
            if not any(k in desc for k in ("/FontFile", "/FontFile2", "/FontFile3")):
                missing.add(str(font.get("/BaseFont")))
    return missing


def main(book_dir):
    d = pathlib.Path(book_dir)
    checks = []

    def check(name, status, detail):
        checks.append((name, status, detail))

    book = json.loads((d / "book.json").read_text(encoding="utf-8-sig"))
    report = json.loads((d / "build_report.json").read_text(encoding="utf-8-sig"))
    spec = spec_for(book)
    pw, ph = interior_page_size(spec)
    is_picture = bool(book.get("spreads"))

    # interior
    interior = d / "interior.pdf"
    if not interior.exists():
        check("Interior PDF exists", "FAIL", "interior.pdf is missing")
    else:
        r = PdfReader(str(interior))
        n = len(r.pages)
        check("Page count >= 24", "PASS" if n >= 24 else "FAIL", f"{n} pages")
        bad = [i + 1 for i, p in enumerate(r.pages)
               if abs(float(p.mediabox.width) / 72 - pw) > TOL or abs(float(p.mediabox.height) / 72 - ph) > TOL]
        label = f"{spec['trim_w']} x {spec['trim_h']} in" + (" + bleed" if spec["bleed"] else "")
        check(f"Every page is {label}", "PASS" if not bad else "FAIL",
              f"{pw} x {ph} in" if not bad else f"wrong size: pages {bad}")
        missing = fonts_embedded(r)
        check("All fonts embedded", "PASS" if not missing else "FAIL", "ok" if not missing else f"not embedded: {sorted(missing)}")
        low = report.get("min_native_dpi")
        if low is None:
            check("Art resolution", "FAIL", "no art found in build report")
        elif is_picture:
            check("Art resolution", "PASS" if low >= 200 else "WARN",
                  f"lowest native {low} dpi for full-color full-bleed pages"
                  + ("" if low >= 200 else " (soft in print; regenerate those pages at resolution 4k)"))
        else:
            check("Art resolution", "PASS" if low >= 150 else "WARN",
                  f"lowest native {low} dpi, upscaled and printed as crisp 300 dpi line art"
                  + ("" if low >= 150 else " (low — consider resolution 4k)"))

    # cover
    cover = d / "cover.pdf"
    if not cover.exists():
        check("Cover PDF exists", "FAIL", "cover.pdf is missing")
    else:
        cr = PdfReader(str(cover))
        cw = float(cr.pages[0].mediabox.width) / 72
        ch = float(cr.pages[0].mediabox.height) / 72
        n = report.get("page_count", 0)
        exp_w, exp_h, _ = cover_size(spec, n)
        ok = abs(cw - exp_w) <= TOL and abs(ch - exp_h) <= TOL
        check("Cover size matches page count", "PASS" if ok else "FAIL",
              f"{cw:.3f} x {ch:.3f} in (expected {exp_w:.3f} x {exp_h:.3f})")
        miss = fonts_embedded(cr)
        check("Cover fonts embedded", "PASS" if not miss else "FAIL", "ok" if not miss else str(sorted(miss)))
        cdpi = report.get("cover", {}).get("front_art_native_dpi")
        if cdpi:
            check("Cover art resolution", "PASS" if cdpi >= 250 else "WARN",
                  f"{cdpi} dpi native" + ("" if cdpi >= 250 else " (KDP prefers 300; regenerate cover art at 4k)"))

    # content
    if is_picture:
        spreads = book["spreads"]
        no_text = [s["file"] for s in spreads if not s.get("text", "").strip()]
        check("Every story page has words", "PASS" if not no_text else "WARN",
              f"{len(spreads)} story pages" if not no_text else f"wordless pages: {no_text}")
        over = [a for a in report.get("art", []) if a.get("text_overflow")]
        worst = max((a.get("text_area", 0) for a in report.get("art", [])), default=0)
        check("Words fit the pictures (brand limit)", "PASS" if not over else "FAIL",
              f"largest text area {worst:.0%} of a page" if not over else
              "text covers too much of the art on story pages "
              + ", ".join(f"{a['story_page']} ({a['words']} words, {a['text_area']:.0%})" for a in over)
              + " - line_editor must trim them")
        bm = report.get("backmatter", [])
        dupes = sorted({k for k in bm if k != "blank" and bm.count(k) > 1})
        blanks = report.get("blank_pages", 0)
        check("Back pages are unique (no repeats)", "PASS" if not dupes else "FAIL",
              f"{len(bm)} back pages" if not dupes else f"repeated: {dupes}")
        check("No filler blank pages", "PASS" if blanks <= 1 else "WARN",
              f"{blanks} blank" if blanks <= 1 else f"{blanks} blank pages to reach 24 - add story pages or "
                                                   "coloring scenes instead")
        g = book.get("grownups", {})
        check("Grown-ups page explains the AI idea", "PASS" if g.get("idea") and g.get("asks") else "FAIL",
              "idea + questions present" if g.get("idea") else "book.json grownups.idea / asks missing")
    else:
        pages = book.get("pages", [])
        no_cap = [p["file"] for p in pages if not p.get("caption", "").strip()]
        check("Every coloring page teaches an idea (caption)", "PASS" if pages and not no_cap else "FAIL",
              f"{len(pages)} pages" if not no_cap else f"missing captions: {no_cap}")
    check("Back-cover blurb written", "PASS" if book.get("blurb", "").strip() else "FAIL",
          "ok" if book.get("blurb") else "book.json has no blurb")
    packet = d / "kdp_packet.md"
    if packet.exists():
        txt = packet.read_text(encoding="utf-8-sig").lower()
        check("KDP upload packet", "PASS", "kdp_packet.md present")
        check("AI-content disclosure prepared", "PASS" if "ai" in txt and "disclos" in txt else "FAIL",
              "found" if "disclos" in txt else "kdp_packet.md must include the AI-content disclosure answer")
        raw = packet.read_text(encoding="utf-8-sig")
        mism = [f for f in ("title", "subtitle") if book.get(f) and book[f] not in raw]
        if book.get("ages"):
            nums = __import__("re").findall(r"\d+", book["ages"])
            if nums and not all(n in raw for n in nums):
                mism.append("ages")
        check("KDP listing matches the cover", "PASS" if not mism else "FAIL",
              "title, subtitle and ages match" if not mism else f"listing doesn't match the cover for: {mism}")
    else:
        check("KDP upload packet", "FAIL", "kdp_packet.md is missing")

    icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}
    failed = any(s == "FAIL" for _, s, _ in checks)
    lines = [f"# Preflight: {book.get('title', d.name)}", "",
             f"**Result: {'FAIL' if failed else 'PASS'}**", ""]
    lines += [f"- {icon[s]} **{name}**: {detail}" for name, s, detail in checks]
    (d / "preflight.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv[1])
