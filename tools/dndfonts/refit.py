"""Improvements taken over from Homebrewery's versions of these fonts.

Homebrewery (github.com/naturalcrit/homebrewery) tuned some of the fonts for its
pages. Their files in sources/Homebrewery serve as the measure: our outlines are
scaled and moved to the size and place a character has there.
"""

from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont

ELLIPSIS_SIDE = 0.02  # the space at each side of it, in ems
STEP = 200  # scales are read to 1/200; the rest is rounding in the web font


class Fit:
    """Scale, shift and advance per character. `tune` maps an outline, slant included."""

    def __init__(self, path, font):
        self.donor, self.font = TTFont(path), font
        self.upm = font["head"].unitsPerEm
        self.k = self.upm / self.donor["head"].unitsPerEm
        self.table = {}
        for code in font.getBestCmap():
            if code in self.donor.getBestCmap():
                self.table[chr(code)] = self._measure(chr(code))
        if " " in self.table:  # one of their fonts has no fixed space
            self.table["\u00a0"] = self.table[" "]
        if "…" in self.table:
            # upstream it covers the letter before it, and at Homebrewery the one after it
            sx, sy, dx, dy, _ = self.table["…"]
            (x0, _, x1, _), _ = self._box(font, "…")
            side = round(ELLIPSIS_SIDE * self.upm)
            self.table["…"] = sx, sy, side - sx * x0, dy, sx * (x1 - x0) + 2 * side

    @staticmethod
    def _box(font, char):
        glyphs = font.getGlyphSet()
        glyph = glyphs[font.getBestCmap()[ord(char)]]
        pen = BoundsPen(glyphs)
        glyph.draw(pen)
        return pen.bounds, glyph.width

    def _measure(self, char):
        (new, wide), (old, _) = self._box(self.donor, char), self._box(self.font, char)
        if not new or not old:
            return 1, 1, 0, 0, wide * self.k
        new = [v * self.k for v in new]
        size = lambda i: round((new[i + 2] - new[i]) / (old[i + 2] - old[i]) * STEP) / STEP
        sx, sy = size(0), size(1)
        # figures and thin signs are too small to tell a scale of 1.005 from rounding
        sx, sy = (1 if abs(s - 1) <= 0.01 else s for s in (sx, sy))
        place = lambda i, s: (new[i] + new[i + 2] - s * (old[i] + old[i + 2])) / 2
        return sx, sy, place(0, sx), place(1, sy), wide * self.k

    def __contains__(self, char):
        return char in self.table
