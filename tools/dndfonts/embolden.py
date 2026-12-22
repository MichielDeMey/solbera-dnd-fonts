"""Make a Bold out of a finished regular by widening every stroke.

Mr Eaves was only ever drawn in one weight. This is what programs do on the fly when
they are asked for the missing Bold, done once and properly: letters are spaced for
their new width, and the result is hinted like every other font.
"""

import pathops
from fontTools.pens.t2CharStringPen import T2CharStringPen

from .geometry import combine, glyph_path, move, union

MITER_LIMIT = 4
WEIGHT_BOLD = 700
MAC_BOLD = 1 << 0
SELECTION_BOLD, SELECTION_REGULAR = 1 << 5, 1 << 6


def alike(a, b):
    """Whether two outlines have the same shape, at any size."""
    # rounding drops a segment here and there
    if abs(len(list(a.segments)) - len(list(b.segments))) > 2:
        return False
    traits = []
    for path in (a, b):
        x0, y0, x1, y1 = path.bounds
        width, height = x1 - x0, y1 - y0
        traits.append((width / height, abs(path.area) / (width * height)))
    return all(abs(m / n - 1) < 0.04 for m, n in zip(*traits))


def widened(path, stroke, fine=()):
    """The outline grown by half of `stroke` on every side.

    Contours shaped like one of the `fine` outlines grow by half as much.
    """
    shape, fine = union(path), [union(f) for f in fine]
    halves = {stroke: [], stroke / 2: []}
    for contour in shape.contours:
        halves[stroke / 2 if any(alike(contour, f) for f in fine) else stroke].append(contour)
    rings = []
    for width, group in halves.items():
        ring = combine(*group)
        ring.stroke(width, pathops.LineCap.BUTT_CAP, pathops.LineJoin.MITER_JOIN, MITER_LIMIT)
        ring.convertConicsToQuads()
        rings.append(ring)
    # In one go: resolved on its own first, the ring of a few letters loses parts
    return union(combine(shape, *rings))


def embolden(font, stroke, fine=()):
    """Widen all glyphs of a CFF font in place.

    Letters gain the stroke in advance width, so the white between them stays as it
    was. Marks keep their zero width but move along with the letters: GPOS places
    them by anchors, which stay where they are, so both have to shift alike.
    """
    top = font["CFF "].cff.topDictIndex[0]
    glyphs = font.getGlyphSet()
    paths = {name: glyph_path(glyphs, name) for name in font.getGlyphOrder()}
    metrics = font["hmtx"].metrics
    for name, path in paths.items():
        advance = metrics[name][0]
        advance += stroke if advance else 0
        left = 0
        if len(list(path.segments)):
            path = move(widened(path, stroke, fine), stroke / 2)
            left = round(path.bounds[0])
        width = None if advance == top.Private.defaultWidthX else advance - top.Private.nominalWidthX
        pen = T2CharStringPen(width, None, roundTolerance=0.5)
        path.draw(pen)
        top.CharStrings[name] = pen.getCharString(private=top.Private, globalSubrs=font["CFF "].cff.GlobalSubrs)
        metrics[name] = (advance, left)


def name_bold(font):
    """Sold as the Bold of the regular, so the B button in Word and the like finds it."""
    names = font["name"]
    family = names.getDebugName(16)
    postscript = names.getDebugName(6).removesuffix(names.getDebugName(17)) + "Bold"
    revision = names.getDebugName(3).partition(";")[0]
    for record in list(names.names):
        text = {2: "Bold", 3: f"{revision};{postscript}", 4: f"{family} Bold", 6: postscript, 17: "Bold"}.get(record.nameID)
        if text:
            names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
    cff = font["CFF "].cff
    cff.fontNames = [postscript]
    cff.topDictIndex[0].FullName, cff.topDictIndex[0].Weight = f"{family} Bold", "Bold"
    font["head"].macStyle |= MAC_BOLD
    font["OS/2"].usWeightClass = WEIGHT_BOLD
    font["OS/2"].fsSelection = font["OS/2"].fsSelection & ~SELECTION_REGULAR | SELECTION_BOLD
