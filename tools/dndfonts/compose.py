"""Letters with diacritics: where marks attach, and how several of them stack."""

import math
from dataclasses import dataclass, field

from . import marks as M
from .charset import decompose, is_capital
from .geometry import Path, combine, contours, flatten, ink_band, intersect, move, scale, spans, union
from .letters import build, dotless

ASIDE = {M.GRAVE, M.ACUTE, M.HOOK}  # these sit beside a circumflex, not on it
ATTACHED = {M.CEDILLA, M.OGONEK, M.HORN, 0x334, 0x335, 0x336, 0x337, 0x338}
OVERLAY = {0x334, 0x335, 0x336, 0x337, 0x338}
BELOW = {*range(0x316, 0x31A), *range(0x31C, 0x334), 0x339, 0x33A, 0x33B, 0x347, 0x348, 0x35C, 0x35F}
SOFT_DOTTED = set("ijɨɉʝ")
COMMA_CEDILLA = set("DGKLNRdgklnr")  # Latvian and Livonian: the "cedilla" is a comma below
SIDE_CARON = set("dtlL")  # Czech and Slovak ď ť ľ Ľ
DIGRAPHS = {
    "Ĳ": "IJ", "ĳ": "ij", "ŉ": "ʼn", "Ŀ": "L·", "ŀ": "l·", "Ǆ": "DŽ", "ǅ": "Dž", "ǆ": "dž", "Ǉ": "LJ", "ǈ": "Lj",
    "ǉ": "lj", "Ǌ": "NJ", "ǋ": "Nj", "ǌ": "nj", "Ǳ": "DZ", "ǲ": "Dz", "ǳ": "dz", "ẚ": "aʾ",
}


@dataclass
class Glyph:
    path: Path
    advance: float
    case: object = None
    base: str = None  # the plain letter it is built on, for kerning
    anchors: dict = field(default_factory=dict)


def overlaps(a, b):
    p, q = a.bounds, b.bounds
    return p[0] < q[2] and q[0] < p[2] and p[1] < q[3] and q[1] < p[3]


def join(path, mark):
    return union(path, mark) if overlaps(path, mark) else combine(path, mark)


def outline_points(path, low=-1e4):
    """Points along the outline above `low`, close enough together to measure distances."""
    out = []
    for poly in flatten(path):
        for p, q in zip(poly, poly[1:] + poly[:1]):
            if max(p[1], q[1]) < low:
                continue
            n = max(1, int(math.dist(p, q) / 12))
            out += [(p[0] + (q[0] - p[0]) * i / n, p[1] + (q[1] - p[1]) * i / n) for i in range(n)]
    return out


def clear(mark, path, white, limit, dx=0, dy=1):
    """The mark, moved up (or along dx, dy) until there is some white between it and the letter."""
    y0 = mark.bounds[1]
    if path.bounds[3] < y0 - white:
        return mark
    above = outline_points(mark)
    under = outline_points(path, y0 - 2 * white)
    step, way = white / 8, 0

    def close(p, q):
        x, y = p[0] + way * dx - q[0], p[1] + way * dy - q[1]
        return abs(x) < white and x * x + y * y < white * white

    while way < limit and any(close(p, q) for p in above for q in under):
        way += step
    return move(mark, way * dx, way * dy) if way else mark


class Composer:
    def __init__(self, source):
        self.source = source
        self.cache = {}
        self.symbols = None  # set by the builder; ŉ and ŀ borrow from it

    def marks_of(self, case):
        return self.source.cap_marks if case.kind == "cap" else self.source.small_marks

    # -- letters --
    def letter(self, char, dotted=True):
        key = (char, dotted)
        if key not in self.cache:
            self.cache[key] = self._letter(char, dotted)
        return self.cache[key]

    def _letter(self, char, dotted):
        source, case = self.source, self.source.cap if is_capital(char) else self.source.small
        parts = decompose(char)
        if char in DIGRAPHS and not source.has(char):
            return self.digraph(char)
        if not dotted and case.kind == "lc" and char in SOFT_DOTTED:
            if char in "ij":
                path, advance = dotless(case, char)
            else:
                path, advance = build(case, char)
                top = [c for c in contours(path) if c.bounds[1] < 0.96 * case.H]
                path = combine(*top)
        elif source.has(char):
            path, advance = source.path(char), source.advance(char)
        elif parts:
            return self.accented(char, *parts)
        else:
            built = build(case, char)
            if built is None:
                return None
            path, advance = built
            if case.style == "wedge":  # set so tightly that a bar or hook would touch the next letter
                left, right = max(0, -path.bounds[0]), max(0, path.bounds[2] - advance)
                path, advance = move(path, left), advance + left + right
        base = parts[0] if parts else char
        glyph = Glyph(path, advance, case, base)
        glyph.anchors = self.anchors(char, case, path)
        return glyph

    def learned_x(self, base):
        """Where the upstream designer centred the marks over this letter."""
        import unicodedata
        for mark in (M.CIRCUMFLEX, M.DIERESIS, M.TILDE):
            char = unicodedata.normalize("NFC", base + chr(mark))
            if len(char) == 1 and self.source.has(char):
                case = self.source.cap if base.isupper() else self.source.small
                found = [c.bounds for c in contours(self.source.path(char)) if c.bounds[1] > 0.96 * case.H]
                if found:
                    return (min(b[0] for b in found) + max(b[2] for b in found)) / 2
        return None

    def anchors(self, char, case, path):
        x0, y0, x1, y1 = path.bounds
        H, b, h = case.H, case.b, case.H - case.b
        mid, wide = (x0 + x1) / 2, x1 - x0
        ornate = case.style == "ornate" and case.kind != "lc"
        parts = decompose(char)
        plain = parts[0] if parts else char
        low = plain.lower()

        top = y1 if (y1 > 1.12 * H or ornate) else H
        bottom = y0 if y0 < b - (0.06 if ornate else 0.1) * h else b
        if parts and any(m == M.CEDILLA or m == M.OGONEK for m in parts[1]):
            bottom = y0

        ax = self.learned_x(plain) if not parts else None
        if ax is None:
            band = ink_band(path, top - 0.13 * h, top)
            ax = (band[0] + band[1]) / 2 if band and not ornate else mid
            if top > H and case.kind == "lc":  # over the stem, but never off the letter
                ax = min(max(ax, x0 + 0.22 * wide), x1 - 0.22 * wide)
        band = ink_band(path, bottom, bottom + 0.12 * h)
        bx = (band[0] + band[1]) / 2 if band and not ornate else mid
        if low in "adu" and case.kind == "lc":
            bx = mid

        right = band[1] if band else x1
        s = case.S
        if ornate:
            ox = mid + 0.12 * wide
        elif low in "aæhkmnrxɑ" or (low in "udq" and case.kind == "lc"):
            ox = right - (0.95 * s if case.style in ("serif", "wedge") else 0.55 * s)
        elif low in "elzbdœ":
            ox = right - 0.28 * wide
        elif low in "oøcgsquɵ":
            ox = mid + 0.12 * wide
        else:
            ox = bx + 0.1 * s
        level = 0.93 if low == "u" else 0.8
        edge = spans(path, b + level * h)
        hx = edge[-1][1] - 0.1 * s if edge else x1
        if ornate:
            hx = x1 - 0.12 * wide
            if low == "u":  # on the shoulder of the right stem, not on the hairline above it
                level = 0.7
                hx = spans(path, b + 0.64 * h)[-1][1] - 0.1 * s
        return {
            "top": (ax, top), "bottom": (bx, bottom), "ogonek": (ox, b),
            "horn": (hx, b + (level - 0.02) * h), "center": (mid, b + h / 2),
        }

    # -- accents --
    def accented(self, char, base, marks):
        dotted = not any(m not in BELOW and m not in ATTACHED for m in marks)
        letter = self.letter(base, dotted)
        if letter is None:
            return None
        case = letter.case
        table = self.marks_of(case)
        path, advance = letter.path, letter.advance
        at = dict(letter.anchors)
        height = case.H - case.b
        drawn = bool(self.source.config.bold)
        marks = sorted(marks, key=lambda m: (m not in ATTACHED))
        previous = None
        for mark in marks:
            if mark == M.CEDILLA and base in COMMA_CEDILLA:
                if base == "g" and case.kind == "lc":
                    turned = table[0x312]
                    turned = move(turned, at["top"][0], case.H)
                    path = join(path, clear(turned, path, 0.022 * self.source.upm, 0.25 * self.source.upm))
                    continue
                mark = M.COMMA_BELOW
            if mark == M.CARON and base in SIDE_CARON and (case.kind == "lc" or base in "Ll"):
                path, advance = self.side_caron(path, advance, case, table, base)
                continue
            shape = table[mark]
            if mark == M.HORN:
                x, y = at["horn"]
                path = union(path, move(shape, x, y))
                overhang = path.bounds[2] + 0.02 * height - advance
                advance += max(0, overhang)
                previous = None
                continue
            if mark == M.OGONEK:
                x, y = at["ogonek"]
                path = union(path, move(shape, x, y))
                at["bottom"] = (at["bottom"][0], path.bounds[1])
                continue
            if mark == M.CEDILLA:
                x, y = at["bottom"]
                if drawn and base in "Hh":  # hangs below the feet, touching neither
                    y -= 0.12 * height
                elif drawn and base in "EeTt":  # clear of the flat foot, which its neck still reaches
                    y -= 0.03 * height
                if base in "tT" and (case.style != "ornate" or case.kind == "lc"):  # the neck right below the stem or bend
                    low = [x for run in spans(path, path.bounds[1] + 0.02 * height) for x in run]
                    neck = [x for run in spans(shape, shape.bounds[3] - 0.01 * height) for x in run]
                    x = (min(low) + max(low)) / 2 - (min(neck) + max(neck)) / 2
                elif case.style == "ornate" and case.kind != "lc":  # hangs from the rod
                    foot = spans(path, path.bounds[1] + 0.004 * height)
                    neck = [x for run in spans(shape, shape.bounds[3] - 0.01 * height) for x in run]
                    if len(foot) == 1 and abs(sum(foot[0]) / 2 - x) < 0.15 * height:
                        x = sum(foot[0]) / 2 - (min(neck) + max(neck)) / 2
                path = join(path, move(shape, x, y))
                at["bottom"] = (x, path.bounds[1])
                continue
            if mark in OVERLAY:
                x, y = at["center"]
                path = union(path, move(shape, x, y))
                continue
            if mark in BELOW:
                x, y = at["bottom"]
                placed = move(shape, x, y)
                path = join(path, placed)
                at["bottom"] = (x, placed.bounds[1] + 0.35 * table["gap"])
                continue
            x, y = at["top"]
            clearance = 0.07 * height
            if previous and previous[0] == M.CIRCUMFLEX and mark in ASIDE and case.style != "wedge":
                placed = self.beside(previous[1], scale(shape, 0.88))
            elif previous and previous[0] == M.BREVE and mark in ASIDE:
                # in the bowl of the breve; a Bold needs it smaller and higher to stay clear
                stout = mark == M.HOOK and self.source.cap.S > 0.17 * (self.source.cap.H - self.source.cap.b)
                size, lift = (0.8, 0.09 * height) if drawn or stout else (0.88, 0)
                placed = move(scale(shape, size), x, previous[1].bounds[3] - 0.30 * table["high"] - table["gap"] * size + lift)
            else:
                placed = move(shape, x, y)
                if previous:
                    placed = move(placed, 0, max(0, previous[1].bounds[3] + clearance - placed.bounds[1]))
            if case.style != "ornate" or case.kind == "lc":
                em = self.source.upm
                placed = clear(placed, path, 0.022 * em, (0.12 if previous else 0.06) * em)
            path = join(path, placed)
            at["top"] = (x, max(placed.bounds[3], y) - 0.45 * table["gap"])
            previous = (mark, placed)
        glyph = Glyph(path, advance, case, letter.base, at)
        return self.breathe(glyph, letter)

    def beside(self, circumflex, shape):
        x0, y0, x1, y1 = circumflex.bounds
        lift = y0 + 0.42 * (y1 - y0) - shape.bounds[1]
        space = 0.10 * (y1 - y0)
        lift += 0.12 * (y1 - y0)
        # Always to the right, the grave too: on the left it would run into the
        # ascender before it in words like "lần" and "hồ".
        placed = move(shape, x1 - 0.24 * (x1 - x0) + space - shape.bounds[0], lift)
        # Slide outwards until a sliver of white separates the two
        air = 0.28 * (y1 - y0)
        for _ in range(20):
            if not list(intersect(move(placed, -air), circumflex).segments):
                break
            placed = move(placed, 0.06 * (y1 - y0), 0.02 * (y1 - y0))
        return placed

    def side_caron(self, path, advance, case, table, base):
        comma = scale(table["comma"], 0.95)
        top = case.asc if case.kind == "lc" and base != "t" else case.H
        if base == "t":
            top = max(path.bounds[3], case.H * 1.12) + 0.1 * case.H
        edge = max((spans(path, top - f * case.H) or [(0, path.bounds[0])])[-1][1] for f in (0.06, 0.12, 0.18, 0.24))
        x = edge + (0.12 if case.kind == "lc" else 0.09) * (case.H - case.b)
        comma = move(comma, x - comma.bounds[0], top - comma.bounds[3])
        if case.style != "ornate":
            em = self.source.upm
            # the crossbar of t is below the comma, the serif of L beside it
            comma = clear(comma, path, 0.022 * em, 0.15 * em, *((0.5, 0.87) if base == "t" else (1, 0)))
        path = join(path, comma)
        need = comma.bounds[2] + (0.02 if case.kind == "lc" else -0.1) * case.H
        return path, max(advance, need)

    def breathe(self, glyph, letter):
        """Marks wider than a thin letter get some room, as in ï or ĩ."""
        x0, _, x1, _ = glyph.path.bounds
        limit = -0.06 * glyph.case.H
        near = far = limit
        if self.source.fit:  # a letter meant to reach out of its box keeps doing so
            near, far = min(limit, letter.path.bounds[0]), min(limit, letter.advance - letter.path.bounds[2])
        left, right = min(0, x0 - near), min(0, glyph.advance - x1 - far)
        if left < 0 or right < 0:
            glyph.path = move(glyph.path, -left)
            glyph.anchors = {k: (x - left, y) for k, (x, y) in glyph.anchors.items()}
            glyph.advance -= left + right
        return glyph

    # -- digraphs that are one character --
    def digraph(self, char):
        """Two letters set side by side; accents on them attach to the pair."""
        path, advance, case = None, 0, None
        for part in DIGRAPHS[char]:
            glyph = self.letter(part) if part.isalpha() and part not in "ʼʾ" else None
            piece, width = (glyph.path, glyph.advance) if glyph else self.symbols.g(part)
            if part == "·":
                piece, width = self.symbols.catalan_dot()
            if part == "ʾ":
                advance -= width * 0.4
            if path is not None and self.source.config.style == "ornate" and glyph and glyph.case.kind != "lc":
                # the curls at their feet keep clear of each other
                rows = [(spans(path, y), spans(piece, y)) for y in range(int(piece.bounds[1]) + 1, int(piece.bounds[3]), 10)]
                gap = min(b[0][0] + advance - a[-1][1] for a, b in rows if a and b)
                advance += max(0, 0.05 * glyph.case.H - gap)
            placed = move(piece, advance)
            path = combine(path, placed) if path is not None else placed
            advance += width
            case = case or (glyph.case if glyph else self.source.small)
        return Glyph(path, advance, case, None, self.anchors(char, case, path))
