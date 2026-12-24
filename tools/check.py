#!/usr/bin/env python3
"""Verify the built fonts.

1. Languages: every Latin-script language in Google Fonts' language database is
   shaped with HarfBuzz, precomposed and decomposed, in upper and lower case.
   A language passes when no letter falls back to .notdef and every combining
   mark is really attached to its base (positioned by GPOS, not left floating).
2. Upstream: every character the original font had still exists, with the same
   advance width and outline, unless tools/dndfonts/config.py lists it as wrong.
   Where the config moves an accent, the letter below it is unchanged and so is the width.
   A Bold drawn from the regular has the same heights and the same number of parts and
   counters, more weight, and advance widths that are all wider by the same amount.
   Its marks keep clear of the letter and of each other.
   A slanted Bold has the outlines of the upright one, slanted, and the same advance widths.
   The no-break space is as wide as the space, which it was not in many of the originals.
   A Semibold is halfway between its two sources in width, extent and ink, with as many parts.
   Where Homebrewery's sizes and spacing are taken over, the outline is the original's,
   scaled and moved to where theirs is, with their advance width.
3. Kerning: upstream pairs are unchanged, unless the config lists them as wrong, and accented
   letters kern like plain ones. So do Ø Đ Ł Ŧ Œ and the like, as far as their bar leaves room.
   Where Homebrewery's spacing is taken over, no two letters, figures or signs touch:
   they did not upstream, and they do in Homebrewery's own files.
   Those of a Semibold are halfway between those of its two sources.
4. Outlines: no new letter, figure or sign is missing or empty, all marks have zero
   width, accents stand clear of their letter, and characters that are easily drawn
   alike by mistake differ.
5. Hinting: every glyph with an outline carries hints, unless it has no straight or
   level part to hint; those few must stay under 4% of the font.
"""

import logging
import math
import sys
import unicodedata
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
from itertools import combinations, product
from pathlib import Path

import cffsubr
import uharfbuzz as hb
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont
from gflanguages import LoadLanguages

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

from dndfonts import charset as C, spacing  # noqa: E402
from dndfonts.bold import at, curves  # noqa: E402
from dndfonts.config import FONTS  # noqa: E402
from dndfonts.geometry import affine, contours, glyph_path, move, spans, union  # noqa: E402
from dndfonts.source import Source, heavier_font  # noqa: E402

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


def only_accent_moved(new, old, left):
    """The same letter in the same place, with only the accent, its highest part, moved to the left."""
    new, old = (sorted(contours(path), key=lambda c: c.bounds[1]) for path in (new, old))
    if len(new) != len(old) or len(old) < 2:
        return False
    old[-1] = move(old[-1], -left)
    return all(abs(p - q) <= 1 for a, b in zip(new, old) for p, q in zip((*a.bounds, a.area**0.5), (*b.bounds, b.area**0.5)))


def badly_drawn(bold, regular, names):
    """Glyphs of a drawn Bold that changed height, lost or gained a part, or are hardly or far too heavy."""
    out = []
    tall = glyph_path(regular, "H").bounds[3]
    for name in names:
        thin, thick = glyph_path(regular, name), glyph_path(bold, name)
        if not len(list(thin.segments)):
            continue
        thin, thick = union(thin), union(thick)
        a, b = thin.bounds, thick.bounds
        sign = a[3] - a[1] < 0.5 * tall
        moved = not sign and max(abs(a[1] - b[1]), abs(a[3] - b[3])) > 2
        if moved or len(list(thin.contours)) != len(list(thick.contours)) or not 1.1 < thick.area / thin.area < 2.1:
            out.append(name)
    return out


def badly_blended(built, light, heavy, config):
    """Characters that are not halfway between those of two fonts, and why."""
    fonts = [(font.getGlyphSet(), font.getBestCmap()) for font in (light, built, heavy)]
    out = []
    for code in light.getBestCmap():
        if chr(code) in config.rebuild:
            continue
        thin, new, thick = (union(glyph_path(glyphs, cmap[code])) for glyphs, cmap in fonts)
        widths = [glyphs[cmap[0x20 if code == 0xA0 else code]].width for glyphs, cmap in fonts]
        if abs(widths[1] - (widths[0] + widths[2]) / 2) > 0.5:
            out.append((chr(code), "width"))
        if not len(list(thin.segments)):
            continue
        # a moved accent changes where the letter ends on the right or left
        sides = (1, 3) if chr(code) in config.accent_left else range(4)
        if any(abs(new.bounds[i] - (thin.bounds[i] + thick.bounds[i]) / 2) > 5 for i in sides):
            out.append((chr(code), "extent"))
        if not len(list(thin.contours)) == len(list(new.contours)) == len(list(thick.contours)):
            out.append((chr(code), "parts"))
        # what grows both ways has a little less ink halfway than the mean of the two
        if not 0.94 < 2 * new.area / (thin.area + thick.area) < 1.02:
            out.append((chr(code), "ink"))
    return out


def crowded(bold, cmap, white=20):
    """Accented letters of a drawn Bold whose marks nearly touch the letter or each other."""
    out = []
    for code, name in cmap.items():
        if unicodedata.combining(chr(code)) or len(unicodedata.normalize("NFD", chr(code))) < 2:
            continue
        parts = [[at(curve, i / 12) for curve, _ in c for i in range(12)] for c in curves(union(glyph_path(bold, name)))]
        boxes = [(min(x), min(y), -max(x), -max(y)) for x, y in (zip(*part) for part in parts)]
        # counters lie inside another part
        solid = [p for p, a in zip(parts, boxes) if not any(a != b and all(v >= w for v, w in zip(a, b)) for b in boxes)]
        if any(math.dist(p, q) < white for a, b in combinations(solid, 2) for p in a for q in b):
            out.append(chr(code))
    return out


JOINED = {0x31B, 0x327, 0x328, *range(0x334, 0x339)}  # marks drawn onto the letter
PIECES = {0x308: 2, 0x30A: 2, 0x30B: 2, 0x30F: 2, 0x324: 2, 0x325: 2}  # contours, if not one


def touching(font, cmap):
    """Accented letters with fewer parts than the letter and its marks have: some have merged."""
    speck = 1e-4 * glyph_path(font, cmap[0x48]).bounds[3] ** 2 * 4  # left where outlines overlap
    count = lambda name: sum(abs(c.area) > speck for c in union(glyph_path(font, name)).contours)
    out = []
    for code, name in cmap.items():
        base, *marks = unicodedata.normalize("NFD", chr(code))
        if not marks or unicodedata.combining(base) or not C.LATIN.count(chr(code)):
            continue
        apart = [ord(m) for m in marks if ord(m) not in JOINED]
        if not apart or len(apart) < len(marks):
            continue
        above = any(unicodedata.combining(m) == 230 for m in marks)
        plain = {"i": 0x131, "j": 0x237}.get(base, ord(base)) if above else ord(base)
        if count(name) < count(cmap[plain]) + sum(PIECES.get(m, 1) for m in apart):
            out.append(chr(code))
    return out


def same_shape(a, b, tolerance, rows=24):
    """Equal ink on nearly all horizontal cuts. One may just miss a corner that another hits."""
    low, high = b.bounds[1], b.bounds[3]
    missed = 0
    for i in range(rows):
        p, q = (spans(path, low + (i + 0.5) / rows * (high - low)) for path in (a, b))
        missed += len(p) != len(q) or any(abs(x - y) > tolerance for m, n in zip(p, q) for x, y in zip(m, n))
    return missed <= 2


def badly_fitted(built, config):
    """Characters that are not the original outline in the size and place it has in Homebrewery's font."""
    source, out = Source(ROOT / "sources", config), []
    donor, wide = source.fit.donor, config.stretch
    k = source.upm / donor["head"].unitsPerEm
    mine, theirs = built.getGlyphSet(), donor.getGlyphSet()
    for char in source.changed:
        if char == "…":  # overlaps its neighbours in both; checked with the kerning
            continue
        name, other = built.getBestCmap()[ord(char)], donor.getBestCmap().get(ord(char))
        path = glyph_path(mine, name)
        lean = affine(source.path(char), a=wide, c=config.slant * wide)
        advance = theirs[other].width * k if other else source.advance(char)
        good = abs(mine[name].width - advance * wide) <= 1
        if len(list(path.segments)) and good:
            good = same_shape(path, lean, 0.003 * source.upm * wide)
            if other:
                box = glyph_path(theirs, other).bounds
                near = 0.004 * source.upm
                good &= all(abs(a - b * k * w) <= near * w for a, b, w in zip(path.bounds, box, (wide, 1, wide, 1)))
        if not good:
            out.append(char)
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
    if config.fit:
        changed |= {chr(c) for c in old_map}
        problems += [f"{char} is not as in Homebrewery" for char in badly_fitted(built, config)]
    if config.figures:
        changed |= set("0123456789")
        if len({new_glyphs[new_map[ord(c)]].width for c in "0123456789"}) > 2:  # the 1 is a unit narrower in the source
            problems.append("figures differ in width")
    problems += [f"lost U+{code:04X}" for code in old_map if code not in new_map]
    wider = config.bold.wider if config.bold else 0
    widen = lambda width: width + wider if width else 0
    heavy = heavier_font(ROOT / "sources", config) if config.blend else None
    if new_glyphs[new_map[0xA0]].width != new_glyphs[new_map[0x20]].width:
        problems.append("the no-break space is not as wide as the space")
    if heavy:
        problems += [f"{what} of {char} is not halfway" for char, what in badly_blended(built, old, heavy, config)]
    for code, name in old_map.items():
        if chr(code) in changed or heavy:
            continue
        if code not in new_map:
            continue
        if code == 0xA0:
            continue
        if new_glyphs[new_map[code]].width != widen(old_glyphs[name].width):
            problems.append(f"width changed U+{code:04X}")
        elif chr(code) in config.accent_left:
            straight = affine(glyph_path(new_glyphs, new_map[code]), c=-config.lean)
            left = config.accent_left[chr(code)] * glyph_path(old_glyphs, old_map[ord("H")]).bounds[3]
            if not only_accent_moved(straight, glyph_path(old_glyphs, name), left):
                problems.append(f"more than the accent changed U+{code:04X}")
        elif config.oblique:
            slanted, upright = glyph_path(new_glyphs, new_map[code]), glyph_path(old_glyphs, name)
            if len(list(upright.segments)) and not same_shape(slanted, affine(upright, c=config.lean), 2):
                problems.append(f"not slanted right U+{code:04X}")
        elif not config.bold and not same_outline(outline(new_glyphs, new_map[code]), outline(old_glyphs, name)):
            problems.append(f"outline changed U+{code:04X}")

    if config.bold:
        drawn = {name for code, name in old_map.items() if chr(code) not in changed}
        problems += [f"{name} is badly drawn" for name in badly_drawn(new_glyphs, old_glyphs, sorted(drawn))]
        problems += [f"the marks of {char} are too close" for char in crowded(new_glyphs, new_map)]

    if config.style != "ornate":  # ornaments may run into each other
        problems += [f"the marks of {char} touch" for char in touching(new_glyphs, new_map)]
    for one, two in ("£₤", "ƳỾ", "ƴỿ", "×∞", "SꞨ", "8Ꞩ", "PⱣ", "′ʼ"):
        if same_outline(outline(new_glyphs, new_map[ord(one)]), outline(new_glyphs, new_map[ord(two)])):
            problems.append(f"{one} and {two} look the same")

    # Kerning: pairs from upstream survive, and accented letters inherit them
    before = hb.Font(hb.Face(hb.Blob.from_file_path(str(ROOT / "sources" / config.upstream))))
    advance = lambda f, text: sum(p.x_advance for p in shape(f, text)[1])
    kern = lambda f, text: advance(f, text) - sum(advance(f, c) for c in text)
    original = lambda pair: kern(before, pair)
    if heavy:
        file = BytesIO()
        heavy.save(file)
        after = hb.Font(hb.Face(file.getvalue()))
        original = lambda pair: round((kern(before, pair) + kern(after, pair)) / 2)
    for pair in ("AV", "To", "Ty", "LT", "Yo", "We", "av", "ro", "Pa"):
        if config.kind == "dropcaps" and config.fit:
            # a letter that reaches out to the left gets that much room after another letter
            lsb = built["hmtx"][new_map[ord(pair[1])]][1]
            if kern(font, pair) != max(0, -lsb):
                problems.append(f"no room for {pair[1]} in {pair}")
        elif not config.fit and kern(font, pair) != original(pair):
            problems.append(f"kerning changed {pair}")
    if not config.fit:
        # every pair of the characters most text is made of
        pairs = {pair: None for pair in product([*map(chr, range(0x21, 0x7F)), *"‘’“”…–—"], repeat=2)} | config.kerned
        for (one, two), right in pairs.items():
            if not {ord(one), ord(two)} <= set(old_map) or {one, two} & changed:
                continue
            right = original(one + two) if right is None else right
            if kern(font, one + two) != right:
                problems.append(f"{one}{two} kerned {kern(font, one + two)} instead of {right}")
    if config.fit and config.kind != "dropcaps":
        chars, em = [*C.LETTERS[:52], *C.FIGURES, *C.ASCII_SYMBOLS, *C.PUNCTUATION], built["head"].unitsPerEm * config.stretch
        assert set(C.LETTERS[:52]) == set("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz")
        distance = spacing.gaps(new_glyphs, [new_map[ord(c)] for c in chars], built["head"].unitsPerEm)
        for one, two in product(chars, repeat=2):
            space, extra = distance.get((new_map[ord(one)], new_map[ord(two)]), math.inf), kern(font, one + two)
            if space + extra < (spacing.ROOM - spacing.GRID) * em:
                problems.append(f"{one}{two} are too close: {space + extra:.0f}")
            if extra < 0 or extra and space > spacing.ROOM * em:
                problems.append(f"{one}{two} kerned {extra} without need")
    for plain, accented in (("TT", "ŢŤ"), ("Yy", "Ŷỳ"), ("AV", "ĂV"), ("To", "Tō"), ("Yo", "Yǒ"), ("LT", "ĻŢ"), ("We", "Wę"), ("FA", "FĂ"), ("Wa", "Ŵă"), ("‘A", "‘Ą")):
        a, b = kern(font, plain), kern(font, accented)
        if a != b and not (set(accented) & changed and not config.fit):
            problems.append(f"{accented} kerned {b}, {plain} kerned {a}")

    for char, (left, right) in C.KERNED_LIKE.items():
        drawn = {"Ǿ": "Ø", "ǿ": "ø"}.get(char, char)  # these kern like the original Ø, if there is one
        if config.fit or ord(drawn) in old_map and drawn not in changed:
            continue
        for other in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz.,’":
            for pair, plain in ((char + other, right + other), (other + char, other + left)):
                units, like = kern(font, pair), kern(font, plain)
                # a bar may keep it from moving as far
                if units != like and not like < units <= 0:
                    problems.append(f"{pair} kerned {units}, {plain} kerned {like}")
    if not config.fit and kern(font, "ŁT") != kern(font, "LT"):
        problems.append("ŁT is not kerned like LT")

    for char in [*C.LETTERS, *C.FIGURES, *C.ASCII_SYMBOLS, *C.SYMBOLS, *C.SUPERIORS, *C.INFERIORS, *C.FRACTIONS]:
        if ord(char) not in new_map:
            problems.append(f"missing {char} U+{ord(char):04X}")
        elif not outline(new_glyphs, new_map[ord(char)]):
            problems.append(f"empty {char} U+{ord(char):04X}")
    problems += [f"{m} is not zero-width" for m in marks if built["hmtx"][m][0]]
    bare = unhinted(built)
    if len(bare) > 0.04 * len(order):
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
