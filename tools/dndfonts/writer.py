"""Put new glyphs into a copy of the upstream font."""

import cffsubr
from fontTools.agl import UV2AGL
from fontTools.pens.cu2quPen import Cu2QuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables._c_m_a_p import cmap_format_4

from .geometry import affine, combine, contours, glyph_path
from .hint import hint_cff, hint_truetype

VERSION = "4.303"
CREDIT = "Extended Latin: all Latin-script languages, by Michiel De Mey (glyphs added to the original fonts by Solbera, Ryrok, Ners and lucastucious)."


def without_specks(path, least=6):
    """Drop slivers left by the boolean work, which rounding would collapse, and holes too small to be seen as such."""
    kept = [c for c in contours(path) if min(c.bounds[2] - c.bounds[0], c.bounds[3] - c.bounds[1]) > 1.5 and abs(c.area) > least]
    return path if len(kept) == len(contours(path)) else combine(*kept)


class Writer:
    def __init__(self, source):
        self.source = source
        self.font = source.font
        self.cff = "CFF " in self.font
        self.order = list(self.font.getGlyphOrder())
        self.names = set(self.order)
        # the drop caps are full of small holes that are meant to be there
        height = source.cap.H - source.cap.b
        self.least = 6 if source.config.style == "ornate" else 0.00045 * height * height
        self.cmap = dict(source.cmap)
        self.widths = dict(self.font["hmtx"].metrics)
        self.quads = {}
        self.added = []
        if self.cff:
            self.top = self.font["CFF "].cff.topDictIndex[0]
            self.strings = self.top.CharStrings
            self.private = self.top.Private

    def name_for(self, char, suffix=""):
        code = ord(char)
        name = UV2AGL.get(code) or (f"uni{code:04X}" if code < 0x10000 else f"u{code:05X}")
        name += suffix
        if name in self.names:
            users = [c for c, g in self.cmap.items() if g == name and c != code]
            if users or (self.cmap.get(code) != name and name in self.cmap.values()):
                name += ".latn"
        return name

    def add(self, name, path, advance, code=None):
        """Add or replace a glyph. `path` is in final (slanted) coordinates."""
        advance = round(advance)
        path = without_specks(path, self.least)
        fresh = name not in self.names
        if self.cff:
            pen = T2CharStringPen(advance - self.private.nominalWidthX, None, roundTolerance=0.5)
            path.draw(pen)
            string = pen.getCharString(private=self.private, globalSubrs=self.font["CFF "].cff.GlobalSubrs)
            if fresh:
                index = self.strings.charStringsIndex
                index.append(string)
                self.strings.charStrings[name] = len(index) - 1
                self.top.charset.append(name)
            else:
                self.strings[name] = string
        else:
            pen = TTGlyphPen(None)
            path.draw(Cu2QuPen(pen, max_err=self.font["head"].unitsPerEm / 1500))
            self.quads[name] = pen.glyph()
        if fresh:
            self.names.add(name)
            if not self.cff:
                self.order.append(name)
        bounds = path.bounds if len(list(path.segments)) else (0, 0, 0, 0)
        self.widths[name] = (advance, round(bounds[0]))
        if code is not None:
            self.cmap[code] = name
        self.added.append(name)
        return name

    def reshape(self, stretch, lean):
        """Widen or slant every glyph, the original ones too. Marks stay on their letters (see the builder)."""
        glyphs, metrics = self.font.getGlyphSet(), self.font["hmtx"].metrics
        for name in list(self.order if not self.cff else self.top.charset):
            path = glyph_path(self.strings, name) if self.cff else glyph_path(glyphs, name)
            self.add(name, affine(path, a=stretch, c=lean), self.widths[name][0] * stretch)

    def rename(self, family):
        """Make it a family of its own."""
        names, postscript = self.font["name"], family.replace(" ", "")
        for record in list(names.names):
            text = {1: family, 2: "Regular", 3: f"{VERSION};{postscript}", 4: family, 6: postscript, 16: family, 17: "Regular"}.get(record.nameID)
            if text:
                names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
        self.font["CFF "].cff.fontNames = [postscript]
        self.top.FullName, self.top.FamilyName = family, family

    def make_italic(self, degrees):
        """Name a slanted Bold the Bold Italic of its family."""
        font, names = self.font, self.font["name"]
        family = names.getDebugName(16) or names.getDebugName(1)
        postscript = family.replace(" ", "") + "BoldItalic"
        for record in list(names.names):
            text = {1: family, 2: "Bold Italic", 3: f"{VERSION};{postscript}", 4: f"{family} Bold Italic", 6: postscript, 16: family, 17: "Bold Italic"}.get(record.nameID)
            if text:
                names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
        font["CFF "].cff.fontNames = [postscript]
        self.top.FullName, self.top.FamilyName, self.top.Weight = f"{family} Bold Italic", family, "Bold"
        self.top.ItalicAngle = font["post"].italicAngle = -degrees
        font["hhea"].caretSlopeRise, font["hhea"].caretSlopeRun = 1000, round(1000 * self.source.config.lean)
        font["head"].macStyle |= 1 << 1
        font["OS/2"].fsSelection |= 1

    def finish_glyphs(self):
        font = self.font
        if self.cff:
            font.setGlyphOrder(self.top.charset)
            font["maxp"].numGlyphs = len(self.top.charset)
        else:
            font.setGlyphOrder(self.order)
            glyf = font["glyf"]
            glyf.setGlyphOrder(self.order)
            for name, glyph in self.quads.items():
                glyf[name] = glyph
            for name in self.quads:
                glyf[name].recalcBounds(glyf)
                self.widths[name] = (self.widths[name][0], getattr(glyf[name], "xMin", 0))
        font["hmtx"].metrics = self.widths
        if font["post"].formatType == 2.0:
            font["post"].extraNames, font["post"].mapping = [], {}
        self._cmap()

    def _cmap(self):
        table = self.font["cmap"]
        kept = []
        for sub in table.tables:
            if sub.platformID == 1 and sub.format in (0, 6):
                # the legacy Mac table can only say what MacRoman says
                mapping = {}
                for byte in range(256):
                    code = ord(bytes([byte]).decode("mac_roman"))
                    if code in self.cmap:
                        mapping[byte] = self.cmap[code]
                sub.cmap = mapping
                if sub.format == 0:
                    kept.append(sub)
        for platform, encoding in ((0, 3), (3, 1)):
            sub = cmap_format_4(4)
            sub.platformID, sub.platEncID, sub.language = platform, encoding, 0
            sub.cmap = {c: g for c, g in self.cmap.items() if c <= 0xFFFF}
            kept.append(sub)
        table.tables = sorted(kept, key=lambda t: (t.platformID, t.platEncID))

    def finish_metrics(self):
        """Room for stacked accents without moving a single line of existing text.

        hhea (macOS) keeps its values. The typo set takes over the old Windows
        line height and USE_TYPO_METRICS says so, which frees the win set, the
        clipping box on Windows, to grow around the tallest and deepest glyph.
        """
        font = self.font
        os2, hhea = font["OS/2"], font["hhea"]
        glyphs = font.getGlyphSet()
        from fontTools.pens.boundsPen import ControlBoundsPen
        high = low = 0
        for name in font.getGlyphOrder():
            pen = ControlBoundsPen(glyphs)
            glyphs[name].draw(pen)
            if pen.bounds:
                low, high = min(low, pen.bounds[1]), max(high, pen.bounds[3])
        if hhea.ascent == 0 and hhea.descent == 0:
            hhea.ascent, hhea.descent, hhea.lineGap = os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap
        if not os2.fsSelection & (1 << 7):
            os2.sTypoAscender, os2.sTypoDescender, os2.sTypoLineGap = os2.usWinAscent, -os2.usWinDescent, 0
        os2.version = max(os2.version, 4)
        os2.fsSelection |= 1 << 7
        os2.usWinAscent = max(os2.usWinAscent, int(high) + 1)
        os2.usWinDescent = max(os2.usWinDescent, int(-low) + 1)
        for attribute, value in (("sxHeight", 0), ("sCapHeight", 0), ("usDefaultChar", 0), ("usBreakChar", 32), ("usMaxContext", 3)):
            if not hasattr(os2, attribute):
                setattr(os2, attribute, value)
        os2.usMaxContext = max(os2.usMaxContext, 4)
        os2.recalcAvgCharWidth(font)
        os2.recalcUnicodeRanges(font)
        os2.recalcCodePageRanges(font)

    def finish_names(self):
        font = self.font
        names = font["name"]
        for platform, encoding, language in {(n.platformID, n.platEncID, n.langID) for n in names.names if n.nameID == 1}:
            description = names.getName(10, platform, encoding, language)
            text = f"{description.toUnicode().rstrip()} " if description else ""
            names.setName(f"Version {VERSION}", 5, platform, encoding, language)
            names.setName(text + CREDIT, 10, platform, encoding, language)
            names.setName("Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)", 13, platform, encoding, language)
            names.setName("https://creativecommons.org/licenses/by-sa/4.0/", 14, platform, encoding, language)
        font["head"].fontRevision = float(VERSION)

    def save(self, target):
        target.parent.mkdir(parents=True, exist_ok=True)
        cases = self.source.cap, self.source.small
        if self.cff:
            font = hint_cff(self.font, ([c.T for c in cases], [c.S * self.source.config.stretch for c in cases]))
            cffsubr.subroutinize(font, keep_glyph_names=True)
        else:
            font = hint_truetype(self.font, self.source.config.hint_sizes)
        font.save(target)
