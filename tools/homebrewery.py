#!/usr/bin/env python3
"""Write the web fonts Homebrewery uses into a checkout of its repository.

    pip install -r tools/requirements-site.txt
    python tools/homebrewery.py ../homebrewery

Its files keep their names and line metrics, so its stylesheets need no change and
no line of text moves up or down. To stay small they hold the letters of
the European languages, Turkish and Vietnamese, and are not hinted, like the old ones.
"""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

ROOT = Path(__file__).resolve().parent.parent
FOLDER = "themes/fonts/5e"

FILES = {
    **{f"Bookinsanity{s}": f"Bookinsanity/Bookinsanity{s}" for s in ("", " Bold", " Italic", " Bold Italic")},
    **{f"Scaly Sans{s}": f"Scaly Sans/Scaly Sans{s}" for s in ("", " Bold", " Italic", " Bold Italic")},
    "Scaly Sans Caps": "Scaly Sans Caps/Scaly Sans Caps",
    "Mr Eaves Small Caps": "Mr Eaves/Mr Eaves Small Caps",
    "Nodesto Caps Condensed": "Nodesto Caps Condensed/Nodesto Caps Condensed",
    **{f"Nodesto Caps Condensed {s}": f"Nodesto Caps Condensed/NodestoCapsCondensed-{s}" for s in ("Bold", "Italic", "Bold Italic")},
    "Nodesto Caps Wide": "Nodesto Caps Condensed/Nodesto Caps Wide",
    "Solbera Imitation Tweak": "Solbera Imitation/Solbera Imitation",
}
# Latin-1, Latin Extended-A, Romanian, Vietnamese, combining marks, and signs
UNICODES = [
    *range(0x20, 0x7F), *range(0xA0, 0x180), 0x192, 0x1A0, 0x1A1, 0x1AF, 0x1B0, *range(0x218, 0x21C), 0x2C6, 0x2C7, *range(0x2D8, 0x2DE),
    *range(0x300, 0x370), 0x1E9E, *range(0x1EA0, 0x1EFA), *range(0x2010, 0x2045), 0x20AC, 0x2116, 0x2122, 0x2212, 0x25CC,
]
FEATURES = ["ccmp", "locl", "kern", "mark", "mkmk"]

# Drop caps are painted by a gradient that ends at a line box of 1em. Ink above or
# below it is cut off, so tall accented capitals are made to fit: (bottom, top) in em,
# and how far a letter may leave the baseline before it is made smaller.
BOX, GIVE = (-0.155, 0.835), 0.05


def fit_drop_caps(font):
    glyphs, glyf, metrics = font.getGlyphSet(), font["glyf"], font["hmtx"].metrics
    upm = font["head"].unitsPerEm
    low, high, give = (v * upm for v in (*BOX, GIVE))
    new = {}
    for code, name in font.getBestCmap().items():
        pen = BoundsPen(glyphs)
        glyphs[name].draw(pen)
        if not chr(code).isalpha() or not pen.bounds or pen.bounds[3] < 0.5 * upm:
            continue
        _, y0, _, y1 = pen.bounds
        size = min(1, (high + give) / y1, (high - low) / (y1 - y0), (low - give) / y0 if y0 < 0 else 1)
        size = min(1, int(size * 25) / 25)  # few sizes, so that equal shapes compress
        shift = min(high - size * y1, 0) or max(low - size * y0, 0)
        if size < 1 or shift:
            drawn = TTGlyphPen(None)
            glyphs[name].draw(TransformPen(drawn, (size, 0, 0, size, 0, shift)))
            new[name] = drawn.glyph(), round(metrics[name][0] * size)
    for name, (glyph, advance) in new.items():
        glyf[name] = glyph
        glyph.recalcBounds(glyf)
        metrics[name] = advance, glyph.xMin


def export(source, target):
    font, old = TTFont(source), TTFont(target)
    options = Options(layout_features=FEATURES, hinting=False, desubroutinize=True, drop_tables=["FFTM", "DSIG"], name_IDs=["*"], notdef_outline=True, glyph_names=False)
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=UNICODES)
    subsetter.subset(font)
    if "Solbera" in target.stem:
        fit_drop_caps(font)
    k = font["head"].unitsPerEm / old["head"].unitsPerEm
    for table, fields in (("hhea", "ascent descent lineGap"), ("OS/2", "sTypoAscender sTypoDescender sTypoLineGap usWinAscent usWinDescent")):
        for field in fields.split():
            setattr(font[table], field, round(getattr(old[table], field) * k))
    flag = 1 << 7
    font["OS/2"].fsSelection = font["OS/2"].fsSelection & ~flag | old["OS/2"].fsSelection & flag
    font.flavor = "woff2"
    before = target.stat().st_size
    font.save(target)
    return target.name, len(font.getBestCmap()), before, target.stat().st_size


def main():
    folder = Path(sys.argv[1]) / FOLDER
    with ProcessPoolExecutor() as pool:
        jobs = [pool.submit(export, ROOT / f"{ours}.otf", folder / f"{theirs}.woff2") for theirs, ours in FILES.items()]
        for job in jobs:
            name, size, before, after = job.result()
            print(f"{name}: {size} characters, {before / 1024:.0f} -> {after / 1024:.0f} KB")


if __name__ == "__main__":
    main()
