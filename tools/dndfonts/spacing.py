"""Room between characters that would touch.

Homebrewery's spacing for Nodesto lets wide capitals reach over their neighbours.
That suits a capital before small letters, but in words set in full capitals
TT, YV or T7 ran into each other, and so did three dots in a row. Upstream no two
characters touch, so kerning gives those pairs their distance back.
"""

import math

from .geometry import flatten, glyph_path

ROOM = 0.02  # the least distance between two characters, in ems; about what upstream had
BAR = 0.04  # the distance a bar or slash keeps from a letter that kerning moves towards it, in ems
STEP = 0.01  # the height of the slices it is measured in, in ems
GRID = 0.005  # kerning is rounded to this, so that characters of the same shape share a class


def edges(glyphs, name, upm):
    """{slice: (left, right)} of a glyph's ink. A slice holds all ink within its height."""
    out = {}
    for line in flatten(glyph_path(glyphs, name)):
        for (x0, y0), (x1, y1) in zip(line, line[1:] + line[:1]):
            low, high = sorted((y0, y1))
            for row in range(math.floor(low / upm / STEP), math.floor(high / upm / STEP) + 1):
                # the part of this line inside the slice
                ends = [min(max(y, row * STEP * upm), (row + 1) * STEP * upm) for y in (y0, y1)]
                xs = (x0, x1) if y0 == y1 else [x0 + (y - y0) * (x1 - x0) / (y1 - y0) for y in ends]
                left, right = out.get(row, (math.inf, -math.inf))
                out[row] = min(left, *xs), max(right, *xs)
    return out


def gaps(glyphs, names, upm):
    """{(first, second): least distance}, for the pairs that have ink at the same height."""
    ink, out = {name: edges(glyphs, name, upm) for name in names}, {}
    for first in names:
        advance = glyphs[first].width
        for second in names:
            shared = ink[first].keys() & ink[second].keys()
            if shared:
                out[first, second] = min(advance - ink[first][row][1] + ink[second][row][0] for row in shared)
    return out


def room_kerning(glyphs, families, upm, stretch=1):
    """[(first glyphs, second glyphs, kerning)] for the pairs with less than ROOM between them.

    `families`: {glyph: the glyphs that kern like it, itself included}.
    """
    grid, rows = GRID * upm * stretch, {}
    for (first, second), gap in gaps(glyphs, list(families), upm).items():
        steps = round((ROOM * upm * stretch - gap) / grid)
        if steps > 0:
            rows.setdefault(first, {})[second] = round(steps * grid)
    # Characters that kern the same way share a class, which keeps the table small
    firsts = _alike(rows)
    columns = {}
    for index, (row, _) in enumerate(firsts):
        for second, value in row:
            columns.setdefault(second, {})[index] = value
    spread = lambda names: sorted({glyph for name in names for glyph in families[name]})
    return [(spread(firsts[index][1]), spread(names), value) for column, names in _alike(columns) for index, value in column]


def bar_kerning(glyphs, kern, relatives, others, upm):
    """{(first, second): kerning} for letters whose bar or slash would come too close.

    A Ŧ kerns like a T, but its bar meets an o that slips under the arm of a T. Such a
    pair moves together only until BAR is left between the two, or what their relatives
    have if that is less. `relatives`: {glyph: (relative on the left, on the right)};
    `kern`: a function of two glyphs.
    """
    donors = {donor for pair in relatives.values() for donor in pair}
    gap, out = gaps(glyphs, sorted({*relatives, *others, *donors}), upm), {}
    for glyph, (left, right) in relatives.items():
        for other in sorted({*relatives, *others}):
            for pair, plain in (((glyph, other), (right, other)), ((other, glyph), (other, left))):
                units = kern(*pair)
                if units < 0 and pair in gap:
                    room = min(BAR * upm, gap.get(plain, math.inf) + kern(*plain))
                    if gap[pair] + units < room - 1:
                        out[pair] = min(0, round(room - gap[pair]))
    return out


def _alike(table):
    """[(row, the keys that have it)]"""
    groups = {}
    for key, row in table.items():
        groups.setdefault(tuple(sorted(row.items())), []).append(key)
    return list(groups.items())
