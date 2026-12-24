"""Figures, signs and capitals for the two ornamented drop-cap faces.

The originals share a small vocabulary: contrasted strokes that end in a point or
a drop, a hairline rod with a bead on each end, a hairline that shadows the edge
of a stroke, spiral curls and thorns. Glyphs here are written in those terms.
Coordinates are centre lines in units of the capital height, baseline at 0.
"""

import math

from .geometry import Nib, Path, affine, ellipse, move, parse, stroke, union

HAIR = 0.0085
BEAD = 0.0115
GAP = 0.024
SIDE = 0.055
DROP = 0.125

FIGURES, CAPITALS, SIGNS = {}, {}, {}


def _into(table, chars):
    def register(fn):
        for char in chars:
            table[char] = fn
        return fn
    return register


def figure(*chars):
    return _into(FIGURES, chars)


def capital(*chars):
    return _into(CAPITALS, chars)


def sign(*chars):
    return _into(SIGNS, chars)


def through(points):
    """A smooth line of cubic segments through the points."""
    out = []
    last = len(points) - 1
    tangent = lambda i: tuple((points[min(i + 1, last)][a] - points[max(i - 1, 0)][a]) / (2 if 0 < i < last else 1) for a in (0, 1))
    for i in range(last):
        p, q, a, b = points[i], points[i + 1], tangent(i), tangent(i + 1)
        out.append((p, (p[0] + a[0] / 3, p[1] + a[1] / 3), (q[0] - b[0] / 3, q[1] - b[1] / 3), q))
    return out


def swell(values):
    """Stroke weight through the given values without the flat spots of an easing curve."""
    last = len(values) - 1
    slope = [(values[min(i + 1, last)] - values[max(i - 1, 0)]) / (2 if 0 < i < last else 1) for i in range(last + 1)]

    def weight(u):
        i = min(int(u * last), last - 1)
        t = u * last - i
        a, b, m, n = values[i], values[i + 1], slope[i], slope[i + 1]
        return max(0, (2 * t**3 - 3 * t * t + 1) * a + (t**3 - 2 * t * t + t) * m + (3 * t * t - 2 * t**3) * b + (t**3 - t * t) * n)

    return weight


def spiral(start, heading, radius, sweep, inner=0.3):
    """Arcs of shrinking radius leaving `start` in direction `heading` (degrees).

    `sweep` is the total turn; positive turns left (counter-clockwise).
    """
    steps = max(2, round(abs(sweep) / 45))
    turn_by = math.radians(sweep / steps)
    side = 1 if sweep > 0 else -1
    angle, (x, y), out = math.radians(heading), start, []
    for i in range(steps):
        r = radius * (1 - (1 - inner) * i / (steps - 1))
        cx, cy = x - side * r * math.sin(angle), y + side * r * math.cos(angle)
        after = angle + turn_by
        nx, ny = cx + side * r * math.sin(after), cy - side * r * math.cos(after)
        k = 4 / 3 * math.tan(abs(turn_by) / 4) * r
        out.append(((x, y), (x + k * math.cos(angle), y + k * math.sin(angle)), (nx - k * math.cos(after), ny - k * math.sin(after)), (nx, ny)))
        angle, x, y = after, nx, ny
    return out


def heading(segments):
    p, q = segments[-1][2], segments[-1][3]
    return math.degrees(math.atan2(q[1] - p[1], q[0] - p[0]))


def backwards(segments):
    return [tuple(reversed(s)) for s in reversed(segments)]


class Quill:
    """Collects the parts of one glyph."""

    def __init__(self, stem, height):
        self.S, self.u = stem / height, height
        self.nib = self.pen()
        self.black, self.fine = [], []

    def line(self, spec):
        """A path in cap-height units as segments in font units."""
        return [tuple((x * self.u, y * self.u) for x, y in segment) for segment in parse(spec)]

    # -- black strokes --
    def pen(self, weight=1, thin=0.2):
        return Nib(self.S * self.u * weight, self.S * self.u * thin)

    def brush(self, spec, profile=(1, 1), nib=None):
        """A contrasted stroke. Profile 0 makes a point."""
        segments = self.line(spec)
        weight = swell(profile)
        self.last = segments, nib or self.nib, weight
        self.black.append(stroke(segments, nib or self.nib, weight, pieces=6))
        return self

    def thorn(self, x, y, side, size=0.05, spread=0.1):
        """A spike on the outside of a bowl; `side` -1 points left, 1 right."""
        lean = 0.35 * self.S * side
        spec = f"M {x - lean} {y + spread} C {x} {y + 0.45 * spread} {x + 0.4 * side * size} {y + 0.1 * spread} {x + side * size} {y} C {x + 0.4 * side * size} {y - 0.1 * spread} {x} {y - 0.45 * spread} {x - lean} {y - spread}"
        self.black.append(self._closed(spec))
        return self

    def foot(self, x, y=0, reach=0.13, height=0.12, up=False, left=1, right=1):
        """A flared end for an upright, with two points."""
        s, d = self.S / 2, -1 if up else 1
        a, b = reach * left, reach * right
        spec = (f"M {x - s} {y + d * height} C {x - s} {y + d * 0.4 * height} {x - s - 0.3 * (a - s)} {y + d * 0.02} {x - a} {y - d * 0.005} "
                f"C {x - 0.4 * a} {y + d * 0.03} {x + 0.4 * b} {y + d * 0.03} {x + b} {y - d * 0.005} "
                f"C {x + s + 0.3 * (b - s)} {y + d * 0.02} {x + s} {y + d * 0.4 * height} {x + s} {y + d * height}")
        self.black.append(self._closed(spec))
        return self

    def stem(self, x, y0, y1, weight=1, waist=0.88):
        return self.brush(f"M {x} {y1} L {x} {y0}", (weight, weight * waist, weight))

    def _closed(self, spec):
        segments = self.line(spec)
        path = Path()
        pen = path.getPen()
        pen.moveTo(segments[0][0])
        for _, a, b, q in segments:
            pen.curveTo(a, b, q)
        pen.closePath()
        return path

    shape = lambda self, spec: (self.black.append(self._closed(spec)), self)[1]

    # -- hairlines --
    def hair(self, spec, end=None, start=None):
        """A hairline; `end`/`start` are (radius, sweep) of a curl growing out of that end."""
        segments = self.line(spec) if isinstance(spec, str) else spec
        if end:
            segments = segments + spiral(segments[-1][3], heading(segments), end[0] * self.u, end[1])
        if start:
            back = backwards(segments)
            segments = backwards(back + spiral(back[-1][3], heading(back), start[0] * self.u, start[1]))
        self.fine.append(stroke(segments, Nib(HAIR * self.u, HAIR * self.u, "round"), pieces=2))
        return self

    def rod(self, x, y0, y1):
        u, r = self.u, BEAD * self.u
        self.fine += [stroke(self.line(f"M {x} {y0} L {x} {y1}"), Nib(HAIR * u, HAIR * u)), ellipse(x * u, y0 * u, r), ellipse(x * u, y1 * u, r)]
        return self

    def staff(self, x, y0, y1, weight=0.026):
        """A rod heavy enough to be the upright of a sign, with a diamond on each end."""
        self.black.append(stroke(self.line(f"M {x} {y0} L {x} {y1}"), Nib(weight * self.u, weight * self.u)))
        return self.dot(x, y0, 0.045).dot(x, y1, 0.045)

    def blade(self, x0, x1, y, rise=0.0, weight=1.0):
        """A crossbar in the manner of the face: a slight wave that ends in points."""
        w = x1 - x0
        at = lambda u, v: f"{x0 + u * w} {y + (u - 0.5) * rise + v * weight}"
        return self.shape(f"M {at(0, -0.012)} C {at(0.1, 0.026)} {at(0.28, 0.034)} {at(0.5, 0.022)} C {at(0.72, 0.012)} {at(0.88, 0.014)} {at(1, 0.04)} "
                          f"C {at(0.92, -0.02)} {at(0.72, -0.034)} {at(0.5, -0.024)} C {at(0.28, -0.014)} {at(0.12, -0.03)} {at(0, -0.012)}")

    def shadow(self, side, u0=0.0, u1=1.0, gap=GAP, **curls):
        """A hairline along one edge of the last brush stroke; side 1 is its left."""
        segments, nib, weight = self.last
        total, count = len(segments), max(4, round((u1 - u0) * len(segments) * 10))
        points = []
        for i in range(count + 1):
            u = u0 + (u1 - u0) * i / count
            index = min(int(u * total), total - 1)
            t = u * total - index
            p = segments[index]
            m = 1 - t
            x, y = (m**3 * p[0][a] + 3 * m * m * t * p[1][a] + 3 * m * t * t * p[2][a] + t**3 * p[3][a] for a in (0, 1))
            dx, dy = (m * m * (p[1][a] - p[0][a]) + 2 * m * t * (p[2][a] - p[1][a]) + t * t * (p[3][a] - p[2][a]) for a in (0, 1))
            length = math.hypot(dx, dy) or 1
            dx, dy = dx / length, dy / length
            away = side * (nib.width(dx, dy) * weight(u) / 2 + gap * self.u)
            points.append((x - dy * away, y + dx * away))
        return self.hair(through(points), **curls)

    def drop(self, x, y, size=DROP):
        """The round end of a stroke."""
        self.black.append(ellipse(x * self.u, y * self.u, size / 2 * self.u))
        return self

    def dot(self, x, y, r=0.05):
        """The diamond point of the face, sides drawn in."""
        c = 0.25 * r
        self.black.append(self._closed(f"M {x} {y + r} C {x + c} {y + 0.5 * r} {x + 0.5 * r} {y + c} {x + r} {y} C {x + 0.5 * r} {y - c} {x + c} {y - 0.5 * r} {x} {y - r} C {x - c} {y - 0.5 * r} {x - 0.5 * r} {y - c} {x - r} {y} C {x - 0.5 * r} {y + c} {x - c} {y + 0.5 * r} {x} {y + r}"))
        return self

    def flag(self, x0, x1, y=0.92, lift=0.075):
        """The waving top stroke of Z: a horn on the left, rising to a point."""
        w = x1 - x0
        at = lambda u, v: f"{x0 + u * w} {y + v}"
        return self.shape(f"M {at(0.03, -0.11)} C {at(-0.03, -0.02)} {at(0, 0.05)} {at(0.07, 0.09)} C {at(0.09, 0.01)} {at(0.2, 0)} {at(0.38, 0.01)} C {at(0.6, 0.02)} {at(0.82, 0.045)} {at(1, lift)} "
                          f"C {at(0.93, -0.02)} {at(0.76, -0.08)} {at(0.54, -0.09)} C {at(0.36, -0.1)} {at(0.24, -0.05)} {at(0.14, -0.08)} C {at(0.09, -0.1)} {at(0.06, -0.1)} {at(0.03, -0.11)}")

    def wave(self, x0, x1, y=0.0, size=1.0):
        """The waving foot stroke of Z and 2, ending in a horn on the right."""
        w = x1 - x0
        at = lambda u, v: f"{x0 + u * w} {y + v * size}"
        return self.shape(f"M {at(0, 0)} C {at(-0.02, 0.1)} {at(0.11, 0.15)} {at(0.27, 0.12)} C {at(0.49, 0.08)} {at(0.65, 0.1)} {at(0.75, 0.13)} C {at(0.84, 0.16)} {at(0.87, 0.2)} {at(0.86, 0.26)} "
                          f"C {at(0.97, 0.2)} {at(1.02, 0.1)} {at(0.87, 0.04)} C {at(0.75, -0.03)} {at(0.56, 0)} {at(0.4, 0.03)} C {at(0.24, 0.06)} {at(0.11, 0.05)} {at(0, 0)}")

    def bowl(self, x, x1, y0, y1, thin=0.3):
        """A bowl on the right of an upright whose centre is x."""
        w, h = x1 - x, y1 - y0
        return self.brush(f"M {x} {y1 - 0.06 * h} C {x + 0.3 * w} {y1 + 0.02 * h} {x + 0.42 * w} {y1} {x + 0.5 * w} {y1} C {x + 0.85 * w} {y1} {x1} {y1 - 0.2 * h} {x1} {(y0 + y1) / 2} "
                          f"C {x1} {y0 + 0.2 * h} {x + 0.85 * w} {y0} {x + 0.5 * w} {y0} C {x + 0.35 * w} {y0} {x + 0.2 * w} {y0 + 0.02 * h} {x} {y0 + 0.08 * h}", (0.6, 0.9, 1.05, 0.9, 0.6))

    def transform(self, **matrix):
        for parts in (self.black, self.fine):
            parts[:] = [affine(part, **matrix) for part in parts]
        return self

    def mirror(self, width):
        return self.transform(a=-1, e=width * self.u)

    def turn(self, width, height=1):
        return self.transform(a=-1, d=-1, e=width * self.u, f=height * self.u)

    def path(self, plain=False):
        return union(*self.black) if plain else union(*self.black, *self.fine)


def draw(recipe, case, plain=False):
    """A glyph for one case of a font; `plain` leaves the hairlines out."""
    quill = Quill(case.S, case.H - case.b)
    recipe(quill)
    return move(quill.path(plain), 0, case.b)


# --- figures -----------------------------------------------------------------


@figure("0")
def _(q):
    q.brush("M .31 .985 C .13 .985 .06 .74 .06 .5 C .06 .26 .13 .015 .31 .015")
    q.shadow(1, 0.12, 0.88, start=(0.035, -330), end=(0.035, 330)).thorn(0.005, 0.5, -1)
    q.brush("M .31 .015 C .49 .015 .56 .26 .56 .5 C .56 .74 .49 .985 .31 .985").shadow(-1, 0.12, 0.9, end=(0.035, -330))
    q.rod(0.31, -0.05, 1.05)


@figure("1")
def _(q):
    q.stem(0.27, 0.05, 0.8).foot(0.27)
    q.shape("M .212 .8 C .18 .765 .12 .745 .03 .76 C .14 .81 .25 .89 .328 1.03 L .328 .78 L .212 .78 L .212 .8")
    q.rod(0.362, 0.06, 0.88).hair("M .185 .69 L .185 .25 C .185 .19 .16 .15 .12 .15", end=(0.035, -400))


def three(q, top=0.985, low=0.015):
    q.brush(f"M .15 .8 C .16 {top - 0.03} .22 {top} .31 {top} C .46 {top} .53 .89 .53 .77 C .53 .64 .42 .56 .2 .54", (0.7, 0.8, 1.0, 1.0, 0.2))
    q.shadow(-1, 0.42, 0.93, start=(0.035, 330)).drop(0.145, 0.8)
    q.brush(f"M .2 .54 C .48 .56 .57 .43 .57 .29 C .57 .12 .47 {low} .3 {low} C .16 {low} .07 .11 .1 .23", (0.2, 1.1, 1.0, 0.8, 0.9))
    q.shadow(-1, 0.1, 0.7, end=(0.05, -420)).drop(0.115, 0.24)


@figure("3")
def _(q):
    three(q)
    q.rod(0.31, -0.05, 1.05)


@figure("2")
def _(q):
    q.brush("M .115 .74 C .1 .9 .2 .985 .32 .985 C .48 .985 .55 .87 .55 .74 C .55 .5 .2 .32 .07 .04", (0.7, 0.7, 1.0, 1.05, 0.55, 0.35))
    q.shadow(-1, 0.42, 0.9, start=(0.04, 330)).drop(0.13, 0.75).wave(0.03, 0.67)
    q.rod(0.32, -0.05, 0.9)


@figure("4")
def _(q):
    q.stem(0.43, 0.05, 0.9).foot(0.43)
    q.shape("M .488 1.04 L .488 .87 L .43 .86 C .38 .7 .24 .47 .03 .285 C .02 .3 .0 .32 -.01 .33 C .19 .53 .33 .73 .372 .9 C .4 .94 .46 .98 .488 1.04")
    q.shape("M -.01 .33 C .12 .3 .24 .315 .4 .31 C .52 .305 .6 .32 .66 .4 C .66 .28 .58 .235 .48 .24 L .1 .245 C .04 .25 .0 .28 -.01 .33")
    q.rod(0.522, 0.06, 0.88).hair("M .34 .37 L .34 .5 C .34 .57 .29 .57 .28 .52", end=(0.02, 300))
    q.hair("M .34 .2 L .34 .13 C .34 .06 .29 .03 .23 .04", end=(0.035, -380))


@figure("5")
def five(q):
    q.shape("M .1 .99 C .24 .93 .42 .94 .57 1.03 C .56 .88 .47 .83 .35 .84 C .26 .85 .18 .87 .1 .87 L .1 .99")
    q.shape("M .1 .95 L .165 .9 L .15 .53 C .13 .52 .1 .49 .085 .45 L .1 .95")
    q.brush("M .115 .53 C .26 .64 .56 .64 .56 .32 C .56 .13 .46 .015 .29 .015 C .15 .015 .07 .11 .1 .23", (0.4, 1.0, 1.1, 0.8, 0.9))
    q.shadow(-1, 0.06, 0.7, end=(0.05, -420)).drop(0.115, 0.24).rod(0.31, -0.05, 0.78)


def six(q):
    q.brush("M .5 .82 C .46 .95 .4 .985 .33 .985 C .15 .985 .06 .68 .06 .36 C .06 .14 .15 .015 .31 .015", (0.7, 0.7, 1, 1.05, 1)).drop(0.485, 0.81)
    q.shadow(-1, 0.42, 0.8, start=(0.035, 330), end=(0.035, -330))
    q.brush("M .31 .015 C .48 .015 .56 .13 .56 .3 C .56 .47 .48 .58 .34 .58 C .24 .58 .16 .53 .1 .44", (1, 1.05, 0.9, 0.3))
    q.shadow(1, 0.08, 0.62, end=(0.035, 330)).rod(0.31, -0.05, 0.86)


@figure("6")
def _(q):
    six(q)


@figure("9")
def _(q):
    six(q)
    q.turn(0.62)


@figure("7")
def _(q):
    q.flag(0.0, 0.6).brush("M .565 .97 C .44 .7 .3 .5 .24 .0", (0.4, 0.95, 1.1), nib=q.pen(1, 0.6))
    q.shape("M .19 .1 C .18 .05 .15 .01 .12 -.02 C .19 .0 .26 .0 .34 -.02 C .31 .02 .305 .06 .31 .12 L .19 .1")
    q.shadow(1, 0.2, 0.86, end=(0.04, 380)).rod(0.31, 0.3, 1.05)


@figure("8")
def _(q):
    q.brush("M .3 .985 C .16 .985 .08 .9 .08 .78 C .08 .6 .54 .52 .54 .26 C .54 .11 .45 .015 .3 .015", (0.6, 1, 1.15, 1, 0.8))
    q.shadow(1, 0.42, 0.95, end=(0.035, -330))
    q.brush("M .3 .015 C .15 .015 .06 .1 .06 .25 C .06 .5 .5 .56 .5 .8 C .5 .91 .42 .985 .3 .985", (0.8, 0.9, 0.35, 0.7, 0.6))
    q.hair("M .155 .3 C .15 .2 .19 .09 .29 .08", start=(0.03, -300)).hair("M .44 .78 C .44 .87 .38 .925 .31 .915", end=(0.03, 330))
    q.rod(0.3, -0.05, 1.05)


# --- capitals ----------------------------------------------------------------


def post(q, x, y0=0.0, y1=1.0, curl=True):
    """An upright with flared ends, its rod and its curled shadow."""
    q.stem(x, y0 + 0.05, y1 - 0.05).foot(x, y0).foot(x, y1, up=True, reach=0.12, right=0.5)
    if curl:
        a, m = x - 0.085, y0 + 0.3 * (y1 - y0)
        q.hair(f"M {a} {y1 - 0.24} L {a} {m} C {a} {m - 0.06} {a - 0.03} {m - 0.09} {a - 0.07} {m - 0.09}", start=(0.03, 300), end=(0.035, -400))
    return q


@capital("Ə")
def _(q):
    q.brush("M .125 .74 C .13 .9 .22 .985 .34 .985 C .55 .985 .62 .74 .62 .5 C .62 .24 .52 .015 .34 .015 C .14 .015 .07 .2 .07 .515", (0.7, 0.8, 1.05, 1.0, 0.75))
    q.shadow(-1, 0.3, 0.42, start=(0.035, 300)).shadow(-1, 0.55, 0.92, end=(0.03, -330)).drop(0.14, 0.75).thorn(0.675, 0.5, 1)
    q.shape("M .027 .49 L .027 .515 C .03 .53 .05 .535 .08 .535 L .62 .535 L .62 .49 L .027 .49").hair("M .16 .465 L .54 .465").rod(0.34, -0.05, 1.05)


def epsilon(q):
    three(q)
    q.rod(0.31, -0.05, 1.05)


@capital("Ɜ")
def _(q):
    epsilon(q)


@capital("Ɛ")
def _(q):
    epsilon(q)
    q.mirror(0.62)


def ezh(q):
    q.flag(0.02, 0.64).shape("M .5 .93 L .635 .99 L .345 .565 C .32 .54 .26 .53 .18 .54 L .5 .93").hair("M .565 .8 L .425 .595")
    q.brush("M .27 .555 C .5 .6 .6 .46 .6 .3 C .6 .12 .49 .015 .31 .015 C .16 .015 .07 .11 .1 .23", (0.3, 1.05, 1.05, 0.8, 0.9))
    q.shadow(-1, 0.1, 0.7, end=(0.05, -420)).drop(0.115, 0.24).rod(0.33, -0.05, 1.05)


@capital("Ʒ")
def _(q):
    ezh(q)


@capital("Ƹ")
def _(q):
    ezh(q)
    q.mirror(0.66)


@capital("Ƽ")
def _(q):
    five(q)


@capital("Ȝ")
def _(q):
    q.flag(0.06, 0.56).brush("M .53 .97 C .53 .76 .44 .62 .2 .57", (0.35, 1.0, 0.2)).shadow(-1, 0.15, 0.85)
    q.brush("M .2 .57 C .5 .59 .6 .42 .6 .26 C .6 .05 .46 -.1 .1 -.13", (0.2, 1.1, 1.05, 0.0)).shadow(-1, 0.1, 0.72, end=(0.05, -420)).rod(0.3, -0.05, 1.05)


@capital("Ʃ")
def _(q):
    q.flag(0.0, 0.62).shape("M .06 .95 L .2 .92 L .455 .51 L .39 .42 L .06 .95").hair("M .29 .83 L .455 .57")
    q.shape("M .455 .51 L .13 .08 L .05 .06 L .385 .5 L .455 .51").wave(0.02, 0.68).rod(0.32, -0.05, 1.05)


@capital("Ɣ")
def _(q):
    q.brush("M .0 .82 C .1 1.04 .24 .76 .34 .56 C .42 .42 .5 .28 .5 .17 C .5 .07 .43 .015 .35 .015 C .27 .015 .2 .07 .2 .17", (0, 1.1, 0.95, 0.8, 0.8), nib=q.pen(1, 0.45))
    q.shadow(1, 0.17, 0.31, start=(0.03, 300))
    q.brush("M .2 .17 C .2 .3 .33 .43 .42 .58 C .5 .73 .52 .88 .66 .99", (0.8, 0.5, 0.0), nib=q.pen(1, 0.4)).shadow(-1, 0.6, 0.92)
    q.rod(0.35, -0.05, 1.05)


@capital("Ɤ")
def _(q):
    horns(q, 0.24)


@capital("Ȣ")
def _(q):
    horns(q, 0.29)


def horns(q, r):
    c, top = 0.33, 2 * r
    q.brush(f"M {c} {top} C {c - 0.8 * r} {top} {c - r} {1.4 * r} {c - r} {r} C {c - r} {0.4 * r} {c - 0.6 * r} .015 {c} .015 C {c + 0.6 * r} .015 {c + r} {0.4 * r} {c + r} {r} C {c + r} {1.4 * r} {c + 0.8 * r} {top} {c} {top}")
    q.shadow(1, 0.08, 0.45, end=(0.03, 330))
    q.brush(f"M {c + 0.02} {top} C .16 {top + 0.08} .1 .72 .09 .99", (0.3, 0.9, 0.0)).shadow(1, 0.2, 0.9)
    q.brush(f"M {c - 0.02} {top} C .5 {top + 0.08} .56 .72 .57 .99", (0.3, 0.9, 0.0)).shadow(-1, 0.2, 0.9).rod(c, -0.05, 0.86)


@capital("Ɩ")
def _(q):
    q.brush("M .17 .95 L .17 .26 C .17 .1 .23 .015 .34 .015 C .44 .015 .5 .08 .52 .2", (1, 0.9, 1, 0.8, 0.0)).shadow(1, 0.1, 0.8, end=(0.035, 330))
    q.foot(0.17, 1.0, up=True, reach=0.13, right=0.5).thorn(0.115, 0.5, -1).rod(0.34, -0.05, 0.6)


@capital("Ʊ")
def _(q):
    q.brush("M .24 .95 C .1 .84 .06 .66 .06 .46 C .06 .18 .16 .015 .35 .015", (0.5, 1, 1.05, 1)).shadow(1, 0.2, 0.9, end=(0.035, 330))
    q.brush("M .35 .015 C .54 .015 .64 .18 .64 .46 C .64 .66 .6 .84 .46 .95", (1, 1.05, 1, 0.5)).shadow(-1, 0.12, 0.8, end=(0.035, -330))
    q.shape("M .0 .92 C .0 .98 .03 1.02 .08 1.03 C .1 .99 .18 .98 .32 1.0 C .29 .98 .28 .95 .25 .93 C .18 .93 .1 .95 .06 .94 C .04 .935 .02 .93 0 .92")
    q.shape("M .7 .92 C .7 .98 .67 1.02 .62 1.03 C .6 .99 .52 .98 .38 1.0 C .41 .98 .42 .95 .45 .93 C .52 .93 .6 .95 .64 .94 C .66 .935 .68 .93 .7 .92").rod(0.35, -0.05, 0.84)


@capital("Ʋ")
def _(q):
    q.brush("M .14 .93 C .16 .7 .08 .5 .08 .34 C .08 .14 .17 .015 .32 .015 C .5 .015 .59 .24 .59 .52 C .59 .78 .54 .985 .43 .985 C .37 .985 .34 .94 .35 .87", (1, 1, 0.8, 1.05, 0.8, 0.7))
    q.shadow(1, 0.1, 0.42, end=(0.035, 330)).drop(0.355, 0.87).foot(0.14, 1.0, up=True, reach=0.12, right=0.5).rod(0.32, -0.05, 0.74)


def glottal(q, low=0.05, end=1):
    q.brush("M .115 .75 C .12 .9 .2 .985 .31 .985 C .47 .985 .54 .87 .54 .74 C .54 .55 .3 .5 .3 .3 L .3 " + str(low), (0.7, 0.8, 1.05, 0.9, 1, end)).shadow(-1, 0.3, 0.7, start=(0.035, 330)).drop(0.13, 0.75)


@capital("Ɂ", "ʔ")
def _(q):
    glottal(q)
    q.foot(0.3).rod(0.39, 0.06, 0.52)


@capital("ʕ")
def _(q):
    glottal(q)
    q.foot(0.3).rod(0.39, 0.06, 0.52).mirror(0.62)


@capital("ẞ")
def _(q):
    q.brush("M .16 .05 L .16 .66 C .16 .88 .24 .955 .4 .955", (1, 0.9, 1)).shadow(-1, 0.05, 0.85, end=(0.035, -330)).foot(0.16).thorn(0.105, 0.42, -1)
    q.shape("M .27 .945 C .42 .985 .6 .98 .76 1.03 C .72 .94 .62 .9 .5 .91 C .42 .915 .34 .925 .27 .945")
    q.shape("M .61 .94 L .735 .985 L .505 .575 C .48 .55 .42 .54 .34 .55 L .61 .94").hair("M .69 .8 L .575 .605")
    q.brush("M .43 .565 C .64 .61 .74 .46 .74 .3 C .74 .12 .64 .015 .49 .015 C .37 .015 .29 .1 .32 .2", (0.3, 1.05, 1.05, 0.8, 0.8)).shadow(-1, 0.1, 0.7, end=(0.04, -420)).drop(0.335, 0.21, 0.11).rod(0.5, -0.05, 1.05)


@capital("Ỽ")
def _(q):
    q.brush("M .1 .95 C .1 .5 .06 .015 .33 .015 C .5 .015 .59 .14 .59 .34 C .59 .54 .5 .64 .35 .61", (1, 1.05, 0.8, 1, 0.3)).shadow(1, 0.08, 0.6, end=(0.035, 330)).foot(0.1, 1.0, up=True, reach=0.12, right=0.5).rod(0.33, -0.05, 0.8)


@capital("Ꞷ")
def _(q):
    q.brush("M .2 .97 C .1 .86 .06 .62 .06 .42 C .06 .16 .12 .015 .24 .015 C .36 .015 .43 .14 .43 .34", (0.2, 1, 1.05, 0.9, 1)).shadow(1, 0.12, 0.6, end=(0.03, 330))
    q.brush("M .43 .34 C .43 .14 .5 .015 .62 .015 C .74 .015 .8 .16 .8 .42 C .8 .62 .76 .86 .66 .97", (1, 0.9, 1.05, 1, 0.2)).shadow(-1, 0.12, 0.88, end=(0.03, -330))
    q.shape("M .43 .74 C .41 .66 .385 .6 .372 .54 L .372 .3 L .488 .3 L .488 .54 C .475 .6 .45 .66 .43 .74").rod(0.24, -0.05, 0.84)


def script_a(q, foot=True):
    q.brush("M .52 .8 C .47 .92 .4 .985 .3 .985 C .13 .985 .06 .74 .06 .48 C .06 .22 .13 .015 .29 .015 C .4 .015 .47 .1 .52 .24", (0.3, 0.9, 1.05, 0.9, 0.3)).shadow(1, 0.2, 0.8, start=(0.035, -330), end=(0.035, 330)).thorn(0.005, 0.5, -1)
    q.stem(0.56, 0.05, 0.95).foot(0.56, 1, up=True, reach=0.1, right=1.1)
    return q.rod(0.3, -0.05, 1.05)


@capital("Ɑ")
def _(q):
    script_a(q).foot(0.56, left=0.5, reach=0.14)


@capital("Ɋ")
def _(q):
    script_a(q).brush("M .56 .1 L .56 -.02 C .56 -.16 .62 -.22 .7 -.22 C .78 -.22 .82 -.18 .84 -.1", (1, 1, 0.7, 0))


def low_bowl(q):
    post(q, 0.2)
    return q.bowl(0.2, 0.64, 0.015, 0.6).shadow(-1, 0.3, 0.8, end=(0.045, -420)).rod(0.29, -0.05, 0.86)


@capital("Ƅ")
def _(q):
    low_bowl(q).brush("M .2 .97 C .13 .985 .05 .95 .02 .82", (0.6, 0.8, 0), nib=q.pen(1, 0.6))


def topped(q):
    low_bowl(q).shape("M .15 1.0 L .4 1.0 C .5 1.0 .57 1.01 .63 1.05 C .62 .95 .56 .9 .48 .9 C .42 .9 .38 .94 .3 .94 L .15 .94 L .15 1.0")


@capital("Ƃ")
def _(q):
    topped(q)


@capital("Ƌ")
def _(q):
    topped(q)
    q.mirror(0.66)


@capital("Þ")
def _(q):
    post(q, 0.2)
    q.bowl(0.2, 0.64, 0.24, 0.78).shadow(-1, 0.3, 0.8, start=(0.03, 330), end=(0.04, -400)).rod(0.29, -0.05, 1.05)


@capital("Ƿ")
def _(q):
    post(q, 0.2)
    q.brush("M .2 .88 C .3 .985 .38 .985 .42 .985 C .56 .985 .64 .9 .64 .74 C .64 .54 .44 .38 .2 .27", (0.5, 0.9, 1.1, 0.2)).shadow(-1, 0.35, 0.92, start=(0.035, 330)).rod(0.29, -0.05, 1.05)


@capital("Ƣ")
def _(q):
    q.brush("M .3 .985 C .13 .985 .06 .74 .06 .5 C .06 .26 .13 .015 .29 .015", (1, 1, 1)).shadow(1, 0.12, 0.88, start=(0.035, -330), end=(0.035, 330)).thorn(0.005, 0.5, -1)
    q.brush("M .29 .015 C .43 .015 .5 .3 .5 .5 C .5 .76 .44 .985 .3 .985", (1, 0.95, 1))
    q.brush("M .3 .985 C .46 .985 .58 .975 .74 .93", (0.5, 0.55, 0.7)).stem(0.74, -0.14, 0.96).shadow(-1, 0.12, 0.8, end=(0.035, -330)).foot(0.74, -0.2).foot(0.74, 1, up=True, left=0.5, right=1).rod(0.29, -0.05, 1.05)


@capital("Ŋ")
def _(q):
    post(q, 0.2)
    q.brush("M .2 .8 C .28 .93 .36 .985 .45 .985 C .57 .985 .63 .9 .63 .74 L .63 .08 C .63 -.1 .57 -.2 .47 -.2 C .41 -.2 .37 -.17 .36 -.1", (0.3, 1.1, 1, 1, 0.8, 0.8))
    q.shadow(-1, 0.34, 0.75, start=(0.035, 330), end=(0.035, -330)).drop(0.365, -0.1, 0.11).rod(0.29, -0.05, 0.86)


@capital("Ƞ")
def _(q):
    post(q, 0.2)
    q.brush("M .2 .8 C .28 .93 .36 .985 .45 .985 C .57 .985 .63 .9 .63 .74 L .63 -.14", (0.3, 1, 1, 1)).shadow(-1, 0.4, 0.95, start=(0.035, 330), end=(0.035, -330)).foot(0.63, -0.2).rod(0.29, -0.05, 0.86)


# --- hooks and tails on the original letters ---------------------------------
# Each adds to a letter of the face: (x, y) is where it grows out of the letter.


def hook_over(q, x, y, reach=0.33, rise=0.24, weight=1.0, start=1.0):
    """Up out of an arm and over to the right, ending in a drop like the shoulder of M."""
    top = y + rise
    q.brush(f"M {x} {y - 0.12} L {x} {y + 0.2 * rise} C {x + 0.01} {y + 0.75 * rise} {x + 0.27 * reach} {top} {x + 0.55 * reach} {top} "
            f"C {x + 0.88 * reach} {top} {x + 1.05 * reach} {top - 0.08} {x + 0.93 * reach} {top - 0.17}", (weight * start, weight, 0.9, 0.75, 0.5), nib=q.pen(1, 0.45))
    q.drop(x + 0.89 * reach, top - 0.155, 0.1)


def hook_off(q, x, y):
    """Out of the pointed end of C or G: a small valley, then up and over."""
    q.brush(f"M {x - 0.11} {y + 0.04} C {x - 0.04} {y - 0.05} {x + 0.05} {y - 0.03} {x + 0.07} {y + 0.1} C {x + 0.09} {y + 0.22} {x + 0.13} {y + 0.28} {x + 0.2} {y + 0.28} "
            f"C {x + 0.29} {y + 0.28} {x + 0.32} {y + 0.21} {x + 0.29} {y + 0.14}", (0.2, 0.75, 0.9, 0.8, 0.5), nib=q.pen(1, 0.45))
    q.drop(x + 0.275, y + 0.15, 0.09)


def hook_left(q, x, y):
    """From a point on the shoulder of the letter to the left and down into a drop."""
    q.brush(f"M {x + 0.24} {y - 0.045} C {x + 0.12} {y + 0.01} {x + 0.02} {y + 0.02} {x - 0.08} {y + 0.02} C {x - 0.21} {y + 0.02} {x - 0.27} {y - 0.07} {x - 0.2} {y - 0.18}",
            (0, 0.75, 1, 1, 0.55), nib=q.pen(0.9, 0.4))
    q.drop(x - 0.185, y - 0.165, 0.1)


def tail(q, x, y, side=1, reach=0.33, depth=0.24, start=1.0, weight=1.0):
    """Down out of a stem and round to one side, ending in a drop."""
    at = lambda u, v: f"{x + side * u * reach} {v}"
    low = -depth
    q.brush(f"M {at(0, y)} L {at(0, 0.4 * y - 0.02)} C {at(0, 0.7 * low)} {at(0.2, low)} {at(0.52, low)} C {at(0.88, low)} {at(1.06, low + 0.08)} {at(0.92, low + 0.165)}",
            (start * weight, weight, 0.95 * weight, 0.75, 0.5), nib=q.pen(1, 0.45))
    q.drop(x + side * 0.88 * reach, low + 0.15, 0.1)


def cross(q, x):
    """The small stroke through the tail of a J."""
    q.brush(f"M {x - 0.13} {-0.02} C {x - 0.06} {0.13} {x + 0.04} {0.2} {x + 0.13} {0.15} C {x + 0.19} {0.115} {x + 0.22} {0.08} {x + 0.27} {0.1}", (0, 0.7, 0.8, 0), nib=q.pen(1, 0.5))


def close(q, x):
    """The Welsh Y: the curl of its tail runs on into the stem."""
    q.brush(f"M {x - 0.29} 0.27 C {x - 0.25} 0.37 {x - 0.16} 0.43 {x} 0.37", (0.6, 0.55, 0.3), nib=q.pen(1, 0.6))


def spur(q, x, y=0.05):
    """The drop below the foot of Ⱨ: a leaf that ends in a point."""
    q.shape(f"M {x - 0.045} {y} C {x - 0.025} {y - 0.08} {x - 0.04} {y - 0.17} {x + 0.03} {y - 0.27} C {x + 0.03} {y - 0.18} {x + 0.07} {y - 0.1} {x + 0.045} {y} "
            f"C {x + 0.02} {y + 0.02} {x - 0.02} {y + 0.02} {x - 0.045} {y}")


# --- signs -------------------------------------------------------------------


def micro(q):
    post(q, 0.2, -0.24, 1.0)
    q.brush("M .2 .24 C .22 .09 .29 .015 .39 .015 C .5 .015 .59 .1 .63 .26", (0.4, 0.9, 0.9, 0.3))
    q.stem(0.63, 0.05, 0.95).foot(0.63, left=0.5).foot(0.63, 1.0, up=True, left=1, right=0.5).rod(0.415, -0.05, 0.86)


def ringlet(q, x, y, r, h):
    q.brush(f"M {x} {y + h} C {x - 0.8 * r} {y + h} {x - r} {y + 0.5 * h} {x - r} {y} C {x - r} {y - 0.5 * h} {x - 0.8 * r} {y - h} {x} {y - h} C {x + 0.8 * r} {y - h} {x + r} {y - 0.5 * h} {x + r} {y} C {x + r} {y + 0.5 * h} {x + 0.8 * r} {y + h} {x} {y + h}", nib=q.pen(0.62, 0.17))
    return q.rod(x, y - h - 0.03, y + h + 0.03)


def percent(q, count):
    q.brush("M .72 1.02 C .56 .72 .3 .3 .14 -.02", (0.0, 0.8, 0.8, 0.0), nib=q.pen(0.6, 0.5)).shadow(1, 0.2, 0.8)
    ringlet(q, 0.17, 0.75, 0.13, 0.215)
    for i in range(count):
        ringlet(q, 0.69 + 0.36 * i, 0.235, 0.13, 0.215)


@sign("%")
def _(q):
    percent(q, 1)


@sign("‰")
def _(q):
    percent(q, 2)


@sign("&")
def _(q):
    q.brush("M .7 .04 C .5 .3 .17 .6 .17 .8 C .17 .92 .24 .985 .33 .985 C .43 .985 .48 .92 .48 .83 C .48 .67 .06 .54 .06 .26 C .06 .1 .16 .015 .3 .015 C .47 .015 .6 .18 .63 .46", (0.2, 1.05, 1.05, 0.7, 0.75, 1.05, 0.9, 0.35), nib=q.pen(1, 0.25))
    q.shape("M .52 .45 C .6 .43 .68 .45 .77 .53 C .69 .52 .61 .53 .52 .45").shape("M .56 .24 C .62 .12 .72 .02 .86 .1 C .82 -.04 .68 -.05 .58 .06 L .5 .16 L .56 .24")
    q.hair("M .15 .28 C .15 .16 .21 .08 .31 .085 C .37 .09 .42 .12 .46 .17", start=(0.04, -330)).rod(0.32, -0.05, 1.05)


@sign("(")
def _(q):
    bracket(q)


@sign(")")
def _(q):
    bracket(q)
    q.mirror(0.36)


def bracket(q):
    q.brush("M .33 1.08 C .14 .92 .08 .7 .08 .47 C .08 .24 .14 .02 .33 -.14", (0, 0.8, 1.05, 0.8, 0)).shadow(1, 0.15, 0.85, start=(0.035, -330), end=(0.035, 330)).thorn(0.025, 0.47, -1)


@sign("*")
def _(q):
    for i in range(6):
        a = math.radians(90 + 60 * i)
        c, s = math.cos(a), math.sin(a)
        at = lambda r, w: f"{0.2 + r * c - w * s} {0.79 + r * s + w * c}"
        q.shape(f"M {at(0.012, 0)} C {at(0.08, 0.01)} {at(0.12, 0.045)} {at(0.15, 0.035)} C {at(0.175, 0.025)} {at(0.18, 0.008)} {at(0.215, 0)} C {at(0.18, -0.008)} {at(0.175, -0.025)} {at(0.15, -0.035)} C {at(0.12, -0.045)} {at(0.08, -0.01)} {at(0.012, 0)}")
    q.shape("M .225 .79 C .225 .804 .214 .815 .2 .815 C .186 .815 .175 .804 .175 .79 C .175 .776 .186 .765 .2 .765 C .214 .765 .225 .776 .225 .79")


@sign("?")
def _(q):
    glottal(q, 0.17, 0)
    q.dot(0.3, 0.055, 0.065)


@sign("@")
def _(q):
    # the tail of the a runs round it
    q.brush("M .66 .34 C .665 .22 .71 .17 .78 .17 C .93 .17 1.0 .34 1.0 .5 C 1.0 .8 .8 .985 .54 .985 C .24 .985 .06 .74 .06 .43 C .06 .1 .25 -.13 .56 -.13 C .72 -.13 .84 -.08 .94 .03",
            (0.7, 0.55, 0.7, 0.6, 1.05, 0.9, 0.0), nib=q.pen(0.9, 0.2)).shadow(1, 0.52, 0.8, start=(0.035, -330), end=(0.035, 330)).thorn(0.01, 0.43, -1)
    q.brush("M .64 .64 C .59 .73 .53 .76 .47 .76 C .34 .76 .28 .62 .28 .47 C .28 .32 .34 .2 .44 .2 C .53 .2 .61 .3 .655 .45", (0.3, 0.7, 1, 0.8, 0.25), nib=q.pen(0.8, 0.2))
    q.brush("M .665 .78 L .66 .3", (0.75, 0.7)).shape("M .6 .8 C .62 .77 .62 .74 .622 .7 L .708 .7 C .708 .76 .72 .8 .77 .84 C .71 .83 .65 .82 .6 .8").rod(0.47, 0.13, 0.83)


def coil(q, count=0):
    """The section sign: two S strokes that close a ring between them."""
    def half(p):
        q.brush("M " + " C ".join(" ".join(f"{x:.4f} {y:.4f}" for x, y in map(p, group)) for group in (
            [(0.385, 0.235)], [(0.49, 0.275), (0.555, 0.33), (0.555, 0.41)], [(0.555, 0.5), (0.45, 0.525), (0.31, 0.585)], [(0.16, 0.65), (0.085, 0.71), (0.085, 0.82)], [(0.085, 0.93), (0.18, 1.0), (0.31, 1.0)], [(0.42, 1.0), (0.49, 0.95), (0.5, 0.86)])),
            (0.75, 1, 1.5, 1.05, 0.7, 0.6), nib=q.pen(0.85, 0.24))
        q.shadow(-1, 0.56, 0.8, end=(0.03, -330))
        x, y = p((0.485, 0.86))
        q.drop(x, y, 0.105)
    half(lambda p: p)
    half(lambda p: (0.615 - p[0], 0.86 - p[1]))
    q.rod(0.3075, -0.2, 1.06)


@sign("§")
def _(q):
    coil(q)


@sign("¶")
def _(q):
    q.brush("M .46 .955 C .2 .985 .07 .87 .07 .7 C .07 .53 .2 .42 .46 .44", (0.6, 1, 1.15, 1, 0.5)).shadow(1, 0.14, 0.86, start=(0.035, -330), end=(0.035, 330)).thorn(0.01, 0.7, -1)
    q.shape("M .4 .985 C .52 .975 .68 .97 .82 1.03 C .77 .95 .7 .91 .6 .91 L .4 .91 L .4 .985").rod(0.3, 0.36, 1.05)
    q.stem(0.46, -0.11, 0.95).foot(0.46, -0.16, reach=0.12, right=0.75).stem(0.66, -0.11, 0.95, 0.55).hair("M .56 .87 L .56 .0", end=(0.03, 330))
    q.shape("M .628 -.04 C .628 -.1 .61 -.14 .575 -.165 C .62 -.15 .7 -.15 .745 -.165 C .71 -.14 .692 -.1 .692 -.04 L .628 -.04")


def stirling(q, *bars):
    q.brush("M .57 .8 C .56 .93 .49 .985 .4 .985 C .27 .985 .215 .87 .22 .74 C .23 .52 .33 .38 .28 .2 C .26 .12 .19 .07 .1 .06", (0.75, 0.7, 1, 1.05, 0.9, 0.2)).drop(0.555, 0.79)
    q.shadow(1, 0.3, 0.88, start=(0.035, -330), end=(0.035, 330)).wave(0.02, 0.68)
    for y in bars:
        q.blade(0.03, 0.52, y)
    q.rod(0.42, 0.18, 1.05)


@sign("£")
def _(q):
    stirling(q, 0.46)


@sign("₤")
def _(q):
    stirling(q, 0.4, 0.54)


@sign("₺")
def _(q):
    q.brush("M .2 .95 L .2 .2 C .2 .07 .26 .015 .35 .015 C .53 .015 .62 .2 .63 .46", (1, 0.9, 1, 0.9, 0)).shadow(1, 0.1, 0.72, end=(0.035, 330)).foot(0.2, 1.0, up=True, reach=0.12, right=0.6)
    q.blade(0.0, 0.5, 0.5, 0.16).blade(0.0, 0.5, 0.65, 0.16)


def sword(q, double):
    c = 0.21
    q.shape(f"M .12 1.03 C .17 .985 .25 .985 .3 1.03 C .255 .95 .238 .85 .236 .72 " + (
        "L .236 .15 C .238 .02 .255 -.08 .3 -.16 C .25 -.115 .17 -.115 .12 -.16 C .165 -.08 .182 .02 .184 .15 L .184 .72 " if double else
        "C .236 .4 .226 .1 .21 -.17 C .194 .1 .184 .4 .184 .72 ") + "C .182 .85 .165 .95 .12 1.03")
    for y in ((0.72, 0.15) if double else (0.72,)):
        q.shape(f"M -.02 {y + 0.09} C .02 {y + 0.04} .02 {y - 0.04} -.02 {y - 0.09} C .05 {y - 0.04} .13 {y - 0.026} {c} {y - 0.026} C .29 {y - 0.026} .37 {y - 0.04} .44 {y - 0.09} "
                f"C .4 {y - 0.04} .4 {y + 0.04} .44 {y + 0.09} C .37 {y + 0.04} .29 {y + 0.026} {c} {y + 0.026} C .13 {y + 0.026} .05 {y + 0.04} -.02 {y + 0.09}").dot(c, y, 0.075)


@sign("†")
def _(q):
    sword(q, False)


@sign("‡")
def _(q):
    sword(q, True)


@sign("[")
def _(q):
    square(q)


@sign("]")
def _(q):
    square(q)
    q.mirror(0.34)


def square(q):
    q.shape("M .32 1.12 C .24 1.07 .13 1.07 .03 1.09 C .045 .8 .045 .14 .03 -.15 C .13 -.13 .24 -.13 .32 -.18 C .28 -.09 .2 -.07 .115 -.06 C .098 .2 .098 .74 .115 1.0 C .2 1.01 .28 1.03 .32 1.12")
    q.hair("M .15 .9 L .15 .04", start=(0.03, -330), end=(0.03, 330))


@sign("{")
def _(q):
    curly(q)


@sign("}")
def _(q):
    curly(q)
    q.mirror(0.38)


def curly(q):
    q.brush("M .36 1.1 C .14 1.08 .25 .84 .235 .68 C .225 .56 .15 .5 .02 .47 C .15 .44 .225 .38 .235 .26 C .25 .1 .14 -.14 .36 -.16", (0, 0.65, 0.8, 0.0, 0.8, 0.65, 0), nib=q.pen(0.85, 0.35))


@sign("#")
def _(q):
    for x in (0.2, 0.44):
        q.brush(f"M {x - 0.08} -.04 L {x + 0.1} 1.04", (0.1, 0.55, 0.55, 0.1))
    q.blade(0.0, 0.62, 0.32).blade(0.04, 0.66, 0.66)


def ringed(q):
    c, r = 0.52, 0.52
    a = 0.5523 * r
    q.brush(f"M {c} {0.5 + r} C {c - a} {0.5 + r} {c - r} {0.5 + a} {c - r} .5 C {c - r} {0.5 - a} {c - a} {0.5 - r} {c} {0.5 - r} C {c + a} {0.5 - r} {c + r} {0.5 - a} {c + r} .5 C {c + r} {0.5 + a} {c + a} {0.5 + r} {c} {0.5 + r}", nib=q.pen(0.5, 0.17))


@sign("©")
def _(q):
    ringed(q)
    q.brush("M .69 .63 C .67 .72 .62 .76 .55 .76 C .4 .76 .33 .63 .33 .5 C .33 .37 .4 .24 .55 .24 C .64 .24 .7 .29 .74 .38", (0.5, 0.9, 1.1, 0.9, 0.1), nib=q.pen(0.75, 0.2)).drop(0.685, 0.64, 0.085)


@sign("®")
def _(q):
    ringed(q)
    q.brush("M .42 .72 L .42 .28", (0.75, 0.7))
    for y, v in ((0.24, 1), (0.76, -1)):
        q.shape(f"M .385 {y + v * 0.09} C .385 {y + v * 0.04} .36 {y + v * 0.01} .32 {y} C .38 {y + v * 0.015} .46 {y + v * 0.015} .52 {y} C .48 {y + v * 0.01} .455 {y + v * 0.04} .455 {y + v * 0.09} L .385 {y + v * 0.09}")
    q.brush("M .42 .73 C .48 .76 .52 .765 .56 .76 C .64 .755 .69 .7 .69 .63 C .69 .55 .62 .5 .5 .5 L .43 .5", (0.4, 0.7, 1.05, 0.7, 0.5), nib=q.pen(0.75, 0.2))
    q.brush("M .53 .5 C .64 .46 .62 .27 .76 .235", (0.3, 1.1, 0.0), nib=q.pen(0.75, 0.5))


@sign("™")
def _(q):
    pen = q.pen(0.62, 0.3)
    foot = lambda x, y, r=0.05: q.shape(f"M {x - r} {y} C {x - 0.4 * r} {y + 0.012} {x + 0.4 * r} {y + 0.012} {x + r} {y} L {x + r} {y + 0.022} C {x + 0.7 * r} {y + 0.03} {x + 0.03} {y + 0.035} {x + 0.024} {y + 0.06} L {x - 0.024} {y + 0.06} C {x - 0.03} {y + 0.035} {x - 0.7 * r} {y + 0.03} {x - r} {y + 0.022} L {x - r} {y}")
    # T
    q.brush("M .2 .97 L .2 .59", (1, 0.9), nib=pen)
    q.shape("M .0 .87 C .01 .93 .02 .97 .045 1.0 C .1 .985 .3 .985 .355 1.0 C .38 .97 .39 .93 .4 .87 C .375 .925 .35 .95 .3 .955 L .1 .955 C .05 .95 .025 .925 .0 .87")
    foot(0.2, 0.555, 0.075)
    # M
    q.shape("M .47 1 L .578 1 L .715 .66 L .845 1 L .945 1 L .945 .985 C .915 .985 .9 .975 .899 .95 L .915 .6 L .853 .6 L .838 .905 L .71 .565 L .69 .565 L .548 .915 L .543 .6 L .515 .6 L .53 .95 C .53 .975 .51 .985 .47 .985 L .47 1")
    foot(0.53, 0.555)
    foot(0.885, 0.555, 0.065)


@sign("•")
def _(q):
    q.dot(0.17, 0.46, 0.17)


@sign("¤")
def _(q):
    q.brush("M .32 .68 C .2 .68 .12 .6 .12 .48 C .12 .36 .2 .28 .32 .28 C .44 .28 .52 .36 .52 .48 C .52 .6 .44 .68 .32 .68", nib=q.pen(0.55, 0.25))
    for a, b in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        at = lambda r, w: f"{0.32 + a * (r - w) * 0.7071:.4f} {0.48 + b * (r + w) * 0.7071:.4f}"
        q.shape(f"M {at(0.19, 0.035)} C {at(0.25, 0.02)} {at(0.3, 0.015)} {at(0.37, 0)} C {at(0.3, -0.015)} {at(0.25, -0.02)} {at(0.19, -0.035)} L {at(0.19, 0.035)}")
