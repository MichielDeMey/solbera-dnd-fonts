"""A font as published upstream, read as upright outlines."""

from functools import cached_property
from unicodedata import normalize

from fontTools.ttLib import TTFont

from .blend import draw_blend
from .bold import draw_bold
from .case import Case
from .config import FONTS
from .features import correct_kerning
from .geometry import affine, combine, contours, glyph_path, heavier, move, skew
from .marks import build_marks
from .refit import Fit


NO_BREAK = "\u00a0"


def heavier_font(root, config):
    """The font to blend with, its kerning put right."""
    font = TTFont(root / config.blend)
    cmap = font.getBestCmap()
    kerned = next(f for f in FONTS if f.path == config.blend).kerned
    correct_kerning(font, {tuple(cmap[ord(c)] for c in pair): units for pair, units in kerned.items()})
    return font


class Source:
    def __init__(self, root, config):
        self.config = config
        self.font = TTFont(root / config.upstream, recalcTimestamp=False)
        if config.bold:
            draw_bold(self.font, config.bold)
        if config.blend:
            draw_blend(self.font, heavier_font(root, config))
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
        # signs of a sister font: {char: (outline, advance)}
        self.borrowed = self._borrow(root / config.sister, [c for c in config.signs if not self.has(c)]) if config.sister else {}
        relative = lambda path: Source(root, next(f for f in FONTS if f.path == path)) if path else None
        self.superiors, self.cedilla = relative(config.superiors), relative(config.cedilla)

    def _borrow(self, file, chars):
        font = TTFont(file)
        glyphs, names, k = font.getGlyphSet(), font.getBestCmap(), self.upm / font["head"].unitsPerEm
        return {c: (affine(glyph_path(glyphs, names[ord(c)]), a=k, d=k), glyphs[names[ord(c)]].width * k) for c in chars}

    @property
    def changed(self):
        """Upstream characters that keep their glyph, but resized or moved."""
        return [c for c in map(chr, self.cmap) if c in self.good and (c in self.fit or c in self.config.accent_left or c == NO_BREAK and not self._even_spaces)]

    @property
    def _even_spaces(self):
        return self.cmap[ord(NO_BREAK)] == self.cmap[ord(" ")]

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
            path = skew(path, -self.config.slant) if self.config.slant else path
            if char in self.config.accent_left:
                path = self._accent_moved(char, path)
            self._paths[char] = path
        return self._paths[char]

    def _accent_moved(self, char, path):
        """The letter as it is, its accent further to the left."""
        height = self.path("H").bounds[3]
        base = self.path(normalize("NFD", char)[0]).bounds[3]
        parts = [(c, c.bounds[1] > 0.96 * base) for c in contours(path)]
        assert sum(up for _, up in parts) == 1, char
        return combine(*(move(c, -self.config.accent_left[char] * height) if up else c for c, up in parts))

    def advance(self, char):
        if char == NO_BREAK:
            char = " "  # many of the originals have one that is wider, up to 3.5 times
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
