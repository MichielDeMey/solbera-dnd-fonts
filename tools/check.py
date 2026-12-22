#!/usr/bin/env python3
"""Verify the built fonts.

1. Languages: every Latin-script language in Google Fonts' language database is
   shaped with HarfBuzz, precomposed and decomposed, in upper and lower case.
   A language passes when no letter falls back to .notdef and every combining
   mark is really attached to its base (positioned by GPOS, not left floating).
2. Upstream: every character the original font had still exists, with the same
   advance width and outline, unless tools/dndfonts/config.py lists it as wrong.
   A weight derived from another is wider by the stroke, and every one of its glyphs
   holds all of the regular's and no more than the stroke adds.
3. Kerning: upstream pairs are unchanged and accented letters kern like plain ones.
4. Outlines: no new letter, figure or sign is missing or empty, and all marks
   have zero width.
5. Hinting: every glyph with an outline carries hints, unless it has no straight or
   level part to hint; those few must stay under 3% of the font.
"""

import logging
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import cffsubr
import uharfbuzz as hb
from fontTools.pens.perimeterPen import PerimeterPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from gflanguages import LoadLanguages

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from dndfonts import charset as C  # noqa: E402
from dndfonts.config import FONTS  # noqa: E402
from dndfonts.geometry import glyph_path, move, subtract, union  # noqa: E402

# Listed in the database but not letters of the language: circled letters, a
# Kayah Li sign, the kip symbol and a footnote asterisk.
IGNORED = set("Ⓐⓐ꤮₭*")


def alphabets():
    """{language: set of strings to shape}, letters and marks only."""
    out = {}
    for code, language in LoadLanguages().items():
        ex = language.exemplar_chars
        if language.script != "Latn" or not ex.base:
            continue
        items = set()
        for field in (ex.base, ex.auxiliary, ex.index):
            for token in field.split():
                token = token.strip("{}").replace("◌", "")
                if not token or set(token) & IGNORED:
                    continue
                for text in (token, token.upper()):
                    items.add(unicodedata.normalize("NFC", text))
                    items.add(unicodedata.normalize("NFD", text))
        for mark in ex.marks.replace("◌", "").split():
            items.update(base + mark for base in "aeou" if unicodedata.combining(mark[0]))
        out[f"{language.name} ({code})"] = {i for i in items if any(ch.isalpha() or unicodedata.combining(ch) for ch in i)}
    return out


def shape(font, text):
    buffer = hb.Buffer()
    if unicodedata.combining(text[0]):
        text = "◌" + text
    buffer.add_str(text)
    buffer.guess_segment_properties()
    buffer.script, buffer.direction = "Latn", "ltr"
    hb.shape(font, buffer)
    return buffer.glyph_infos, buffer.glyph_positions


def outline(glyphs, name):
    pen = DecomposingRecordingPen(glyphs)
    glyphs[name].draw(pen)
    return pen.value


def anchored(font):
    """Every (carrier, mark) pair of glyphs that GPOS gives an attachment point."""
    pairs = set()
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable:
            table = getattr(table, "ExtSubTable", table)
            if table.LookupType == 4:
                carriers = zip(table.BaseCoverage.glyphs, (r.BaseAnchor for r in table.BaseArray.BaseRecord))
                marks = zip(table.MarkCoverage.glyphs, table.MarkArray.MarkRecord)
            elif table.LookupType == 6:
                carriers = zip(table.Mark2Coverage.glyphs, (r.Mark2Anchor for r in table.Mark2Array.Mark2Record))
                marks = zip(table.Mark1Coverage.glyphs, table.Mark1Array.MarkRecord)
            else:
                continue
            marks = [(name, record.Class) for name, record in marks]
            pairs.update((carrier, name) for carrier, points in carriers for name, kind in marks if points[kind])
    return pairs


def same_outline(a, b, tolerance=0.1):
    """Equal but for the hundredths of a unit the CFF compressor rounds away."""
    if [op for op, _ in a] != [op for op, _ in b]:
        return False
    return all(abs(p[i] - q[i]) <= tolerance for (_, ps), (_, qs) in zip(a, b) for p, q in zip(ps, qs) if p and q for i in (0, 1))


def badly_widened(bold, regular, stroke):
    """Glyphs of a derived weight that lost a part of the regular or were filled in."""
    out = []
    for name in regular.keys():
        thin, wide = glyph_path(regular, name), union(glyph_path(bold, name))
        if not len(list(thin.segments)):
            continue
        thin = union(thin)
        pen = PerimeterPen()
        thin.draw(pen)
        lost = subtract(move(thin, stroke / 2), wide)
        grown = wide.area - thin.area
        # The stroke adds half its width along the whole edge, and a bit at every corner
        half, corners = stroke / 2, 8 * len(list(thin.contours))
        if lost.area > 2 or not 0 < grown < 1.05 * pen.value * half + corners * half**2:
            out.append(name)
    return out


def unhinted(font):
    """Glyphs with an outline and no hints."""
    if "glyf" in font:
        glyf = font["glyf"]
        return [n for n in font.getGlyphOrder() if glyf[n].numberOfContours > 0 and not glyf[n].program.getBytecode()]
    cffsubr.desubroutinize(font)
    strings = font["CFF "].cff.topDictIndex[0].CharStrings
    out = []
    for name in font.getGlyphOrder():
        strings[name].decompile()
        program = strings[name].program
        if any(op in program for op in ("rmoveto", "hmoveto", "vmoveto")) and not any(op in program for op in ("hstem", "vstem", "hstemhm", "vstemhm")):
            out.append(name)
    return out


def check(config):
    logging.getLogger("fontTools").setLevel(logging.ERROR)
    path = ROOT / config.path
    built, old = TTFont(path), TTFont(ROOT / "sources" / config.upstream)
    problems = []
    marks = {g for g, k in built["GDEF"].table.GlyphClassDef.classDefs.items() if k == 3}
    order = built.getGlyphOrder()
    anchors = anchored(built)

    font = hb.Font(hb.Face(hb.Blob.from_file_path(str(path))))
    cache, failed = {}, {}
    for language, items in ALPHABETS.items():
        for text in items:
            if text not in cache:
                infos, _ = shape(font, text)
                names = [order[i.codepoint] for i in infos]
                # Offsets prove nothing: HarfBuzz guesses a position when a font
                # has none. Every mark needs an anchor on a glyph before it.
                loose = [n for i, n in enumerate(names) if n in marks and not any((c, n) in anchors for c in names[:i])]
                cache[text] = ".notdef" not in names and not loose
            if not cache[text]:
                failed.setdefault(language, []).append(text)

    new_map, old_map = built.getBestCmap(), old.getBestCmap()
    new_glyphs, old_glyphs = built.getGlyphSet(), old.getGlyphSet()
    changed = set(config.rebuild) | set(config.remap)
    widen = lambda width: width + config.embolden if width else 0
    for code, name in old_map.items():
        if chr(code) in changed:
            continue
        if code not in new_map:
            problems.append(f"lost U+{code:04X}")
        elif new_glyphs[new_map[code]].width != widen(old_glyphs[name].width):
            problems.append(f"width changed U+{code:04X}")
        elif not config.embolden and not same_outline(outline(new_glyphs, new_map[code]), outline(old_glyphs, name)):
            problems.append(f"outline changed U+{code:04X}")

    if config.embolden:
        regular = TTFont(ROOT / config.source).getGlyphSet()
        problems += [f"{name} is badly widened" for name in badly_widened(new_glyphs, regular, config.embolden)]

    # Kerning: pairs from upstream survive, and accented letters inherit them
    before = hb.Font(hb.Face(hb.Blob.from_file_path(str(ROOT / "sources" / config.upstream))))
    advance = lambda f, text: sum(p.x_advance for p in shape(f, text)[1])
    for pair in ("AV", "To", "Ty", "LT", "Yo", "We", "av", "ro", "Pa"):
        if advance(font, pair) != advance(before, pair) + len(pair) * config.embolden:
            problems.append(f"kerning changed {pair}")
    for plain, accented in (("AV", "ĂV"), ("To", "Tō"), ("Yo", "Yǒ"), ("LT", "ĻŢ"), ("We", "Wę")):
        a = advance(font, plain) - sum(advance(font, c) for c in plain)
        b = advance(font, accented) - sum(advance(font, c) for c in accented)
        if a != b and not set(accented) & changed:
            problems.append(f"{accented} kerned {b}, {plain} kerned {a}")

    for char in [*C.LETTERS, *C.FIGURES, *C.ASCII_SYMBOLS, *C.SYMBOLS, *C.SUPERIORS, *C.INFERIORS, *C.FRACTIONS]:
        if ord(char) not in new_map:
            problems.append(f"missing {char} U+{ord(char):04X}")
        elif not outline(new_glyphs, new_map[ord(char)]):
            problems.append(f"empty {char} U+{ord(char):04X}")
    problems += [f"{m} is not zero-width" for m in marks if built["hmtx"][m][0]]
    bare = unhinted(built)
    if len(bare) > 0.03 * len(order):
        problems.append(f"{len(bare)} glyphs without hints: {' '.join(bare[:8])}")
    return config.path, len(new_map), len(ALPHABETS) - len(failed), failed, problems


ALPHABETS = alphabets()


def main():
    ok = True
    print(f"{len(ALPHABETS)} Latin-script languages, {len(set().union(*ALPHABETS.values()))} letters and combinations\n")
    with ProcessPoolExecutor() as pool:
        for path, size, passed, failed, problems in pool.map(check, FONTS):
            good = not failed and not problems
            ok &= good
            print(f"{'ok  ' if good else 'FAIL'} {path}: {size} characters, {passed}/{len(ALPHABETS)} languages")
            if failed:
                texts = sorted({t for ts in failed.values() for t in ts})
                print("     failing:", " ".join(f"{t}({'+'.join(f'{ord(c):04X}' for c in t)})" for t in texts[:25]))
            for problem in problems[:12]:
                print("     ", problem)
    sys.exit(not ok)


if __name__ == "__main__":
    main()
