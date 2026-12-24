"""Punctuation, modifier letters, currency and figures.

Only missing symbols are built. The drop-cap faces have no figures or punctuation
of their own; theirs are drawn in ornate.py.
"""

import math

from . import charset as C, marks as M, ornate
from .geometry import (
    Nib, affine, center, clip, combine, contours, ellipse, fit, heavier, mirror, move, parse, polygon,
    rect, scale, spans, stroke, subtract, turn, union,
)
from .letters import glottal


class Symbols:
    def __init__(self, source, composer):
        self.s, self.c = source, composer
        self.k, self.m = source.cap, source.cap_marks
        k = self.k
        self.h = k.H - k.b
        self.mid = k.b + 0.5 * self.h
        self.t = max(k.T, 0.42 * k.S) if k.style != "wedge" else 0.55 * k.S
        self.pen = Nib(self.t, self.t, k.nib.cap)
        self.sb = 0.09 * self.h
        self.drop = source.config.style == "ornate"
        self.plus_size = self._plus_size()
        self.upm = source.font["head"].unitsPerEm
        self.sister = None  # draws the raised letters
        if source.superiors:
            other = type(composer)(source.superiors)
            self.sister = other.symbols = Symbols(source.superiors, other)

    def seat(self, path, side=None, center_in=None):
        if center_in:
            return move(path, center_in / 2 - center(path)[0]), center_in
        side = self.sb if side is None else side
        x0, _, x1, _ = path.bounds
        return move(path, side - x0), x1 - x0 + 2 * side

    def g(self, char):
        """Any character, upstream or already built here."""
        if self.s.has(char):
            return self.s.path(char), self.s.advance(char)
        if char in C.LETTERS:
            glyph = self.c.letter(char)
            return (glyph.path, glyph.advance) if glyph else None
        return self.build(char)

    def line(self, *specs, w=0.5, y0=None, y1=None, pen=None):
        y0 = self.k.b if y0 is None else y0
        y1 = self.k.H if y1 is None else y1
        out = []
        for spec in specs:
            segs = [tuple((x * w * self.h, y0 + y * (y1 - y0)) for x, y in seg) for seg in parse(spec)]
            out.append(stroke(segs, pen or self.pen))
        return union(*out)

    def width(self):
        return self.g("0")[1]

    def _plus_size(self):
        """Half width, stroke and height of the middle of the font's own plus sign, the measure of all other mathematical signs."""
        if self.k.style == "ink" or not self.s.has("+"):
            return 0.25 * self.h, 0.85 * self.t, self.k.y(0.42)
        path = self.s.path("+")
        x, y = center(path)
        low, high = spans(path, path.bounds[0] + 0.1 * (path.bounds[2] - path.bounds[0]), 0)[0]
        return (path.bounds[2] - path.bounds[0]) / 2, high - low, (low + high) / 2

    # -- entry --
    def build(self, char):
        if char in self.s.borrowed:
            return self.s.borrowed[char]
        if self.drop and (char in ornate.FIGURES or char in ornate.SIGNS):
            recipe = ornate.FIGURES.get(char) or ornate.SIGNS[char]
            return self.seat(ornate.draw(recipe, self.k), 0.06 * self.h)
        if char in C.RAISED:
            if self.sister:
                path, advance = self.sister.build(char)
                k = self.h / self.sister.h
                return affine(path, a=k, d=k, f=self.k.b - k * self.sister.k.b), advance * k
            return self.raised(C.RAISED[char], 0.4)
        if char in C.SUPERIORS:
            return self.raised(C.SUPERIORS[char], 0.42)
        if char in C.INFERIORS:
            return self.raised(C.INFERIORS[char], -0.16)
        if char in C.FRACTIONS:
            return self.fraction(*C.FRACTIONS[char].split("/"))
        if char in SPACING:
            mark = self.s.small_marks[SPACING[char]]
            y = self.s.small.H if SPACING[char] not in (M.CEDILLA, M.OGONEK, 0x329) else 0
            return self.seat(move(mark, 0, y), 0.06 * self.h)
        method = SIMPLE.get(char)
        return method(self) if method else None

    def raised(self, letter, at, size=0.6):
        if self.drop and letter in ornate.FIGURES:
            # hairlines would vanish at this size
            found = self.seat(ornate.draw(ornate.FIGURES[letter], self.k, plain=True), 0.06 * self.h)
        else:
            found = self.g(letter)
        if not found:
            return None
        path, advance = found
        if self.drop and letter not in ornate.FIGURES:
            path = heavier(path, 0.018 * self.h)
        # keep the colour: raised forms are a little wider than plain scaling gives
        return affine(path, a=size * 1.06, d=size, f=self.k.b + at * self.h), advance * size * 1.06

    def fraction(self, top, bottom):
        a, b = self.raised(top, 0.4, 0.58), self.raised(bottom, 0.0, 0.58)
        if not a or not b:
            return None
        ax, bx = a[0].bounds, b[0].bounds
        up = move(a[0], self.sb * 0.5 - ax[0], self.k.H - ax[3])
        down = move(b[0], 0, self.k.b - bx[1])
        x = up.bounds[2] - 0.02 * self.h
        bar = stroke(parse(f"M {x} {self.k.b} L {x + 0.42 * self.h} {self.k.H}"), Nib(self.t * 0.75, self.t * 0.75, self.k.nib.cap))
        down = move(down, x + 0.38 * self.h + 0.02 * self.h - bx[0])
        path = combine(up, bar, down) if self.k.style != "wedge" else union(up, bar, down)
        return path, path.bounds[2] + self.sb * 0.5

    # -- shapes --
    def dot(self, size=1.0):
        return scale(self.m["dot"], size)

    def comma(self):
        """A raised comma, its foot on y=0."""
        c = self.m["comma"]
        return move(scale(c, 1.08), 0, -c.bounds[1] * 1.08)

    def quote(self, turned=False, low=False, double=False, reverse=False):
        c = self.comma()
        if turned:
            c = turn(c)
        if reverse:
            c = mirror(c)
        x0, y0, x1, y1 = c.bounds
        y = self.k.H - y1 if not low else self.k.b + 0.12 * self.h - y1
        c = move(c, 0, y)
        if double:
            c = combine(c, move(c, (x1 - x0) + 0.07 * self.h))
        return self.seat(c, 0.06 * self.h)

    def guillemet(self, right=False, double=False):
        whole = "»" if right else "«"
        if not double and self.s.has(whole):
            # one half of the font's own double one
            path, advance = self.g(whole)
            parts = sorted(contours(path), key=lambda c: c.bounds[0])
            if len(parts) == 2:
                side = path.bounds[0]
                # where the two differ in size, the smaller, so that ‹ and › match
                return self.seat(min(parts, key=lambda c: round((c.bounds[3] - c.bounds[1]) / self.h, 2)), side)
        w, r = 0.17 * self.h, 0.2 * self.h
        y = self.k.b + 0.38 * self.h
        t = max(self.k.T, 0.5 * self.k.S) if self.k.style != "wedge" else 0.62 * self.k.S
        if self.k.style == "ink":
            one = union(stroke(parse(f"M {w} {y + r} L 0 {y}"), Nib(t, t, "round")), stroke(parse(f"M 0 {y} L {w} {y - r}"), Nib(t, t, "round")))
        else:
            one = polygon([(0, y), (w, y + r), (w + t, y + r), (t * 1.15, y), (w + t, y - r), (w, y - r)])
        path = combine(one, move(one, w + 0.85 * t + 0.02 * self.h)) if double else one
        if self.k.style == "wedge" and double:
            path = combine(one, move(one, 1.5 * t + 0.05 * self.h))
        return self.seat(mirror(path) if right else path)

    def dash(self, width, sb=0.0, y=0.36, t=None):
        y = self.k.b + y * self.h
        path = self.k.bar(0, width, y, t or max(self.k.T, 0.55 * self.t) if self.k.style != "wedge" else 0.45 * self.k.S)
        return self.seat(path, sb)

    def like_hyphen(self):
        return self.g("-")

    def ring(self, r, t, cx=0, cy=0):
        return subtract(ellipse(cx, cy, r), ellipse(cx, cy, r - t))

    def circled(self, letter):
        r = 0.52 * self.h
        # a condensed face gets an oval ring
        rx = 0.4 * self.h if self.k.style == "wedge" else r
        t = max(0.055 * self.h, 0.5 * self.t)
        glyph = self.k.g(letter)
        x0, y0, x1, y1 = glyph.bounds
        size = min(0.72, (0.67 if rx < r else 0.73) * (r - t) / math.hypot((x1 - x0) / 2 * r / rx, (y1 - y0) / 2))
        inner = affine(glyph, a=size, d=size, e=-size * (x0 + x1) / 2, f=self.mid - size * (y0 + y1) / 2)
        # as black as the ring around it
        inner = heavier(inner, max(0, 1.15 * t - size * self.k.S))
        ring = subtract(ellipse(0, self.mid, rx, r), ellipse(0, self.mid, rx - 1.1 * t, r - t))
        return self.seat(combine(ring, inner), 0.05 * self.h)

    def trademark(self):
        t, m = self.k.g("T"), self.k.g("M")
        size = 0.42
        extra = 0.012 * self.h if self.drop else 0
        a = heavier(scale(t, size), extra)
        b = heavier(scale(m, size), extra)
        a = move(a, -a.bounds[0], self.k.H - a.bounds[3])
        b = move(b, a.bounds[2] + 0.04 * self.h - b.bounds[0], self.k.H - b.bounds[3])
        return self.seat(combine(a, b))

    def barred(self, letter, *heights, over=0.1, x=None):
        path = self.k.g(letter)
        x0, _, x1, _ = path.bounds
        o = over * self.h
        end = x1 + o if x is None else x0 + x * (x1 - x0)
        if self.drop:
            blade = lambda v: ornate.draw(lambda q: q.blade((x0 - o) / self.h, end / self.h, v), self.k)
            bars = [blade(v) for v in heights]
        else:
            bars = [self.k.bar(x0 - o, end, self.k.y(v), max(self.k.bar_t * 0.85, 0.3 * self.k.S)) for v in heights]
        path = union(path, *bars)
        dx = max(0, 0.3 * self.sb - path.bounds[0])
        return move(path, dx), max(self.k.w(letter) + dx, path.bounds[2] + dx + 0.3 * self.sb)

    def staff(self, x, y0, y1):
        """The rod of the ornate faces, strong enough to be the stroke of a sign."""
        u, b = self.h, self.k.b
        return ornate.draw(lambda q: q.staff(x / u, (y0 - b) / u, (y1 - b) / u), self.k)

    def cent(self):
        k = self.s.small
        path = k.g("c")
        x0, _, x1, _ = path.bounds
        c, e = (x0 + x1) / 2, 0.16 * (k.H - k.b)
        if self.drop:
            return union(path, self.staff(c, k.b - e, k.H + e)), k.w("c")
        pole = stroke(parse(f"M {c} {k.b - e} L {c} {k.H + e}"), Nib(self.t * 0.8, self.t * 0.8, k.nib.cap))
        return union(path, pole), k.w("c")

    def pound(self, bars=(0.46,)):
        k, w = self.k, 0.78 * self.k.Dw
        path = k.draw(w, ("M .95 .8 C .92 .93 .8 1 .64 1 C .42 1 .32 .88 .32 .72 C .32 .5 .44 .4 .4 .22 C .38 .1 .24 .03 .06 .0", dict(profile=[0.7, 1, 1, 0.8])),
                      ("M .0 .0 L 1 .0", {}))
        t = max(k.bar_t * 0.85, 0.3 * k.S)
        if len(bars) > 1:
            t = min(t, 0.085 * self.h)
        return self.seat(union(path, *(k.bar(0.06 * w, 0.74 * w, k.y(v), t) for v in bars)))

    def lira(self):
        """The pound sign with a second bar."""
        if not self.s.has("£"):
            return self.pound((0.38, 0.55))
        path, w = self.g("£")
        widest = lambda y: max(((b - a, a, b) for a, b in spans(path, y)), default=(0, 0, 0))
        reach, middle = max((widest(y)[0], y) for y in (self.k.y(v / 200) for v in range(42, 130)))
        ends, step = [], 0.002 * self.h
        for way in (-1, 1):
            y = middle
            while widest(y + way * step)[0] > 0.8 * reach:
                y += way * step
            ends.append(y)
        low, high = ends
        t, (_, x0, x1), (_, x2, x3) = high - low, widest(low + 0.2 * (high - low)), widest(high - 0.2 * (high - low))
        lean = (x3 - x1) / (0.6 * t)
        up, dx = 2.1 * t, 2.1 * t * lean
        bar = polygon([(x3 - reach + dx - lean * 0.8 * t, low + up), (x3 + dx - lean * 0.8 * t, low + up), (x3 + dx + lean * 0.2 * t, high + up), (x3 - reach + dx + lean * 0.2 * t, high + up)])
        return union(path, bar), w

    def section(self):
        """An S whose ends run on into a second S below it, so that both close a ring in the middle."""
        k = self.k
        low, high = k.b - 0.15 * self.h, k.H + (0.015 * self.h if k.style in ("serif", "sans") else 0)
        width = {"wedge": 0.95 * k.g("S").bounds[2] - 0.95 * k.g("S").bounds[0], "serif": 0.46 * self.h, "ink": 0.5 * self.h}.get(k.style, 0.44 * self.h)
        t = min(max(0.8 * k.S, k.T), 0.165 * self.h)
        width += 1.2 * max(0, t - 0.13 * self.h)
        thin = {"serif": max(k.T, 0.4 * t), "wedge": min(0.62 * t, k.T)}.get(k.style, 0.92 * t)
        pen = Nib(t, thin, k.nib.cap)
        at = lambda x, y: (t / 2 + x * (width - t), low + thin / 2 + y * (high - low - thin))
        spec = "M .745 .297 C .9 .325 1 .39 1 .465 C 1 .55 .8 .575 .5 .635 C .24 .69 .06 .74 .06 .85 C .06 .94 .25 1 .52 1 C .76 1 .9 .955 .92 .87"
        weights = [0.8, 1, 1.2 if k.style == "serif" else 1.05, 1, 1, 0.75 if k.style == "serif" else 0.95]
        one = stroke([tuple(at(x, y) for x, y in seg) for seg in parse(spec)], pen, weights, pieces=6)
        if k.style == "serif":
            # a drop, flush with the outside of the curve
            r = 0.64 * t
            one = union(one, ellipse(one.bounds[0] + 0.86 * (width - t) + 0.875 * t - r, at(0, 0.862)[1], r))
        cx, cy = at(0.5, 0.5)
        return self.seat(union(one, affine(one, a=-1, d=-1, e=2 * cx, f=2 * cy)))

    def micro(self):
        """The small u with its first stem drawn down below the line."""
        k = self.s.small
        if self.drop and k.kind != "lc":
            return self.seat(ornate.draw(ornate.micro, self.k), 0.06 * self.h)
        path = k.g("u")
        edges = k.stem(path, 0.6)
        if k.kind == "lc":
            # the end of the stem of p, as wide as the stem of u
            p, low = k.g("p"), -0.05 * k.H
            p0, p1 = k.stem(p, low / k.H)
            x0, x1 = edges
            size = (x1 - x0) / (p1 - p0)
            return union(path, affine(clip(p, y1=low), a=size, e=x0 - size * p0), rect(x0, low - 1, x1, 0.5 * k.H)), k.w("u")
        if k.style == "ink":
            return union(path, k.post(sum(edges) / 2, k.desc, k.y(0.7))), k.w("u")

        def leg(x0, x1, y):
            c, size = (x0 + x1) / 2, (x1 - x0) / k.S
            serif = k.serif(c, y)
            return union(rect(x0, y, x1, k.y(0.6)), affine(serif, a=size, e=c - size * c) if serif else None)

        # the first stem goes on below the line, without the foot it had there
        path = subtract(path, rect(-1e4, -1e4, edges[0], k.y(0.3)))
        return union(path, leg(*edges, k.desc), leg(*k.stem(path, 0.6, -1), k.b)), k.w("u")

    def pilcrow(self):
        k = self.k
        t = {"serif": max(0.6 * k.S, k.T), "wedge": 0.55 * k.S}.get(k.style, 0.85 * k.S)
        top, low, cut = k.H, k.b - 0.13 * self.h, k.y(0.43)
        r = (top - cut) / 2
        gap = max(0.95 * t, 0.07 * self.h)
        x = max(0.62 * r, 0.3 * self.h) if k.style != "wedge" else 0.24 * self.h
        bowl = union(clip(ellipse(x, cut + r, x, r), x1=x + 1), rect(x, cut, x + 0.6 * t + 0.06 * self.h, top))
        first = bowl.bounds[2]
        end = first + gap + t
        if k.style == "ink":
            pen, y = Nib(t, t, "round"), top - t / 2
            poles = [stroke(parse(f"M {c} {y} C {c + 0.1 * t} {y - 0.4 * self.h} {c - 0.1 * t} {y - 0.7 * self.h} {c} {low + t / 2}"), pen) for c in (first - t / 2, end - t / 2)]
            return self.seat(union(bowl, *poles, stroke(parse(f"M {x} {y} L {end - t / 2} {y}"), pen)))
        bar = max(k.T, 0.55 * t) if k.style != "sans" else 0.9 * t
        return self.seat(union(bowl, rect(first - t, low, first, top), rect(end - t, low, end, top), rect(x, top - bar, end, top)))

    def currency_ring(self):
        r, t, y = 0.24 * self.h, self.t * 0.85, self.mid
        e = 0.33 * self.h
        arms = [stroke(parse(f"M {a * 0.62 * r} {y + b * 0.62 * r} L {a * e} {y + b * e}"), Nib(t, t, self.k.nib.cap)) for a in (-1, 1) for b in (-1, 1)]
        return self.seat(subtract(union(ellipse(0, y, r), *arms), ellipse(0, y, r - t)))

    def dagger(self, double=False):
        """A cross whose arms narrow to the middle."""
        k, t = self.k, self.t
        w, low = 0.2 * self.h, k.b - 0.13 * self.h
        if k.style == "ink":
            path = [k.post(0, low, k.H)]
            return self.seat(union(affine(path[0], a=0.8), *(k.bar(-w, w, k.y(v), 0.85 * t) for v in ((0.7, 0.18) if double else (0.7,)))))
        a, b = 0.58 * t, 0.34 * t
        cross = k.y(0.7)
        foot = (a, low) if double else (0.16 * t, low)
        path = [polygon([(-a, k.H), (a, k.H), (b, cross), (b, self.mid if double else cross), foot, (-foot[0], low), (-b, self.mid if double else cross), (-b, cross)])]
        a, b = 0.5 * t, 0.32 * t
        for y in ((cross, k.H + low - cross) if double else (cross,)):
            path.append(polygon([(-w, y - a), (0, y - b), (w, y - a), (w, y + a), (0, y + b), (-w, y + a)]))
        return self.seat(union(*path))

    def permille(self):
        path, w = self.g("%")
        # the lower right ring of the percent sign, once more
        x0, y0, x1, y1 = path.bounds
        rings = [c for c in contours(path) if c.bounds[0] > x0 + 0.45 * (x1 - x0) and c.bounds[3] < y0 + 0.62 * (y1 - y0)]
        if not rings:
            return None
        ring = combine(*rings)
        step = ring.bounds[2] - ring.bounds[0] + 0.035 * self.h
        return combine(path, move(ring, step)), w + step

    def turned_mark(self, char):
        found = self.g(char)
        if not found:
            return None
        path, w = found
        x0, y0, x1, y1 = path.bounds
        # hangs below the line beside lowercase, stands on it beside capitals
        top = self.s.small.H if self.s.small.kind == "lc" else y0 + y1
        return affine(path, a=-1, d=-1, e=w, f=top), w

    def question(self):
        k = self.k
        body = glottal(k, k.b + 0.26 * self.h, k.H, 0.62 * k.Dw, foot=False)
        x = 0.31 * k.Dw
        d = self.dot(0.95)
        return self.seat(combine(body, move(d, x, k.b - d.bounds[1])))

    def exclaim(self):
        k, s = self.k, self.k.S
        d = self.dot(0.95)
        return self.seat(combine(polygon([(-0.55 * s, k.H), (0.55 * s, k.H), (0.18 * s, k.y(0.28)), (-0.18 * s, k.y(0.28))]), move(d, 0, k.b - d.bounds[1])))

    def straight_quote(self, double=False):
        found = "'" if self.s.has("'") else None
        if found:
            path, _ = self.g("'")
        else:
            t = 0.62 * self.k.S
            path = polygon([(-t * 0.6, self.k.H), (t * 0.6, self.k.H), (t * 0.32, self.k.y(0.66)), (-t * 0.32, self.k.y(0.66))])
            if self.k.style == "ink":
                path = stroke(parse(f"M 0 {self.k.y(0.95)} L 0 {self.k.y(0.7)}"), Nib(t, t, "round"), [1, 0.7])
        if double:
            path = combine(path, move(path, path.bounds[2] - path.bounds[0] + 0.09 * self.h))
        return self.seat(path, 0.07 * self.h)

    def saltillo(self, capital):
        k = self.k if capital else self.s.small
        t = 0.5 * k.S if k.style != "sans" else 0.45 * k.S
        top = k.H if capital else max(k.asc * 0.97, k.H)
        length = 0.34 * self.h
        path = polygon([(-t * 0.95, top), (t * 0.95, top), (t * 0.5, top - length), (-t * 0.5, top - length)])
        return self.seat(path, 0.09 * self.h)

    def tone(self, level):
        t = max(self.k.T, 0.4 * self.k.S)
        w, y = 0.34 * self.h, self.k.b + t / 2 + (level - 1) / 4 * (self.h - t)
        return self.seat(union(rect(w - t, self.k.b, w, self.k.H), rect(0, y - t / 2, w, y + t / 2)))

    def click(self, count=1, cross=False):
        t = max(self.k.T, 0.42 * self.k.S)
        low, high = self.k.b - 0.2 * self.h, self.k.H + 0.04 * self.h
        poles = [rect(i * 0.24 * self.h, low, i * 0.24 * self.h + t, high) for i in range(count)]
        if cross:
            w, c = 0.2 * self.h, t / 2
            poles += [self.k.bar(c - w, c + w, self.k.y(v), t * 0.9) for v in (0.4, 0.62)]
        return self.seat(union(*poles), 0.12 * self.h)

    def bullseye(self):
        path = self.k.g("O")
        c = center(path)
        return combine(path, move(self.dot(0.9), c[0], c[1])), self.k.w("O")

    def dotted_circle(self):
        r = 0.3 * self.h
        d = 0.035 * self.h
        y = self.s.small.H / 2 if self.s.small.kind != "cap" else self.mid
        dots = [ellipse(r * math.cos(a * math.pi / 6), y + r * math.sin(a * math.pi / 6), d) for a in range(12)]
        return self.seat(combine(*dots))

    def colon(self):
        d = self.dot(0.95)
        H = self.dot_line()
        r = d.bounds[3]
        return self.seat(combine(move(d, 0, r), move(d, 0, H - r)))

    def dot_line(self):
        """Top of the upper dot of a colon."""
        full = self.drop and self.s.small.kind != "lc"
        return self.k.y(0.55) if full else self.s.small.H

    def semicolon(self):
        d, c = self.dot(0.95), self.comma()
        c = move(c, 0, self.k.b + 0.12 * self.h - c.bounds[3])
        return self.seat(combine(c, move(d, center(c)[0], self.dot_line() - d.bounds[3])))

    def length_mark(self, half=False):
        H, w, a = self.s.small.H, 0.09 * self.h + 0.3 * self.k.S, 0.3 * self.s.small.H
        up = polygon([(-w, H), (w, H), (0, H - a)])
        return self.seat(up if half else combine(up, polygon([(-w, 0), (0, a), (w, 0)])))

    def centered_dot(self):
        y = 0.52 * self.s.small.H if self.s.small.kind == "lc" else self.mid
        dot = self.dot()
        if self.s.has("."):
            # the font's own full stop, raised
            dot = self.s.path(".")
            x, middle = center(dot)
            dot = move(dot, -x, -middle)
        return self.seat(move(dot, 0, y), 0.07 * self.h)

    def catalan_dot(self):
        """The dot of l·l, spaced to sit between the two."""
        path, _ = self.g("·")
        return self.seat(path, 0.05 * self.h)

    def plus(self, size=1.0):
        r, t, y = self.plus_size
        r *= size
        return self.seat(union(self.k.bar(-r, r, y, t), stroke(parse(f"M 0 {y - r} L 0 {y + r}"), Nib(t, t, self.k.nib.cap))))

    def beside_plus(self, path):
        """Give a sign the width of the plus sign of the font."""
        if self.k.style == "ink" or not self.s.has("+"):
            return self.seat(path)
        w = max(self.s.advance("+"), path.bounds[2] - path.bounds[0] + 0.08 * self.h)
        return move(path, w / 2 - center(path)[0]), w

    def minus(self):
        r, t, y = self.plus_size
        return self.beside_plus(self.k.bar(-r, r, y, t))

    def plus_minus(self):
        r, t, y = self.plus_size
        gap = 0.55 * r
        lift = max(0, self.k.b + t + gap - (y - r)) if not self.drop else 0.1 * self.h
        path = union(self.k.bar(-r, r, y + lift, t), stroke(parse(f"M 0 {y + lift - r} L 0 {y + lift + r}"), Nib(t, t, self.k.nib.cap)))
        return self.beside_plus(combine(path, self.k.bar(-r, r, max(self.k.b, y + lift - r - gap - t) + t / 2, t)))

    def times(self):
        r, t, y = self.plus_size
        r *= 0.74 if self.k.style != "ink" else 0.8
        return self.beside_plus(union(*(stroke(parse(f"M {-r} {y - s * r} L {r} {y + s * r}"), Nib(t, t, self.k.nib.cap)) for s in (-1, 1))))

    def divide(self):
        path, w = self.minus()
        d, x, y = self.dot(0.8), center(path)[0], self.plus_size[2]
        return combine(path, move(d, x, y + 0.2 * self.h), move(d, x, y - 0.2 * self.h)), w

    def logical_not(self):
        r, t, y = self.plus_size
        y += 0.2 * r
        return self.beside_plus(union(self.k.bar(-r, r, y, t), rect(r - t, y - 0.75 * r, r, y + t / 2) if self.k.style != "ink" else stroke(parse(f"M {r} {y} L {r} {y - 0.8 * r}"), Nib(t, t, "round"))))

    def degree(self):
        ring = self.m[M.RING]
        ring = scale(ring, 1.15)
        return self.seat(move(ring, 0, self.k.H - ring.bounds[3]))

    def broken_bar(self):
        path, w = self.g("|")
        _, d, _, u = path.bounds
        m, gap = (d + u) / 2, 0.075 * self.h
        return combine(clip(path, y1=m - gap), clip(path, y0=m + gap)), w

    def primes(self, count):
        # steeper than an acute accent, and tapering to its foot
        top, low, t = self.k.H, self.k.y(0.62), min(max(self.k.T, 0.72 * self.k.S), 0.13 * self.h)
        lean = 0.12 * self.h
        if self.k.style == "ink":
            one = stroke(parse(f"M {lean} {top - t / 2} L 0 {low + t / 4}"), Nib(t, t, "round"), [1, 0.6])
        else:
            one = polygon([(lean - t / 2, top), (lean + t / 2, top), (0.22 * t, low), (-0.22 * t, low)])
        step = t + 0.1 * self.h
        return self.seat(combine(*(move(one, i * step) for i in range(count))), 0.05 * self.h)

    def infinity(self):
        """Two bowls and one crossing: an 8 lying down."""
        r, x = 0.2 * self.h, 0.27 * self.h
        _, t, y = self.plus_size
        t *= 0.9
        half = f"C {0.1 * self.h} {y + 0.12 * self.h} {0.16 * self.h} {y + r} {x + 0.02 * self.h} {y + r} C {x + 0.14 * self.h} {y + r} {x + 0.21 * self.h} {y + 0.6 * r} {x + 0.21 * self.h} {y} C {x + 0.21 * self.h} {y - 0.6 * r} {x + 0.14 * self.h} {y - r} {x + 0.02 * self.h} {y - r} C {0.16 * self.h} {y - r} {0.1 * self.h} {y - 0.12 * self.h} 0 {y}"
        right = stroke(parse(f"M 0 {y} {half}"), Nib(t, t, "round"))
        return self.seat(union(right, affine(right, a=-1)))

    def ellipsis(self):
        d = self.dot()
        step = d.bounds[2] * 2 + 0.16 * self.h
        return self.seat(combine(*(move(d, i * step, self.k.b - d.bounds[1]) for i in range(3))))

    def period(self):
        d = self.dot()
        return self.seat(move(d, 0, self.k.b - d.bounds[1]))

    def numero(self):
        o = self.raised("o", 0.35, 0.62)
        path = move(o[0], self.k.w("N") + 0.0 * self.h)
        return combine(self.k.g("N"), path, self.k.bar(path.bounds[0], path.bounds[2], path.bounds[1] - 0.09 * self.h, self.t * 0.6)), self.k.w("N") + o[1]

    def pesetas(self):
        p, t = self.k.g("P"), self.s.small.g("t")
        return combine(p, move(t, self.k.w("P"))), self.k.w("P") + self.s.small.w("t")

    def turkish_lira(self):
        k = self.k
        x, w = 0.3 * k.Ow, 0.85 * k.Ow
        t = max(k.bar_t * 0.85, 0.3 * k.S)
        stem = k.post(x, k.b + k.T * 0.3, k.H)
        bowl = stroke(parse(f"M {x} {k.b + k.T / 2} C {0.7 * w} {k.b + k.T / 2} {w} {k.y(0.14)} {w} {k.y(0.42)}"), k.nib)
        bars = [stroke(parse(f"M {x - 0.22 * self.h} {k.y(v)} L {x + 0.3 * self.h} {k.y(v + 0.16)}"), Nib(t, t, k.nib.cap)) for v in (0.42, 0.58)]
        return self.seat(union(stem, bowl, *bars))

    def hash(self):
        return self.seat(self.line("M .3 0 L .5 1", "M .75 0 L .95 1", "M .05 .33 L 1.05 .33", "M .15 .67 L 1.15 .67", w=0.55, pen=Nib(self.t * 0.8, self.t * 0.8, self.k.nib.cap)))

    def dollar(self):
        path = self.k.g("S")
        x, e = center(path)[0], 0.12 * self.h
        if self.drop:
            # on the rod the S already has
            x, y0, y1 = self.rod_of(path)
            return union(path, self.staff(x, self.k.b - e, self.k.H + e)), self.k.w("S")
        return union(path, stroke(parse(f"M {x} {self.k.b - e} L {x} {self.k.H + e}"), Nib(self.t * 0.8, self.t * 0.8, self.k.nib.cap))), self.k.w("S")

    def rod_of(self, path):
        """Where the longest upright hairline of an ornate letter stands."""
        x0, y0, x1, y1 = path.bounds
        best = (0, center(path)[0])
        for i in range(1, 200):
            x = x0 + (x1 - x0) * i / 200
            for a, b in spans(path, x, 0):
                best = max(best, (b - a, x))
        return best[1], y0, y1

    def at_sign(self):
        a = self.s.small.g("a")
        # as large as fits inside the ring with some room
        size = (1.02 if self.drop and self.s.small.kind != "lc" else 0.86) * self.h / math.hypot(a.bounds[2] - a.bounds[0], a.bounds[3] - a.bounds[1])
        a = scale(a, size)
        c = center(a)
        a = move(a, -c[0], self.mid - c[1])
        r, t = 0.62 * self.h, self.t * 0.75
        ring = subtract(ellipse(0, self.mid, r), ellipse(0, self.mid, r - t), polygon([(0.33 * self.h, self.mid - 0.12 * self.h), (self.h, self.mid - 0.12 * self.h), (self.h, self.mid - 0.62 * self.h), (0.4 * self.h, self.mid - 0.62 * self.h)]))
        return self.seat(combine(a, ring), 0.05 * self.h)


def _strokes(*specs, w=0.5, y0=0.0, y1=1.0):
    def recipe(self):
        return self.seat(self.line(*specs, w=w, y0=self.k.y(y0), y1=self.k.y(y1), pen=Nib(self.t * 0.85, self.t * 0.85, self.k.nib.cap)))
    return recipe


SPACING = {
    "¨": M.DIERESIS, "¯": M.MACRON, "´": M.ACUTE, "¸": M.CEDILLA, "ˆ": M.CIRCUMFLEX, "ˇ": M.CARON, "ˈ": 0x30D, "ˉ": M.MACRON,
    "ˊ": M.ACUTE, "ˋ": M.GRAVE, "ˌ": 0x329, "˘": M.BREVE, "˙": M.DOT, "˚": M.RING, "˛": M.OGONEK, "˜": M.TILDE, "˝": M.DOUBLE_ACUTE, "`": M.GRAVE,
}

SIMPLE = {
    "!": Symbols.exclaim, "?": Symbols.question, "¡": lambda s: s.turned_mark("!"), "¿": lambda s: s.turned_mark("?"),
    ".": Symbols.period, ";": lambda s: s.semicolon(), ",": lambda s: s.quote(low=True), "-": lambda s: s.dash(0.26 * s.h, 0.06 * s.h),
    "'": Symbols.straight_quote, '"': lambda s: s.straight_quote(True), ":": Symbols.colon,
    "’": Symbols.quote, "ʼ": Symbols.quote, "‘": lambda s: s.quote(turned=True), "ʻ": lambda s: s.quote(turned=True),
    "‛": lambda s: s.quote(reverse=True), "ʽ": lambda s: s.quote(reverse=True), "‚": lambda s: s.quote(low=True),
    "“": lambda s: s.quote(turned=True, double=True), "”": lambda s: s.quote(double=True), "ˮ": lambda s: s.quote(double=True),
    "„": lambda s: s.quote(low=True, double=True), "‟": lambda s: s.quote(reverse=True, double=True),
    "«": lambda s: s.guillemet(double=True), "»": lambda s: s.guillemet(True, True), "‹": lambda s: s.guillemet(), "›": lambda s: s.guillemet(True),
    "–": lambda s: s.dash(0.5 * s.upm, 0.02 * s.h), "—": lambda s: s.dash(0.92 * s.upm, 0.02 * s.h), "―": lambda s: s.dash(0.92 * s.upm, 0.02 * s.h),
    "‐": Symbols.like_hyphen, "‑": Symbols.like_hyphen, "˗": Symbols.like_hyphen,
    "·": Symbols.centered_dot, "‧": Symbols.centered_dot, "•": lambda s: s.seat(ellipse(0, s.k.y(0.45), 0.16 * s.h)),
    "…": Symbols.ellipsis, "′": lambda s: s.primes(1), "″": lambda s: s.primes(2), "ʹ": lambda s: s.primes(1), "ʺ": lambda s: s.primes(2),
    "¢": Symbols.cent, "£": Symbols.pound, "₤": Symbols.lira, "¤": Symbols.currency_ring, "¥": lambda s: s.barred("Y", 0.22, 0.4, over=0.02),
    "€": lambda s: s.barred("C", 0.4, 0.6, x=0.72), "₣": lambda s: s.barred("F", 0.22, x=0.6), "₦": lambda s: s.barred("N", 0.4, 0.6, over=0.06),
    "₱": lambda s: s.barred("P", 0.62, 0.79, over=0.08), "₽": lambda s: s.barred("P", 0.22, x=0.7), "₧": Symbols.pesetas, "₺": Symbols.turkish_lira,
    "₫": lambda s: s.dong(), "№": Symbols.numero, "ℓ": lambda s: s.script_l(),
    "§": Symbols.section, "µ": Symbols.micro, "¶": Symbols.pilcrow, "©": lambda s: s.circled("C"), "®": lambda s: s.circled("R"), "™": Symbols.trademark,
    "¦": Symbols.broken_bar, "|": lambda s: s.pipe(), "‖": lambda s: s.pipe(2), "¬": Symbols.logical_not, "°": Symbols.degree, "±": Symbols.plus_minus,
    "∞": Symbols.infinity,
    "+": Symbols.plus, "−": Symbols.minus, "×": Symbols.times, "÷": Symbols.divide, "˖": lambda s: s.plus(0.56),
    "†": Symbols.dagger, "‡": lambda s: s.dagger(True), "‰": Symbols.permille,
    "/": _strokes("M 0 -.08 L .8 1.08"), "\\": _strokes("M 0 1.08 L .8 -.08"), "⁄": _strokes("M 0 0 L .8 1"), "∕": _strokes("M 0 0 L .8 1"),
    "<": _strokes("M .8 0 L 0 .5", "M 0 .5 L .8 1", y0=0.15, y1=0.7), ">": _strokes("M 0 0 L .8 .5", "M .8 .5 L 0 1", y0=0.15, y1=0.7),
    "=": _strokes("M 0 0 L .85 0", "M 0 1 L .85 1", y0=0.32, y1=0.54), "꞊": _strokes("M 0 0 L .55 0", "M 0 1 L .55 1", y0=0.25, y1=0.47),
    "⸗": _strokes("M 0 0 L .5 .5", "M 0 .9 L .5 1.4", y0=0.18, y1=0.42),
    "[": _strokes("M .5 1.08 L 0 1.08", "M 0 1.08 L 0 -.08", "M 0 -.08 L .5 -.08", w=0.45), "]": _strokes("M 0 1.08 L .5 1.08", "M .5 1.08 L .5 -.08", "M .5 -.08 L 0 -.08", w=0.45),
    "{": _strokes("M .55 1.08 C .1 1.08 .5 .56 0 .5", "M 0 .5 C .5 .44 .1 -.08 .55 -.08", w=0.5), "}": _strokes("M 0 1.08 C .45 1.08 .05 .56 .55 .5", "M .55 .5 C .05 .44 .45 -.08 0 -.08", w=0.5),
    "^": _strokes("M 0 0 L .4 1", "M .4 1 L .8 0", y0=0.6, y1=1.0), "~": _strokes("M 0 .2 C .15 .9 .3 .9 .45 .5 C .6 .1 .75 .1 .9 .8", y0=0.34, y1=0.54),
    "_": lambda s: (s.k.bar(0, 0.6 * s.h, s.k.b - 0.12 * s.h, s.t * 0.7), 0.6 * s.h), "#": Symbols.hash, "$": Symbols.dollar, "@": Symbols.at_sign,
    "ʾ": lambda s: s.half_ring(True), "ʿ": lambda s: s.half_ring(False),
    "ː": Symbols.length_mark, "ˑ": lambda s: s.length_mark(True), "꞉": lambda s: s.g(":"),
    "Ꞌ": lambda s: s.saltillo(True), "ꞌ": lambda s: s.saltillo(False),
    "ǀ": Symbols.click, "ǁ": lambda s: s.click(2), "ǂ": lambda s: s.click(cross=True), "ǃ": lambda s: s.g("!"), "ʘ": Symbols.bullseye,
    "⁊": lambda s: s.tironian(), "◌": Symbols.dotted_circle,
    **{c: (lambda level: lambda s: s.tone(level))(5 - i) for i, c in enumerate("˥˦˧˨˩")},
}


def _half_ring(self, right):
    r, t, y = 0.12 * self.h + 0.3 * self.t, self.t * 0.75, self.k.H - 0.17 * self.h
    ring = clip(self.ring(r, t, 0, y), x0=0)
    return self.seat(ring if right else mirror(ring), 0.06 * self.h)


def _pipe(self, count=1):
    t = max(self.k.T, 0.5 * self.t) if self.k.style != "wedge" else 0.4 * self.k.S
    poles = [rect(i * (t + 0.12 * self.h), self.k.b - 0.2 * self.h, i * (t + 0.12 * self.h) + t, self.k.H + 0.1 * self.h) for i in range(count)]
    return self.seat(combine(*poles), 0.16 * self.h)


def _dong(self):
    found = self.g("đ")
    path, w = found
    x0, y0, x1, _ = path.bounds
    return combine(path, self.k.bar(x0 + 0.05 * self.h, x1 - 0.05 * self.h, y0 - 0.1 * self.h, self.t * 0.6)), w


def _script_l(self):
    k = self.k
    pen = Nib(min(k.thin.thick, (0.125 if k.style == "wedge" else 0.14) * self.h), min(k.thin.thin, 0.115 * self.h), k.nib.cap)
    # a heavy one is wider, to keep its loop open
    width = max(0.5 * k.Dw, (0.46 if k.style == "wedge" else 0.4) * self.h) + 2.4 * max(0, pen.thick - 0.115 * self.h)
    return self.seat(k.draw(width, ("M .0 .3 C .5 .5 1 .75 1 .9 C 1 1 .85 1.02 .7 .98 C .4 .9 .3 .5 .3 .25 C .3 .05 .5 0 .65 0 C .8 0 .95 .08 1 .2", {}), nib=pen))


def _tironian(self):
    k = self.k
    w = 0.62 * k.Dw
    low = -0.2 * self.h
    return self.seat(union(k.draw(w, "M 0 1 L 1 1", top=0.72 * k.H), stroke(parse(f"M {w - k.S * 0.5} {0.72 * k.H - (k.S / 2 if k.style == 'ink' else 0)} C {w - 0.5 * k.S} {0.4 * k.H} {0.45 * w} {0.2 * k.H} {0.3 * w} {low}"), k.nib, [1, 0.8])))


Symbols.half_ring, Symbols.pipe, Symbols.dong, Symbols.script_l, Symbols.tironian = _half_ring, _pipe, _dong, _script_l, _tironian
