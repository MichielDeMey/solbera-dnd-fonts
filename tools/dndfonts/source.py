"""A font as published upstream, read as upright outlines."""

from functools import cached_property

from fontTools.ttLib import TTFont

from .bold import draw_bold
from .case import Case
from .geometry import glyph_path, skew
from .marks import build_marks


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

    def has(self, char):
        return char in self.good

    def path(self, char):
        if char not in self._paths:
            path = glyph_path(self.glyphs, self.cmap[ord(char)])
            self._paths[char] = skew(path, -self.config.slant) if self.config.slant else path
        return self._paths[char]

    def advance(self, char):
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
