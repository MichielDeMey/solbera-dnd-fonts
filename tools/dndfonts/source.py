"""A font as published upstream, read as upright outlines."""

from functools import cached_property

from fontTools.ttLib import TTFont
from pathops import LineCap, LineJoin

from .bold import draw_bold
from .case import Case
from .geometry import affine, glyph_path, move, skew, union
from .marks import build_marks
from .refit import Fit


class Source:
    def __init__(self, root, config):
        self.config = config
        self.font = TTFont(root / config.upstream, recalcTimestamp=False)
        if config.bold:
            draw_bold(self.font, config.bold)
        self.glyphs = self.font.getGlyphSet()
        self.cmap = dict(self.font.getBestCmap())
        for char, other in config.remap.items():
            self.cmap[ord(char)] = self.font.getBestCmap()[ord(other)]
        self.good = {chr(c) for c in self.cmap} - set(config.rebuild)
        self.donors = set(config.donors) & {chr(c) for c in self.cmap}
        self._paths = {}
        self.fit = Fit(root / config.fit, self.font) if config.fit else {}
        self.upm = self.font["head"].unitsPerEm
        # full-height figures: {char: (outline, advance)}
        self.figures = self._borrow(root / config.figures, "0123456789") if config.figures else {}
        self.cedilla = None
        if config.cedilla:
            name, weight = config.cedilla
            path = self._borrow(root / name, "¸")["¸"][0]
            if weight:
                edge = move(path)
                edge.stroke(weight * self.upm, LineCap.ROUND_CAP, LineJoin.ROUND_JOIN, 4)
                edge.convertConicsToQuads()
                path = union(path, edge)
            self.cedilla = path

    def _borrow(self, file, chars):
        font = TTFont(file)
        glyphs, names, k = font.getGlyphSet(), font.getBestCmap(), self.upm / font["head"].unitsPerEm
        return {c: (affine(glyph_path(glyphs, names[ord(c)]), a=k, d=k), glyphs[names[ord(c)]].width * k) for c in chars}

    @property
    def changed(self):
        """Upstream characters that keep their glyph, but resized or moved."""
        return [c for c in map(chr, self.cmap) if c in self.good and c in self.fit]

    def has(self, char):
        return char in self.good

    def path(self, char):
        if char in self.figures:
            return self.figures[char][0]
        if char not in self._paths:
            path = glyph_path(self.glyphs, self.cmap[ord(char)])
            if char in self.fit:
                sx, sy, dx, dy, _ = self.fit.table[char]
                path = affine(path, a=sx, d=sy, e=dx, f=dy)
            self._paths[char] = skew(path, -self.config.slant) if self.config.slant else path
        return self._paths[char]

    def advance(self, char):
        if char in self.figures:
            return self.figures[char][1]
        if char in self.fit:
            return self.fit.table[char][4]
        return self.glyphs[self.cmap[ord(char)]].width

    @cached_property
    def cap(self):
        return Case(self, "cap")

    @cached_property
    def small(self):
        return Case(self, "lc" if self.config.kind == "mixed" else "sc")

    @cached_property
    def cap_marks(self):
        return build_marks(self, self.cap)

    @cached_property
    def small_marks(self):
        return build_marks(self, self.small)
