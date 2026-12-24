"""Punctuation, modifier letters, currency and figures.

Only missing symbols are built. The drop-cap faces have no figures or punctuation
of their own; theirs are drawn in ornate.py.
"""

import math

from . import charset as C, marks as M, ornate
from .geometry import (
    Nib, affine, center, clip, combine, ellipse, fit, mirror, move, parse, polygon, rect, scale,
    stroke, subtract, turn, union,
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
        self.upm = source.font["head"].unitsPerEm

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

    # -- entry --
    def build(self, char):
        if self.drop and (char in ornate.FIGURES or char in ornate.SIGNS):
            recipe = ornate.FIGURES.get(char) or ornate.SIGNS[char]
            return self.seat(ornate.draw(recipe, self.k), 0.06 * self.h)
        if char in C.RAISED:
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
        w, r = 0.17 * self.h, 0.2 * self.h
        y = self.k.b + 0.38 * self.h
        t = max(self.k.T, 0.5 * self.k.S) if self.k.style != "wedge" else 0.5 * self.k.S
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
        glyph = self.k.g(letter)
        x0, y0, x1, y1 = glyph.bounds
        size = 0.52
        inner = affine(glyph, a=size, d=size, e=-size * (x0 + x1) / 2, f=self.mid - size * (y0 + y1) / 2)
        return self.seat(combine(self.ring(r, max(0.045 * self.h, 0.5 * self.t), 0, self.mid), inner), 0.05 * self.h)

    def trademark(self):
        t, m = self.k.g("T"), self.k.g("M")
        size = 0.42
        a = scale(t, size)
        b = scale(m, size)
        a = move(a, -a.bounds[0], self.k.H - a.bounds[3])
        b = move(b, a.bounds[2] + 0.04 * self.h - b.bounds[0], self.k.H - b.bounds[3])
        return self.seat(combine(a, b))

    def barred(self, letter, *heights, over=0.1, x=None):
        path = self.k.g(letter)
        x0, _, x1, _ = path.bounds
        o = over * self.h
        bars = [self.k.bar(x0 - o, (x1 if x is None else x0 + x * (x1 - x0)) + (o if x is None else 0), self.k.y(v), max(self.k.bar_t * 0.85, 0.3 * self.k.S)) for v in heights]
        path = union(path, *bars)
        dx = max(0, 0.3 * self.sb - path.bounds[0])
        return move(path, dx), max(self.k.w(letter) + dx, path.bounds[2] + dx + 0.3 * self.sb)

    def cent(self):
        k = self.s.small
        path = k.g("c")
        x0, _, x1, _ = path.bounds
        c, e = (x0 + x1) / 2, 0.16 * (k.H - k.b)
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

    def section(self):
        path = self.k.g("S")
        x0, y0, x1, y1 = path.bounds
        w = x1 - x0
        half = fit(path, 0, 0, 0.72 * w, 0.66 * self.h)
        lower = move(half, 0, self.k.b - 0.16 * self.h)
        upper = move(half, 0, self.k.H - 0.62 * self.h)
        return self.seat(union(lower, upper))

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

        return union(path, leg(*edges, k.desc), leg(*k.stem(path, 0.6, -1), k.b)), k.w("u")

    def pilcrow(self):
        k, w = self.k, 0.62 * self.h
        t = max(0.45 * k.S, k.T)
        bowl = clip(union(ellipse(0.42 * w, k.y(0.72), 0.42 * w, 0.28 * self.h), rect(0.42 * w, k.y(0.44), 0.66 * w, k.H)), y1=k.H)
        d = k.b - 0.1 * self.h
        return self.seat(union(bowl, rect(0.55 * w, d, 0.55 * w + t, k.H), rect(0.55 * w + 2.1 * t, d, 0.55 * w + 3.1 * t, k.H), rect(0.42 * w, k.H - t * 0.8, 0.55 * w + 3.1 * t, k.H)))

    def currency_ring(self):
        r, t, y = 0.24 * self.h, self.t * 0.85, self.mid
        e = 0.33 * self.h
        arms = [stroke(parse(f"M {a * 0.62 * r} {y + b * 0.62 * r} L {a * e} {y + b * e}"), Nib(t, t, self.k.nib.cap)) for a in (-1, 1) for b in (-1, 1)]
        return self.seat(subtract(union(ellipse(0, y, r), *arms), ellipse(0, y, r - t)))

    def dagger(self, double=False):
        t = self.t
        w = 0.21 * self.h
        path = [polygon([(-0.55 * t, self.k.H), (0.55 * t, self.k.H), (0.38 * t, self.mid), (0.55 * t if double else 0.2 * t, self.k.b - 0.12 * self.h), (-0.55 * t if double else -0.2 * t, self.k.b - 0.12 * self.h), (-0.38 * t, self.mid)])]
        for v in ((0.7, 0.18) if double else (0.7,)):
            path.append(self.k.bar(-w, w, self.k.y(v), 0.8 * t))
        return self.seat(union(*path))

    def permille(self):
        path, w = self.g("%")
        # the lower right ring of the percent sign, once more
        from .geometry import contours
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

    def colon(self, char="꞉"):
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
        return self.seat(move(self.dot(), 0, y), 0.07 * self.h)

    def catalan_dot(self):
        """The dot of l·l, spaced to sit between the two."""
        path, _ = self.g("·")
        return self.seat(path, 0.05 * self.h)

    def plus(self, w=0.25):
        t, y = self.t * 0.85, self.k.y(0.42)
        r = w * self.h
        return self.seat(union(self.k.bar(-r, r, y, t), stroke(parse(f"M 0 {y - r} L 0 {y + r}"), Nib(t, t, self.k.nib.cap))))

    def minus(self, w=0.25, y=0.42):
        r = w * self.h
        return self.seat(self.k.bar(-r, r, self.k.y(y), self.t * 0.85))

    def plus_minus(self):
        path, w = self.plus()
        t = self.t * 0.85
        return union(move(path, 0, 0.1 * self.h), self.k.bar(path.bounds[0], path.bounds[2], self.k.b + t / 2, t)), w

    def times(self):
        r, y = 0.2 * self.h, self.k.y(0.42)
        t = self.t * 0.85
        return self.seat(union(*(stroke(parse(f"M {-r} {y - s * r} L {r} {y + s * r}"), Nib(t, t, self.k.nib.cap)) for s in (-1, 1))))

    def divide(self):
        path, w = self.minus()
        d, x, y = self.dot(0.8), w / 2, self.k.y(0.42)
        return combine(path, move(d, x, y + 0.2 * self.h), move(d, x, y - 0.2 * self.h)), w

    def logical_not(self):
        r, y, t = 0.25 * self.h, self.k.y(0.46), self.t * 0.85
        return self.seat(union(self.k.bar(-r, r, y, t), rect(r - t, y - 0.2 * self.h, r, y)))

    def degree(self):
        ring = self.m[M.RING]
        ring = scale(ring, 1.15)
        return self.seat(move(ring, 0, self.k.H - ring.bounds[3]))

    def broken_bar(self):
        t = max(self.k.T, 0.5 * self.t) if self.k.style != "wedge" else 0.4 * self.k.S
        d, u = self.k.b - 0.2 * self.h, self.k.H + 0.1 * self.h
        m = (d + u) / 2
        return self.seat(combine(rect(0, d, t, m - 0.08 * self.h), rect(0, m + 0.08 * self.h, t, u)), 0.16 * self.h)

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
        r, x, y, t = 0.2 * self.h, 0.27 * self.h, self.k.y(0.42), 0.85 * self.t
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
        return union(path, stroke(parse(f"M {x} {self.k.b - e} L {x} {self.k.H + e}"), Nib(self.t * 0.8, self.t * 0.8, self.k.nib.cap))), self.k.w("S")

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
    "¢": Symbols.cent, "£": Symbols.pound, "₤": lambda s: s.pound((0.38, 0.55)), "¤": Symbols.currency_ring, "¥": lambda s: s.barred("Y", 0.22, 0.4, over=0.02),
    "€": lambda s: s.barred("C", 0.4, 0.6, x=0.72), "₣": lambda s: s.barred("F", 0.22, x=0.6), "₦": lambda s: s.barred("N", 0.4, 0.6, over=0.06),
    "₱": lambda s: s.barred("P", 0.66, 0.84, over=0.08), "₽": lambda s: s.barred("P", 0.22, x=0.7), "₧": Symbols.pesetas, "₺": Symbols.turkish_lira,
    "₫": lambda s: s.dong(), "№": Symbols.numero, "ℓ": lambda s: s.script_l(),
    "§": Symbols.section, "µ": Symbols.micro, "¶": Symbols.pilcrow, "©": lambda s: s.circled("C"), "®": lambda s: s.circled("R"), "™": Symbols.trademark,
    "¦": Symbols.broken_bar, "|": lambda s: s.pipe(), "‖": lambda s: s.pipe(2), "¬": Symbols.logical_not, "°": Symbols.degree, "±": Symbols.plus_minus,
    "∞": Symbols.infinity,
    "+": Symbols.plus, "−": Symbols.minus, "×": Symbols.times, "÷": Symbols.divide, "˖": lambda s: s.plus(w=0.14),
    "†": Symbols.dagger, "‡": lambda s: s.dagger(True), "‰": Symbols.permille,
    "/": _strokes("M 0 -.08 L .8 1.08"), "\\": _strokes("M 0 1.08 L .8 -.08"), "⁄": _strokes("M 0 0 L .8 1"), "∕": _strokes("M 0 0 L .8 1"),
    "<": _strokes("M .8 0 L 0 .5", "M 0 .5 L .8 1", y0=0.15, y1=0.7), ">": _strokes("M 0 0 L .8 .5", "M .8 .5 L 0 1", y0=0.15, y1=0.7),
    "=": _strokes("M 0 0 L .85 0", "M 0 1 L .85 1", y0=0.32, y1=0.54), "꞊": _strokes("M 0 0 L .55 0", "M 0 1 L .55 1", y0=0.25, y1=0.47),
    "⸗": _strokes("M 0 0 L .5 .5", "M 0 .9 L .5 1.4", y0=0.18, y1=0.42),
    "[": _strokes("M .5 1.05 L 0 1.05", "M 0 1.12 L 0 -.12", "M 0 -.05 L .5 -.05", w=0.45), "]": _strokes("M 0 1.05 L .5 1.05", "M .5 1.12 L .5 -.12", "M .5 -.05 L 0 -.05", w=0.45),
    "{": _strokes("M .55 1.08 C .1 1.08 .5 .56 0 .5", "M 0 .5 C .5 .44 .1 -.08 .55 -.08", w=0.5), "}": _strokes("M 0 1.08 C .45 1.08 .05 .56 .55 .5", "M .55 .5 C .05 .44 .45 -.08 0 -.08", w=0.5),
    "^": _strokes("M 0 0 L .4 1", "M .4 1 L .8 0", y0=0.6, y1=1.0), "~": _strokes("M 0 .2 C .15 .9 .3 .9 .45 .5 C .6 .1 .75 .1 .9 .8", y0=0.34, y1=0.54),
    "_": lambda s: (s.k.bar(0, 0.6 * s.h, s.k.b - 0.12 * s.h, s.t * 0.7), 0.6 * s.h), "#": Symbols.hash, "$": Symbols.dollar, "@": Symbols.at_sign,
    "ʾ": lambda s: s.half_ring(True), "ʿ": lambda s: s.half_ring(False),
    "ː": Symbols.length_mark, "ˑ": lambda s: s.length_mark(True), "꞉": Symbols.colon,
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
    return self.seat(k.draw(0.5 * k.Dw, ("M .0 .3 C .5 .5 1 .75 1 .9 C 1 1 .85 1.02 .7 .98 C .4 .9 .3 .5 .3 .25 C .3 .05 .5 0 .65 0 C .8 0 .95 .08 1 .2", {}), nib=k.thin))


def _tironian(self):
    k = self.k
    w = 0.62 * k.Dw
    low = -0.2 * self.h
    return self.seat(union(k.draw(w, "M 0 1 L 1 1", top=0.72 * k.H), stroke(parse(f"M {w - k.S * 0.5} {0.72 * k.H - k.T * 0.5} C {w - 0.6 * k.S} {0.4 * k.H} {0.45 * w} {0.2 * k.H} {0.3 * w} {low}"), k.nib, [1, 0.8])))


Symbols.half_ring, Symbols.pipe, Symbols.dong, Symbols.script_l, Symbols.tironian = _half_ring, _pipe, _dong, _script_l, _tironian
