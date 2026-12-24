#!/usr/bin/env python3
"""Build the npm package with the web fonts Homebrewery uses into _package/.

    pip install -r tools/requirements-site.txt
    python tools/homebrewery.py
    npm publish ./_package

The files have the names and line metrics of the fonts Homebrewery had, so its
stylesheets need no change and no line of text moves up or down. To stay small they
hold the letters of the European languages, Turkish and Vietnamese, and are not hinted.
"""

import json
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.subset import Options, Subsetter
from fontTools.ttLib import TTFont

from dndfonts.writer import VERSION

ROOT = Path(__file__).resolve().parent.parent
PACKAGE = ROOT / "_package"
NAME = "dnd-gent-fonts"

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
# Homebrewery's line metrics, in font units: ascent and descent for hhea, for OS/2 typo
# (with its line gap) and for OS/2 win, and whether the typo ones are to be used
BOOK, SCALY, NODESTO = (782, -234), (839, -240), (1716, -418)
METRICS = {
    "Bookinsanity": (BOOK, (*BOOK, 0), (911, 220), False),
    "Bookinsanity Bold": (BOOK, (*BOOK, 0), (908, 225), False),
    "Bookinsanity Italic": (BOOK, (*BOOK, 0), (908, 218), False),
    "Bookinsanity Bold Italic": (BOOK, (*BOOK, 0), (908, 225), False),
    "Scaly Sans": ((874, -258), (874, -258, 0), (874, 258), True),
    "Scaly Sans Bold": (SCALY, (*SCALY, 0), (868, 252), False),
    "Scaly Sans Italic": (SCALY, (*SCALY, 0), (874, 256), False),
    "Scaly Sans Bold Italic": (SCALY, (*SCALY, 0), (872, 257), False),
    "Scaly Sans Caps": ((700, -300), (700, -300, 0), (868, 245), False),
    "Mr Eaves Small Caps": ((750, -170), (433, -195, 47), (816, 267), False),
    "Nodesto Caps Condensed": (NODESTO, (*NODESTO, 0), (1441, 158), False),
    "Nodesto Caps Condensed Bold": (NODESTO, (*NODESTO, 0), (1461, 178), False),
    "Nodesto Caps Condensed Italic": (NODESTO, (*NODESTO, 0), (1441, 158), False),
    "Nodesto Caps Condensed Bold Italic": (NODESTO, (*NODESTO, 0), (1461, 178), False),
    "Nodesto Caps Wide": (NODESTO, (*NODESTO, 0), (1441, 158), False),
    "Solbera Imitation Tweak": ((1606, -212), (1638, -410, 0), (1606, 212), False),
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
    font = TTFont(source, recalcTimestamp=False)  # the same input gives the same file
    options = Options(layout_features=FEATURES, hinting=False, desubroutinize=True, drop_tables=["FFTM", "DSIG"], name_IDs=["*"], notdef_outline=True, glyph_names=False)
    subsetter = Subsetter(options)
    subsetter.populate(unicodes=UNICODES)
    subsetter.subset(font)
    if "Solbera" in target.stem:
        fit_drop_caps(font)
    hhea, os2 = font["hhea"], font["OS/2"]
    line, typo, win, use_typo = METRICS[target.stem]
    hhea.ascent, hhea.descent, hhea.lineGap = *line, 0
    os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = typo
    os2.usWinAscent, os2.usWinDescent = win
    os2.fsSelection = os2.fsSelection & ~(1 << 7) | use_typo << 7
    font.flavor = "woff2"
    font.save(target)
    return target.name, len(font.getBestCmap()), target.stat().st_size


def package_version():
    """The font version 4.100 is 4.1.0 on npm."""
    major, minor = VERSION.split(".")
    return f"{major}.{minor[0]}.{int(minor[1:])}"


def main():
    shutil.rmtree(PACKAGE, ignore_errors=True)
    shutil.copytree(ROOT / "tools" / "package", PACKAGE)
    folder = PACKAGE / "fonts"
    folder.mkdir()
    manifest = {
        "name": NAME,
        "version": package_version(),
        "description": "Solbera's D&D 5e fonts as web fonts for Homebrewery, with accented letters",
        "keywords": ["dnd", "fonts", "homebrewery", "webfont", "woff2"],
        "homepage": "https://dnd-gent.github.io/solbera-dnd-fonts/",
        "repository": {"type": "git", "url": "git+https://github.com/dnd-gent/solbera-dnd-fonts.git"},
        "license": "CC-BY-SA-4.0",
        "files": ["fonts"],
    }
    (PACKAGE / "package.json").write_text(json.dumps(manifest, indent=2) + "\n")
    with ProcessPoolExecutor() as pool:
        jobs = [pool.submit(export, ROOT / f"{ours}.otf", folder / f"{theirs}.woff2") for theirs, ours in FILES.items()]
        for job in jobs:
            name, count, size = job.result()
            print(f"{name}: {count} characters, {size / 1024:.0f} KB")
    print(f"{NAME} {manifest['version']} in {PACKAGE}")


if __name__ == "__main__":
    main()
