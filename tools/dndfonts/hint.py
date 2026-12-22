"""Hinting for the whole font: none of the originals had any.

CFF fonts go through Adobe's otfautohint after the alignment zones and stem widths
have been measured here (the published values were missing or unusable in most of
them). TrueType fonts go through ttfautohint. Neither touches an outline.
"""

import statistics
import tempfile
from pathlib import Path

from afdko.otfautohint.__main__ import main as otfautohint
from fontTools.pens.boundsPen import BoundsPen
from fontTools.ttLib import TTFont, newTable
from ttfautohint import ttfautohint

# characters whose tops (or feet) should line up: flat ones, then rounded ones
TOPS = (("xzvw", "oecs"), ("HEITZ", "OCGQS"), ("bdhkl", "f"), ("1457", "023689"))
BOTTOM = ("HEIhiklmnx", "OCSUoecs")
DESCENDERS = ("pq", "gjy")
GRID_FIT_AND_SMOOTH = 0x0F


class Measure:
    def __init__(self, font):
        self.glyphs, self.cmap = font.getGlyphSet(), font.getBestCmap()
        self.upm = font["head"].unitsPerEm

    def edge(self, char, top):
        pen = BoundsPen(self.glyphs)
        self.glyphs[self.cmap[ord(char)]].draw(pen)
        return pen.bounds[3 if top else 1]

    def zone(self, flat, rounded, top):
        """(flat edge, overshoot) of a row of letters, or None if they do not line up."""
        limit = 0.022 * self.upm
        level = statistics.median(self.edge(c, top) for c in flat)
        near = [level]
        for char in flat + rounded:
            past = (self.edge(char, top) - level) * (1 if top else -1)
            if -0.25 * limit <= past <= limit:
                near.append(self.edge(char, top))
        return round(min(near)), round(max(near))


def _merge(zones, gap):
    out = []
    for low, high in sorted(zones):
        if out and low - out[-1][1] < gap:
            # too close to tell apart: keep the lower zone, stretched if there is room
            if high - out[-1][0] <= 1.6 * gap:
                out[-1][1] = max(high, out[-1][1])
            continue
        out.append([low, high])
    return out


def set_zones(font, stems):
    """Alignment zones and standard stem widths in the CFF private dictionary."""
    measure = Measure(font)
    gap = 0.012 * measure.upm
    base = measure.zone(*BOTTOM, top=False)
    tops = [z for z in (measure.zone(flat, rounded, True) for flat, rounded in TOPS) if z[0] > base[1] + 0.2 * measure.upm]
    zones = [list(base)] + _merge(tops, gap)[:6]
    low = [z for z in [measure.zone(*DESCENDERS, top=False)] if z[1] < base[0] - 0.1 * measure.upm]

    private = font["CFF "].cff.topDictIndex[0].Private
    private.BlueValues = [v for zone in zones for v in zone]
    if low:
        private.OtherBlues = [v for zone in low for v in zone]
    elif hasattr(private, "OtherBlues"):
        del private.OtherBlues
    widest = max(b - a for a, b in zones + low)
    # overshoot stays suppressed only as far as the widest zone allows
    private.BlueScale = min(0.039625, 0.99 / max(widest, 1))
    private.BlueShift, private.BlueFuzz = 7, 0
    thin, thick = (sorted({max(1, round(w)) for w in widths}) for widths in stems)
    private.StdHW, private.StdVW = thin[0], thick[0]
    private.StemSnapH, private.StemSnapV = thin, thick


def _reopen(path, original):
    done = TTFont(path, recalcTimestamp=False)
    done.ensureDecompiled()
    # both tools stamp the current time, which would make every build differ
    done["head"].modified = original["head"].modified
    return done


def hint_cff(font, stems):
    set_zones(font, stems)
    with tempfile.TemporaryDirectory() as folder:
        plain, hinted = Path(folder, "plain.otf"), Path(folder, "hinted.otf")
        font.save(plain)
        otfautohint(["--all", "--decimal", "--no-flex", "--processes", "1", "--output", str(hinted), str(plain)])
        if not hinted.exists():
            raise RuntimeError(f"otfautohint could not hint {font['name'].getDebugName(4)}; the glyph is named above")
        return _reopen(hinted, font)


def hint_truetype(font, sizes):
    with tempfile.TemporaryDirectory() as folder:
        plain, hinted = Path(folder, "plain.ttf"), Path(folder, "hinted.ttf")
        font.save(plain)
        ttfautohint(in_file=str(plain), out_file=str(hinted), no_info=True, fallback_script="latn",
                    hinting_range_min=sizes[0], hinting_range_max=sizes[1])
        done = _reopen(hinted, font)
    gasp = done["gasp"] = newTable("gasp")
    gasp.version, gasp.gaspRange = 1, {0xFFFF: GRID_FIT_AND_SMOOTH}
    return done
