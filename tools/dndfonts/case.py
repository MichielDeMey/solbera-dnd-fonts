"""One letter case of one font: its base letters, measurements and drawing style."""

import math

from .geometry import (
    Nib, Path, affine, center, clip, move, parse, polygon, rect, spans, stroke, union,
)

BALL = {"serif": 1.25, "ornate": 1.1}


class Case:
    """`kind` is "cap" (capitals), "sc" (small capitals) or "lc" (true lowercase)."""

    def __init__(self, source, kind):
        self.source, self.kind = source, kind
        self.style = source.config.style
        reference = self.g("H") if kind != "lc" else self.g("x")
        self.b, self.H = reference.bounds[1], reference.bounds[3]
        if self.style == "ornate" and kind != "lc":
            self.b = 0
        self.asc = self.g("l").bounds[3] if kind == "lc" else self.H
        self.desc = self.g("p").bounds[1] if kind == "lc" else -0.27 * self.H
        self.S, self.T = source.config.weights.get(kind) or self._measure()
        self.O = self.g("O")
        self.Ow = self.O.bounds[2] - self.O.bounds[0]
        # width unit for drawn letters: a heavy condensed face needs room for counters
        self.Dw = max(self.Ow, 3.3 * self.S) if self.style == "wedge" else self.Ow
        self.sb = max(self.O.bounds[0], (0.02 if self.style == "wedge" else 0.04) * self.H)
        cap = "round" if self.style == "ink" else "butt"
        self.nib = Nib(self.S, self.T, cap)
        self.thin = Nib(max(self.T, 0.45 * self.S), self.T, cap)
        self.bar_t = {"serif": self.T, "wedge": 0.8 * self.T, "ornate": max(self.T, 0.42 * self.S)}.get(self.style, 0.9 * self.T)
        self.ball = min(self.S * BALL[self.style], (0.2 if not source.config.bold else 0.3 if kind == "lc" else 0.23) * self.H) if self.style in BALL else 0
        if self.style == "ornate" and kind != "lc":
            self.ball = 0.75 * self.S

    # -- donors --
    def name(self, letter):
        """Glyph character for a basic letter: capitals for "cap", lowercase slots otherwise."""
        return letter.upper() if self.kind == "cap" else letter.lower()

    def g(self, letter):
        return self.source.path(self.name(letter))

    def w(self, letter):
        return self.source.advance(self.name(letter))

    def _measure(self):
        height = self.H - self.b
        if self.kind == "lc":
            stem = spans(self.g("l"), 0.4 * self.H)[0]
            glyph = self.g("e")
            rows = spans(glyph, center(glyph)[0], 0)
            return stem[1] - stem[0], min(b - a for a, b in rows)
        glyph = self.g("H")
        stem = spans(glyph, self.b + 0.3 * height)[0]
        bar = spans(glyph, center(glyph)[0], 0)[0]
        glyph = self.g("E")
        rows = [b - a for a, b in spans(glyph, center(glyph)[0], 0)]
        thin = bar[1] - bar[0]
        thin = min([thin, *rows]) if len(rows) == 3 else 0.72 * thin
        return stem[1] - stem[0], thin

    def stem(self, path, y=0.3, side=0, limit=1.9):
        """Left and right edge of the first (side 0) or last (side -1) upright at height y."""
        found = [s for s in spans(path, self.b + y * (self.H - self.b)) if s[1] - s[0] > 0.3 * self.S]
        if not found:
            return path.bounds[0], path.bounds[0] + self.S
        x0, x1 = found[side]
        if x1 - x0 > limit * self.S:
            x0, x1 = (x0, x0 + self.S) if side == 0 else (x1 - self.S, x1)
        return x0, x1

    # -- drawing --
    def y(self, v):
        return self.b + v * (self.H - self.b)

    def draw(self, width, *strokes, bottom=None, top=None, nib=None):
        """Draw strokes given in a unit box; the box is the ink box, not the centre line."""
        nib = nib or self.nib
        bottom = self.b if bottom is None else bottom
        top = self.H if top is None else top
        s, t = nib.thick, nib.thin
        fx = lambda u: s / 2 + u * (width - s)
        fy = lambda v: bottom + t / 2 + v * (top - bottom - t)
        out = []
        for item in strokes:
            spec, options = (item, {}) if isinstance(item, str) else item
            options = dict(options)
            clip_box = options.pop("clip", False)
            segments = [tuple((fx(x), fy(y)) for x, y in seg) for seg in parse(spec)]
            shape = stroke(segments, options.pop("nib", nib), **options)
            out.append(clip(shape, y0=bottom, y1=top) if clip_box else shape)
        return union(*out)

    def bar(self, x0, x1, y, thickness=None):
        t = thickness or self.bar_t
        if self.style == "ornate" and self.kind != "lc":
            return self.blade(x0, y, x1, y, t)
        if self.style == "ink":
            return stroke(parse(f"M {x0} {y - t * 0.08} C {x0 + (x1 - x0) / 3} {y + t * 0.12} {x1 - (x1 - x0) / 3} {y - t * 0.1} {x1} {y + t * 0.08}"), Nib(t, t, "round"))
        return rect(x0, y - t / 2, x1, y + t / 2)

    def blade(self, x0, y0, x1, y1, t):
        """A stroke in the manner of the drop caps: a slight wave that ends in points."""
        dx, dy = x1 - x0, y1 - y0
        n = math.hypot(dx, dy)
        at = lambda u, v: f"{x0 + u * dx - v * t * dy / n} {y0 + u * dy + v * t * dx / n}"
        spec = (f"M {at(0, -0.25)} C {at(0.1, 0.5)} {at(0.28, 0.65)} {at(0.5, 0.5)} C {at(0.72, 0.35)} {at(0.88, 0.3)} {at(1, 0.6)} "
                f"C {at(0.92, -0.35)} {at(0.72, -0.65)} {at(0.5, -0.5)} C {at(0.28, -0.35)} {at(0.12, -0.6)} {at(0, -0.25)}")
        path = Path()
        pen = path.getPen()
        segments = parse(spec)
        pen.moveTo(segments[0][0])
        for _, a, b, q in segments:
            pen.curveTo(a, b, q)
        pen.closePath()
        return union(path)

    def slash(self, x0, y0, x1, y1, thickness=None):
        t = thickness or max(self.bar_t, 0.5 * self.S if self.style != "wedge" else 0)
        if self.style == "ornate" and self.kind != "lc":
            return self.blade(x0, y0, x1, y1, t)
        return stroke(parse(f"M {x0} {y0} L {x1} {y1}"), Nib(t, t, self.nib.cap))

    def serif(self, x, y, up=False, reach=1.25):
        """A foot (or, with `up`, a head) serif centred on x, in the manner of the face."""
        s, sign = self.S, -1 if up else 1
        if self.style == "wedge" or self.style == "serif" and (self.kind != "lc" or not up):
            # the end of a real stem: brackets and all
            donor, reach = self.g("I" if self.kind != "lc" else "l"), (0.1 if self.style == "wedge" else 0.2) * (self.H - self.b)
            end = clip(donor, y0=self.H - reach) if up else clip(donor, y1=self.b + reach)
            # its stem as wide as ours where it was cut off
            cut = spans(donor, self.H - reach if up else self.b + reach)[0]
            c, f = (cut[0] + cut[1]) / 2, self.S / (cut[1] - cut[0])
            return affine(end, f, 0, 0, 1, x - c * f, y - (donor.bounds[3] if up else donor.bounds[1]))
        if self.style in ("serif", "ornate"):
            t = max(self.T * 0.75, 0.012 * self.H)
            r = reach * s if self.style == "serif" else 0.9 * s
            j = 1.6 * t
            pts = [(x - r, 0), (x + r, 0), (x + r, t), (x + s / 2 + j, t * 1.25), (x + s / 2, t + j), (x - s / 2, t + j), (x - s / 2 - j, t * 1.25), (x - r, t)]
        else:
            return None
        return union(polygon([(px, y + sign * py) for px, py in pts]))

    def post(self, x, y0, y1, foot=False, head=False):
        """An upright of stem weight centred on x."""
        if self.style == "ink":
            r = self.S / 2
            return stroke(parse(f"M {x} {y1 - r} C {x + r * 0.15} {y1 - (y1 - y0) / 3} {x - r * 0.15} {y0 + (y1 - y0) / 3} {x} {y0 + r}"), self.nib)
        return union(
            rect(x - self.S / 2, y0, x + self.S / 2, y1),
            self.serif(x, y0) if foot else None,
            self.serif(x, y1, up=True) if head else None,
        )

    def seat(self, path, left=None, right=None):
        """Give a shape side bearings: returns (path, advance)."""
        left = self.sb if left is None else left
        right = left if right is None else right
        x0, _, x1, _ = path.bounds
        return move(path, left - x0), left + x1 - x0 + right
