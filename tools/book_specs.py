"""Print specs per product, shared by the interior, cover and preflight tools (KDP paperback)."""

BLEED = 0.125   # inches added to outside edge + top + bottom when a book prints to the edge

SPECS = {
    "coloring": {
        "trim_w": 8.5, "trim_h": 11.0, "bleed": False,
        "spine_per_page": 0.002252,          # white paper, black & white interior
        "interior": "Black & white interior, white paper",
        "thumb_aspect": 4 / 3,
    },
    "picture": {
        "trim_w": 8.5, "trim_h": 8.5, "bleed": True,
        "spine_per_page": 0.002347,          # premium color, white paper
        "interior": "Premium color interior, white paper",
        "thumb_aspect": 1.0,
    },
}


def spec_for(book):
    return SPECS.get(book.get("product") or ("picture" if book.get("spreads") else "coloring"))


def interior_page_size(spec):
    """Interior PDF page size in inches (KDP: bleed adds 0.125 to width and 0.25 to height)."""
    if spec["bleed"]:
        return spec["trim_w"] + BLEED, spec["trim_h"] + 2 * BLEED
    return spec["trim_w"], spec["trim_h"]


def cover_size(spec, page_count):
    spine = round(page_count * spec["spine_per_page"], 4)
    return 2 * BLEED + 2 * spec["trim_w"] + spine, spec["trim_h"] + 2 * BLEED, spine
