"""Recipes for the letters that are not simply a base letter plus an accent.

Each recipe takes a `Case` and returns (outline, advance). `CAPS` covers capitals
and small capitals, `LOWER` true lowercase. Shapes are derived from the face's own
letters wherever a donor exists; the rest is drawn with the face's stem weights.
"""

import math

from . import ornate
from .geometry import (
    Nib, affine, center, clip, combine, contours, ellipse, fit, ink_band, intersect, mirror, move, outline, parse, polygon,
    rect, scale, spans, stroke, subtract, turn, union,
)

CAPS, LOWER = {}, {}
ORNATE_REDONE = {}  # capitals that the drop-cap faces need a recipe of their own for


def ornate_added(k, form):
    """Hooked, tailed and descending capitals of the drop-cap faces."""
    u = k.H - k.b
    at = lambda letter, y, side=0: sum(k.stem(k.g(letter), y, side)) / 2 / u
    weight = lambda letter, y, side=0: (lambda s: (s[1] - s[0]) / k.S)(k.stem(k.g(letter), y, side))
    span = lambda letter, part: (k.g(letter).bounds[0] + part * (k.g(letter).bounds[2] - k.g(letter).bounds[0])) / u
    # underside of the lowest black stroke at x
    under = lambda letter, x: (next(a for a, b in spans(k.g(letter), x * u, 0) if b - a > 0.02 * u) - k.b) / u
    letter, recipe = {
        "Ƴ": ("Y", lambda q: ornate.hook_over(q, at("Y", 0.6, -1), 0.84, weight=weight("Y", 0.6, -1))),
        "Ⱳ": ("W", lambda q: ornate.hook_over(q, at("W", 0.6, -1), 0.84, weight=weight("W", 0.6, -1))),
        "Ƙ": ("K", lambda q: ornate.hook_over(q, at("K", 0.62, -1), 0.7, 0.36, 0.2, start=0.4)),
        "Ɓ": ("B", lambda q: ornate.hook_left(q, at("B", 0.75), 0.97)),
        "Ƥ": ("P", lambda q: ornate.hook_left(q, at("P", 0.75), 0.97)),
        "Ɗ": ("D", lambda q: ornate.hook_left(q, at("D", 0.6), 0.97)),
        "Ƭ": ("T", lambda q: ornate.hook_left(q, span("T", 0.3), 1.0)),
        "\uA7AA": ("H", lambda q: ornate.hook_left(q, span("H", 0.12), 1.02)),
        "\uA7B2": ("J", lambda q: ornate.cross(q, at("J", 0.4, -1))),
        "Ỿ": ("Y", lambda q: ornate.close(q, at("Y", 0.6, -1))),
        "Ɽ": ("R", lambda q: ornate.tail(q, at("R", 0.24, -1), 0.24, weight=weight("R", 0.24, -1))),
        "Ʈ": ("T", lambda q: ornate.tail(q, span("T", 0.5), under("T", span("T", 0.5)) + 0.04, start=0.5)),
        "Ɲ": ("N", lambda q: ornate.tail(q, at("N", 0.4), 0.36, side=-1, weight=weight("N", 0.4))),
        "Ƒ": ("F", lambda q: ornate.tail(q, at("F", 0.35), 0.35, side=-1, weight=weight("F", 0.35))),
    }[form]
    path = k.g(letter)
    if form in "ƳⱲ":
        # the hook takes the place of the horn
        path = subtract(path, rect(k.stem(path, 0.6, -1)[1], k.y(0.86 if letter == "Y" else 0.8), 1e4, 1e4))
    return widen(k, union(path, ornate.draw(recipe, k)), k.w(letter))


ORNATE_ADDED = "\uA7B2ỾƳⱲƘƁƤƊƬ\uA7AAⱤƮƝƑ"


def ornate_hooked(k, letter):
    """Ƈ Ɠ: the upper end is taken off, and the stroke runs on through a valley into a hook."""
    path, u = k.g(letter), k.H - k.b
    x = path.bounds[2] - 0.155 * u if letter.upper() == "C" else spans(path, k.y(0.9))[-1][1] - 0.11 * u
    shadow = [c for c in contours(path) if letter.upper() == "C" and c.bounds[1] > k.y(0.72)]
    body = combine(*(c for c in contours(path) if c.bounds not in [s.bounds for s in shadow]))
    middle = lambda x: next(((a + b) / 2, b - a) for a, b in spans(body, x, 0) if a > k.y(0.6))
    (y, t), (before, _) = middle(x), middle(x - 0.03 * u)
    slope = (y - before) / (0.03 * u)
    if k.kind == "lc":
        slope, u = 0.5 * slope, 1.02 * k.asc  # the hook reaches the ascenders
    body = subtract(body, rect(x, k.y(0.6), 1e4, 1e4))
    at = lambda dx, dy: f"{x + dx * u} {y + dy * u}"
    dip = -0.018 if letter.upper() == "C" else -0.045
    pen = Nib(0.092 * u, 0.055 * u)
    first = t / (math.hypot(pen.thick * slope, pen.thin))
    spec = (f"M {at(-0.015, -0.015 * slope)} C {at(0.05, 0.05 * slope)} {at(0.075, dip)} {at(0.105, dip)} C {at(0.2, dip)} {at(0.15, 0.27)} {at(0.29, 0.27)}"
            f" C {at(0.4, 0.27)} {at(0.42, 0.18)} {at(0.375, 0.115)}")
    hook = stroke(parse(spec), pen, [first, 1, 1, 0.65], pieces=6)
    drop = ellipse(x + 0.355 * u, y + 0.125 * u, 0.047 * u)
    return widen(k, union(body, *(clip(s, x1=x - 0.015 * u) for s in shadow), hook, drop), k.w(letter))


def ornate_leaf(k, letter):
    """Ⱨ Ⱪ: the right stem runs on below the line and ends in a point, its hairline beside it."""
    path, u = k.g(letter), k.H - k.b
    left = min(contours(path), key=lambda c: c.bounds[0])
    cut = left.bounds[1] + (0.16 if letter == "H" else 0.23) * u
    (h0, h1), (x0, x1) = spans(path, cut + 1)[-2:]
    lean_in = (spans(path, cut + 0.012 * u)[-1][1] - x1) / (0.012 * u - 1)  # of the right edge
    path = without_dust(k, subtract(path, rect((h0 + h1) / 2 - 0.05 * u, -1e4, 1e4, cut)))
    low, lean = k.b - 0.25 * u, (0.075 if letter == "H" else 0.13) * u
    tip, drop = (x0 + x1) / 2 + lean, cut - low
    waist = min(x1, x0 + 0.078 * u)
    leaf = outline(parse(f"M {x0} {cut + 1} C {x0 + 0.02 * u} {cut - 0.4 * drop} {tip - 0.075 * u} {low + 0.3 * drop} {tip} {low}"
                         f" C {tip - 0.005 * u} {low + 0.3 * drop} {waist + 0.25 * lean} {cut - 0.5 * drop} {waist + 0.002 * u} {cut - 0.08 * u}"
                         f" C {waist - 0.004 * u} {cut - 0.045 * u} {max(waist, x1 - 0.025 * u * lean_in)} {cut - 0.025 * u} {x1} {cut + 1} L {x0} {cut + 1}"))
    x, gap = (h0 + h1) / 2, x0 - (h0 + h1) / 2
    hair = stroke(parse(f"M {x} {cut + 1} C {x + 0.018 * u} {cut - 0.38 * drop} {tip - 0.095 * u - gap} {low + 0.4 * drop} {tip - 0.02 * u - gap} {low + 0.12 * drop}"), Nib(h1 - h0, h1 - h0))
    return widen(k, union(path, leaf, hair), k.w(letter))


def without_dust(k, path):
    return combine(*(c for c in contours(path) if abs(c.area) > 2e-4 * k.H * k.H))


def ornate_end(k, letter):
    """The outer side of the curl that ends Z and N: its right edge, and at what height that is."""
    path, u = k.g(letter), k.H - k.b
    right = path.bounds[2]
    level = [y / 100 for y in range(0, 30) if (spans(path, k.y(y / 100)) or [(0, 0)])[-1][1] > right - 0.002 * u]
    return right, k.y(sum(level) / len(level))


def ornate_drop(k, letter):
    """Ⱬ Ꞑ: a leaf that leaves the curl on the outside and goes straight down."""
    path, u = k.g(letter), k.H - k.b
    x, y = ornate_end(k, letter)
    low = k.b - 0.25 * u
    left, _ = spans(path, y)[-1]
    c, a = (left + x) / 2, x - 0.1 * u  # within the stroke, on the right and at the bottom
    foot = sum(spans(path, a, 0)[0]) / 2
    leaf = outline(parse(f"M {x} {y} C {x} {y - 0.14 * u} {x - 0.012 * u} {low + 0.13 * u} {x + 0.012 * u} {low}"
                         f" C {x - 0.05 * u} {low + 0.08 * u} {x - 0.088 * u} {low + 0.16 * u} {a} {foot} C {a + 0.55 * (c - a)} {foot} {c} {y - 0.55 * (y - foot)} {c} {y} L {x} {y}"))
    return widen(k, union(path, leaf), k.w(letter))


for _char, _letter, _recipe in (("Ƈ", "C", ornate_hooked), ("Ɠ", "G", ornate_hooked), ("Ⱨ", "H", ornate_leaf), ("Ⱪ", "K", ornate_leaf),
                                ("Ⱬ", "Z", ornate_drop), ("\uA790", "N", ornate_drop)):
    ORNATE_REDONE[_char] = lambda k, letter=_letter, recipe=_recipe: recipe(k, letter)


def caps(*chars):
    def register(fn):
        for char in chars:
            CAPS[char] = fn
        return fn
    return register


def lower(*chars):
    def register(fn):
        for char in chars:
            LOWER[char] = fn
        return fn
    return register


# --- strokes through letters -------------------------------------------------


def crossbar(k, letter, v, side=0, left=0.42, right=0.55, path=None, height=None):
    """A short bar through one upright. `left`/`right` are overhangs in stems."""
    path = path if path is not None else k.g(letter)
    y = k.y(v) if height is None else height
    x0, x1 = k.stem(path, v if height is None else 0.4, side)
    reach = max(k.S, 0.13 * (k.H - k.b))
    if k.style == "ornate" and k.kind != "lc":
        # The left edge is all ornament: span it and stop in the counter
        band = ink_band(path, y - 2 * k.bar_t, y + 2 * k.bar_t)
        x0, x1 = band[0], band[0] + 0.45 * (band[1] - band[0])
        return union(path, k.bar(x0 - 0.05 * k.H, max(x1, x0 + 0.3 * k.H), y))
    return union(path, k.bar(x0 - left * 1.5 * reach, x1 + right * 1.5 * reach, y))


def widen(k, path, advance, right=None):
    """Shift and widen so new ink on either side keeps a sliver of side bearing."""
    x0, _, x1, _ = path.bounds
    margin = 0.25 * k.sb
    right = margin if right is None else right
    dx = max(0, margin - x0) if x0 < -0.06 * k.H else 0
    return move(path, dx), max(advance + dx, x1 + dx + right if x1 > advance + 0.03 * k.H else 0)


def barred(k, letter, v, **kw):
    return widen(k, crossbar(k, letter, v, **kw), k.w(letter))


def through(k, letter, v, over=0.09, path=None, height=None, count=1):
    """A bar across the whole letter."""
    path = path if path is not None else k.g(letter)
    y = k.y(v) if height is None else height
    band = ink_band(path, y - k.bar_t, y + k.bar_t) or (path.bounds[0], path.bounds[2])
    o = over * (k.H - k.b)
    bars = [k.bar(band[0] - o, band[1] + o, y + (i - (count - 1) / 2) * 2.3 * k.bar_t) for i in range(count)]
    return widen(k, union(path, *bars), k.w(letter))


def slashed(k, letter, path=None, over=0.07, bottom=None, top=None, inset=0.12, thickness=None):
    """A diagonal through the whole letter, lower left to upper right."""
    path = path if path is not None else k.g(letter)
    x0, y0, x1, y1 = path.bounds
    if k.style == "ornate":
        x0, x1 = x0 + 0.12 * (x1 - x0), x1 - 0.12 * (x1 - x0)
    y0 = max(y0, k.b) if bottom is None else bottom
    y1 = min(y1, k.asc) if top is None else top
    o, w = over * (k.H - k.b), x1 - x0
    return widen(k, union(path, k.slash(x0 + inset * w - o * 0.4, y0 - o, x1 - inset * w + o * 0.4, y1 + o, thickness)), k.w(letter))


def slim(k):
    """A slash for a letter it runs alongside of: in a Bold a full one would fill it up."""
    return min(max(k.bar_t, 0.5 * k.S if k.style != "wedge" else 0), 0.092 * (k.H - k.b))


def oblique(k, letter, v=0.5):
    """The Latvian stroke: a gentle slope through the middle, past the letter on both sides.

    Any steeper and it would close the openings of S, which then reads as 8.
    """
    path = k.g(letter)
    h, y = k.H - k.b, k.y(v)
    band = ink_band(path, y - 0.16 * h, y + 0.16 * h)
    if k.style == "ornate" and k.kind != "lc":
        w = band[1] - band[0]
        band = band[0] + 0.08 * w, band[1] - 0.08 * w
    o, rise = 0.11 * h, 0.13 * h
    return widen(k, union(path, k.slash(band[0] - o, y - rise, band[1] + o, y + rise)), k.w(letter))


def tilde_through(k, path, x, y, width):
    t = k.source.small_marks if k.kind != "cap" else k.source.cap_marks
    mark = t[0x334]
    return union(path, move(scale(mark, width / (mark.bounds[2] - mark.bounds[0]), 1), x, y))


@caps("Đ", "Ð", "Ɖ")
def _(k):
    return barred(k, "D", 0.5)


@caps("Ħ")
def _(k):
    return through(k, "H", 0.86 if k.style == "ink" else 0.76, over=0.07)


@caps("Ł")
def _(k):
    path = k.g("L")
    x0, x1 = k.stem(path, 0.5)
    h, r = k.H - k.b, max(0.9 * k.S, 0.16 * (k.H - k.b))
    return widen(k, union(path, k.slash(x0 - r, k.y(0.5) - 0.13 * h, x1 + 1.15 * r, k.y(0.5) + 0.15 * h)), k.w("L"))


@caps("Ø")
def _(k):
    return slashed(k, "O", inset=0.1)


@caps("Ŧ")
def _(k):
    if k.style == "ornate":
        # the thorn on the stem is the left half of the bar
        path, u = k.g("T"), k.H - k.b
        stem = lambda v: next(s for s in spans(path, k.y(v)) if s[1] - s[0] > 0.02 * u and s[0] > path.bounds[0] + 0.15 * u)
        v = min((v / 100 for v in range(40, 56)), key=lambda v: stem(v)[0])
        x0, x1 = stem(v)
        x0, x1 = x0 - 0.03 * u, x1 + (x1 - x0) + 0.09 * u
        return widen(k, union(path, k.blade(x0, k.y(v), x1, k.y(v), 1.15 * k.bar_t)), k.w("T"))
    return barred(k, "T", 0.48, left=0.75, right=0.75)


@caps("Ƀ")
def _(k):
    return barred(k, "B", 0.27, right=0.3)


@caps("Ɨ")
def _(k):
    return barred(k, "I", 0.5, left=0.75, right=0.75)


@caps("Ʉ")
def _(k):
    return through(k, "U", 0.5)


@caps("Ɍ")
def _(k):
    return barred(k, "R", 0.27, right=0.45)


@caps("Ɏ")
def _(k):
    return through(k, "Y", 0.3, over=0.16)


@caps("Ɇ")
def _(k):
    return slashed(k, "E", inset=0 if k.style == "wedge" else 0.12, thickness=slim(k))


@caps("Ɉ")
def _(k):
    return barred(k, "J", 0.5, side=-1, left=0.75, right=0.6)


@caps("Ⱥ")
def _(k):
    return slashed(k, "A", inset=-0.14 if k.style == "wedge" else 0.02 if k.style != "ornate" else 0.12, thickness=slim(k))


@caps("Ȼ")
def _(k):
    return slashed(k, "C", inset=0 if k.style == "wedge" else 0.12, thickness=slim(k))


@caps("Ⱦ")
def _(k):
    return slashed(k, "T", inset=-0.04 if k.style == "wedge" else 0.16 if k.style != "ornate" else 0.2, thickness=slim(k))


@caps("Ƚ")
def _(k):
    return barred(k, "L", 0.5, left=0.6, right=0.75)


@caps("Ⱡ")
def _(k):
    path = k.g("L")
    x0, x1 = k.stem(path, 0.5)
    r = 0.2 * (k.H - k.b)
    d = max(1.05 * k.bar_t, 0.07 * (k.H - k.b))
    return widen(k, union(path, *(k.bar(x0 - r * 0.8, x1 + r, k.y(0.52) + s * d) for s in (-1, 1))), k.w("L"))


@caps("Ɫ")
def _(k):
    path = k.g("L")
    x0, x1 = k.stem(path, 0.5)
    return widen(k, tilde_through(k, path, (x0 + x1) / 2, k.y(0.5), (x1 - x0) + 0.38 * (k.H - k.b)), k.w("L"))


@caps("Ᵽ")
def _(k):
    return barred(k, "P", 0.68, right=0.35)


@caps("Ǥ")
def _(k):
    path = k.g("G")
    x0, x1 = k.stem(path, 0.27, -1)
    r = 0.13 * (k.H - k.b)
    return widen(k, union(path, k.bar(x0 - 1.1 * r, x1 + 1.1 * r, k.y(0.24))), k.w("G"))


@caps("Ɵ", "Θ")
def _(k):
    path = k.g("O")
    x0, _, x1, _ = path.bounds
    i = 0.3 * k.S
    if k.style == "ornate":
        i = 0.14 * (x1 - x0)
    return union(path, rect(x0 + i, k.y(0.5) - k.bar_t / 2, x1 - i, k.y(0.5) + k.bar_t / 2)), k.w("O")


@caps("Ƶ")
def _(k):
    path = k.g("Z")
    x0, _, x1, _ = path.bounds
    c, w = (x0 + x1) / 2, (x1 - x0) * 0.33
    return union(path, k.bar(c - w, c + w, k.y(0.5))), k.w("Z")


for _char, _letter in zip("ꞠꞢꞤꞦꞨ", "GKNRS"):
    CAPS[_char] = lambda k, letter=_letter: oblique(k, letter)

CAPS["Ꟍ"] = lambda k: slashed(k, "S", inset=0.02)
CAPS["Ꞹ"] = lambda k: slashed(k, "U", inset=0.05)


@caps("Ꟈ")
def _(k):
    return barred(k, "D", 0.5, left=-0.7, right=0.9)


# --- tails, hooks and other added parts ----------------------------------------


def strip_foot(k, path, x0, x1, cut, reach=None):
    """Remove serif and stem below `cut` around an upright, ready for a new tail."""
    r = reach or {"serif": 1.5, "wedge": 0.8}.get(k.style, 0.12) * k.S
    rest = subtract(path, rect(x0 - r, -1e4, x1 + r, cut))
    # serif tips that stuck out past the cut
    return combine(*(c for c in contours(rest) if abs(c.area) > 0.004 * k.H**2))


def without_foot(k, path, x0, x1, start):
    """Take the foot off an upright for a tail, and tell from how high the tail has to run."""
    if k.style == "serif":
        # up to where the bracket starts
        return strip_foot(k, path, x0, x1, k.y(0.298), reach=0.2 * (k.H - k.b)), max(start, 0.3)
    if k.style == "wedge":
        return strip_foot(k, path, x0, x1, k.y(0.1)), start
    if k.style == "ink":
        return subtract(path, rect(x0 - 0.6 * k.S, -1e4, x1 + 0.6 * k.S, k.y(0.215))), start
    if k.style == "sans":
        return subtract(path, rect(x0 - 0.15 * k.S, -1e4, x1 + 0.15 * k.S, k.y(0.12))), start
    return path, start


def without_specks(k, path):
    """Drop the crumbs that a cut leaves behind."""
    return combine(*(c for c in contours(path) if abs(c.area) > 0.004 * k.H * k.H))


def tail(k, x0, x1, start, depth, reach, side=-1, nib=None, top=None):
    """A stem of width x0..x1 leaving `start` downwards and curling to one side.

    `top` is where the stem is at `start`, if it is not straight.
    """
    c, w = (x0 + x1) / 2, x1 - x0
    h = k.H - k.b
    if k.style in ("ink", "ornate"):
        nib = nib or k.nib
        pen = Nib(max(w, 0.45 * k.S), max(k.T, 0.3 * k.S), nib.cap)
        # a heavy stem needs more room to turn
        r = max(reach, 0.3 * h, 1.5 * w) if k.style == "ink" else reach
        spec = f"M {c} {start} L {c} {start - 0.45 * (start - depth)} C {c} {depth + 0.1 * (start - depth)} {c + side * 0.35 * r} {depth + pen.thin / 2} {c + side * r} {depth + pen.thin * 0.9}"
        if k.style == "ink":
            spec = f"M {c} {start} L {c} {depth + 0.28 * h} C {c} {depth + 0.08 * h} {c + side * 0.45 * r} {depth + pen.thin / 2} {c + side * r} {depth + pen.thin * 0.8}"
        return stroke(parse(spec), pen, [w / pen.thick, w / pen.thick, 1], ball_end=k.ball * 0.8 if k.style == "ornate" else 0)

    # Drawn as an outline in (u, v): u from the outer edge of the stem towards the end, v up from the foot
    near, far = (x0, x1) if side < 0 else (x1, x0)
    a, b = (0, w) if top is None else (side * (top[1 if side < 0 else 0] - far), side * (top[0 if side < 0 else 1] - far))
    s = start - depth
    if k.style == "serif":
        thin, ball = max(k.T, 0.3 * k.S), 0.8 * k.ball
        end = max(reach + 0.5 * w, w + 0.95 * ball, 0.34 * h)  # the middle of the ball
        low = w + 0.25 * (end - w)
        high = 0.62 * ball  # the ball hangs a little above the foot
        turn_out, turn_in = min(0.3 * h, 0.8 * s), min(thin + 0.17 * h, 0.8 * s)
        spec = (
            f"M {a} {s} L 0 {0.75 * s} L 0 {turn_out} C 0 {0.35 * turn_out} {0.45 * low} 0 {low} 0"
            f" C {low + 0.45 * (end - low)} 0 {end - 0.1 * ball} {high - 0.5 * ball} {end + 0.02 * ball} {high - 0.5 * ball}"
            f" L {end - 0.35 * ball} {high + 0.2 * ball}"
            f" C {end - 0.5 * ball} {thin * 1.15} {low + 0.35 * (end - low)} {thin} {low} {thin}"
            f" C {w + 0.35 * (low - w)} {thin} {w} {thin + 0.3 * (turn_in - thin)} {w} {turn_in} L {w} {0.75 * s} L {b} {s} L {a} {s}"
        )
    else:
        thin = max(k.T, 0.55 * k.S) if k.style == "sans" else max(k.T, 0.5 * k.S)
        end = max(reach + 0.5 * w, w + 0.21 * h, 0.32 * h)
        low = 0.5 * w + 0.3 * (end - 0.5 * w)
        lift, lean = 0.12 * (end - w), 0.2 * thin  # the end is cut square to the stroke
        turn_out, turn_in = min(0.26 * h, 0.8 * s), min(thin + 0.13 * h, 0.8 * s)
        spec = (
            f"M {a} {s} L 0 {0.75 * s} L 0 {turn_out} C 0 {0.3 * turn_out} {0.42 * low} 0 {low} 0"
            f" C {low + 0.35 * (end - low)} 0 {end - 0.35 * (end - low)} {0.4 * lift} {end} {lift}"
            f" L {end - lean} {lift + thin}"
            f" C {end - lean - 0.3 * (end - w)} {lift + thin - 0.06 * (end - w)} {w + 0.5 * (end - w)} {thin} {w + 0.36 * (end - w)} {thin}"
            f" C {w + 0.12 * (end - w)} {thin} {w} {thin + 0.25 * (turn_in - thin)} {w} {turn_in} L {w} {0.75 * s} L {b} {s} L {a} {s}"
        )
    out = outline([tuple((far + side * u, depth + v) for u, v in seg) for seg in parse(spec)])
    return union(out, ellipse(far + side * end, depth + high, ball / 2)) if k.style == "serif" else union(out)


def curl(k, path, x, y, spec, size, profile=(0.9, 1, 1), nib=None, ball=True):
    """Union a small hook, drawn in units of `size` from (x, y), onto a letter."""
    segs = [tuple((x + px * size, y + py * size) for px, py in seg) for seg in parse(spec)]
    pen = nib or Nib(max(0.75 * k.S, k.T), max(k.T, 0.3 * k.S), k.nib.cap)
    return union(path, stroke(segs, pen, list(profile), ball_end=k.ball * 0.8 if ball and k.style in ("serif", "ornate") else 0))


def palatal(k, path, x, y, start, right, low):
    """A foot of thickness `start` at (x, y) that runs on to the right, down, and back below the line."""
    pen = Nib(max(k.T, 0.62 * k.S), max(k.T, 0.42 * k.S), k.nib.cap)
    r, end = right - pen.thick / 2, low + pen.thin / 2
    middle = y - 0.48 * (y - end)
    spec = (f"M {x} {y} L {x + 0.2 * (r - x)} {y} C {x + 0.75 * (r - x)} {y} {r} {y - 0.4 * (y - middle)} {r} {middle}"
            f" C {r} {middle - 0.6 * (middle - end)} {x + 0.8 * (r - x)} {end} {x + 0.2 * (r - x)} {end + 0.1 * (y - end)}")
    return union(path, stroke(parse(spec), pen, [start / pen.thin, start / pen.thin, 1, 1], caps=("butt", pen.cap)))


def descender(k, path, x=None):
    """The square drop at the lower right of Ⱨ, Ⱪ, Ⱬ."""
    h = k.H - k.b
    if k.style == "ornate":
        # the right stem runs on into a point; at the foot of a z it leaves the corner
        path = union(path)
        x0, x1 = spans(path, 0.03 * h)[-1]
        if x1 - x0 > 1.5 * k.S:
            x0, x1 = path.bounds[2] - 0.95 * k.S, path.bounds[2]
        low = 0.85 * k.desc
        return union(path, outline(parse(f"M {x0} {0.04 * h} L {x0} {0.02 * low} C {x0} {0.35 * low} {x1 - 0.55 * k.S} {0.7 * low} {x1 + 0.04 * k.S} {low}"
                                         f" C {x1 - 0.06 * k.S} {0.7 * low} {x1} {0.35 * low} {x1} 0 L {x1} {0.002 * h} L {x0} {0.04 * h}")))
    band = ink_band(path, k.b, k.b + 0.05 * h)
    x = band[1] if x is None else x
    w = max(0.6 * k.S, k.T)
    if k.style == "ink":
        # a short stroke of the same brush
        pen = Nib(0.75 * k.S, 0.75 * k.S, "round")
        return union(path, stroke(parse(f"M {x - 0.45 * k.S} {k.b + 0.45 * k.S} C {x} {k.b + 0.2 * k.S} {x + 0.1 * k.S} {k.b - 0.05 * h} {x - 0.1 * k.S} {k.b - 0.17 * h}"), pen))
    base = max(k.T, 0.05 * h)
    return union(path, polygon([(x - w, k.b), (x + 0.35 * w, k.b), (x + 0.35 * w, k.b - 0.17 * h), (x - 0.4 * w, k.b - 0.17 * h)]), rect(x - w, k.b, x + 0.35 * w, k.b + base))


for _char, _letter in zip("ⱧⱩⱫꞐ", "HKZN"):
    def _desc(k, letter=_letter):
        path = descender(k, k.g(letter))
        return widen(k, path, k.w(letter))
    CAPS[_char] = _desc


@caps("Ŋ")
def _(k):
    path = k.g("N")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.45, -1, limit=1.3)
    if k.style == "wedge":
        x0, x1 = k.stem(path, 0.75, -1, limit=1.3)
        path = subtract(path, rect(x1 - 1, -1e4, 1e4, k.y(0.12)), rect(x0, -1e4, x1, k.y(0.1)))
    if k.style == "ink":
        path = subtract(path, rect(x1, -1e4, 1e4, k.y(0.3)))
    if k.style in ("sans", "serif"):
        path = subtract(path, rect(x0, -1e4, x1 + 1, k.y(0.08)))
    if k.style == "ornate":
        x0, x1 = path.bounds[2] - 0.32 * k.Ow, path.bounds[2] - 0.32 * k.Ow + 0.7 * k.S
    return widen(k, union(path, tail(k, x0, x1, k.y(0.45 if k.style == "serif" else 0.22), k.b - 0.24 * h, 0.27 * k.Ow + 0.04 * h)), k.w("N"))


@caps("Ɲ")
def _(k):
    path = k.g("N")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.2, 0, limit=1.3)
    top = None
    if k.style == "serif":
        # up to where the bracket starts, but not as far as the diagonal
        path = strip_foot(k, path, x0, x1, k.y(0.24), reach=0.2 * h)
        top = spans(path, k.y(0.3))[0]
    elif k.style == "wedge":
        beside = spans(path, k.y(0.15))[1:2]
        path = strip_foot(k, path, x0, x1, k.y(0.1), reach=min([0.8 * k.S] + [a - x1 - 1 for a, _ in beside]))
    elif k.style in ("sans", "ink"):
        path, _ = without_foot(k, path, x0, x1, 0)
    return widen(k, union(path, tail(k, x0, x1, k.y(0.3 if k.style == "serif" else 0.22), k.b - 0.2 * h, 0.2 * k.Ow + 0.03 * h, top=top)), k.w("N"))


@caps("Ƞ")
def _(k):
    path = clip(k.g("H"), x1=k.stem(k.g("H"), 0.3, 0)[1])
    h = k.H - k.b
    w = 0.88 * k.Ow
    x0, x1 = k.stem(path, 0.3, 0)
    a = x1 - 0.3 * k.S
    w = max(w, 1.75 * k.S)
    r, m = x0 + w, a + 0.52 * (x0 + w - a)
    arch = tuple_stroke(k, f"M {a} {k.y(0.62)} C {a} {k.y(0.84)} {a + 0.5 * (m - a)} {k.H - k.T / 2} {m} {k.H - k.T / 2} C {m + 0.68 * (r - m)} {k.H - k.T / 2} {r} {k.y(0.82)} {r} {k.y(0.56)} L {r} {k.b - 0.24 * h}", [0.4, 1, 1, 1])
    return k.seat(union(path, arch), k.sb)


def tuple_stroke(k, spec, profile=None, nib=None, **kw):
    return stroke(parse(spec), nib or k.nib, profile, **kw)


LEFT_HOOK = "M .5 0 L 0 0 C -.2 0 -.38 -.04 -.52 -.2 C -.66 -.36 -.64 -.6 -.5 -.78"


def hook_left(k, x, y, t, left, level=None):
    """A bar of thickness t that runs from (x, y) to the left, straight as far as `level`, and curls down at `left`."""
    pen, h = Nib(max(0.7 * k.S, k.T), t, k.nib.cap), k.H - k.b
    level = x - 1 if level is None else level
    spec = (f"M {x} {y} L {level} {y} C {level + 0.62 * (left - level)} {y} {left} {y - 0.03 * h} {left} {y - 0.17 * h}"
            f" C {left} {y - 0.23 * h} {left + 0.03 * h} {y - 0.27 * h} {left + 0.08 * h} {y - 0.31 * h}")
    return stroke(parse(spec), pen, [1, 1, 1, 0.85], caps=("butt", pen.cap), ball_end=k.ball * 0.8 if k.style == "serif" else 0)


def hook_room(k):
    """How far to the left of a stem the middle of its hook hangs."""
    h = k.H - k.b
    return max(0.2 * h, 0.8 * k.S, 0.08 * h + 0.8 * k.ball + 0.4 * k.S if k.ball else 0)


def left_hooked(k, letter):
    path = k.g(letter)
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.7)
    t = max(k.T, 0.32 * k.S)
    if k.style in ("serif", "wedge"):
        path = subtract(path, rect(-1e4, k.y(0.78 if k.style == "serif" else 0.88), x0, 1e4))
        start = x0 + 0.5 * (x1 - x0)
    else:
        # within the stem, which has no head serif
        x0 = min(x0, spans(path, k.y(0.9))[0][0] + 0.3 * k.S)
        start = x0 + 0.5 * (x1 - x0)
    if k.style == "ornate":
        return widen(k, curl(k, path, x0, k.H - t / 2, LEFT_HOOK, 0.34 * h), k.w(letter))
    return widen(k, union(path, hook_left(k, start, spans(path, start, 0)[-1][1] - t / 2, t, x0 - hook_room(k), x0)), k.w(letter))


@caps("Ƭ")
def _(k):
    """The bar runs on into the hook."""
    path = k.g("T")
    h = k.H - k.b
    x = k.stem(path, 0.5)[0] - 0.12 * k.S
    a, b = spans(path, x, 0)[-1]
    left = min(path.bounds[0] + 0.35 * k.S, x - 0.24 * h)
    path = subtract(path, rect(-1e4, k.y(0.5), x, 1e4))
    return widen(k, union(path, hook_left(k, x + 1, (a + b) / 2, b - a, left)), k.w("T"))


for _char, _letter in zip("ƁƊƤꞪ", "BDPH"):
    CAPS[_char] = lambda k, letter=_letter: left_hooked(k, letter)


def direction(path, y0, y1):
    """Middle of the last stroke at height y1, its unit direction from y0, and its true weight."""
    (a0, a1), (b0, b1) = spans(path, y0)[-1], spans(path, y1)[-1]
    dx, dy = (b0 + b1 - a0 - a1) / 2, y1 - y0
    n = (dx * dx + dy * dy) ** 0.5
    return ((b0 + b1) / 2, y1), (dx / n, dy / n), (b1 - b0) * abs(dy) / n


def arm_hooked(k, letter, path=None):
    """Ƙ Ƴ Ⱳ: the upper right arm runs on and bends over."""
    path = path if path is not None else k.g(letter)
    h = k.H - k.b
    low, high = {"wedge": (0.7, 0.8), "serif": (0.6, 0.71) if k.kind == "lc" else (0.69, 0.79), "ink": (0.73, 0.83)}.get(k.style, (0.62, 0.76))
    # in a heavy letter the arms may part only above that
    across = lambda v: (lambda s: s[1] - s[0])(spans(path, k.y(v))[-1])
    while across(low) > 1.25 * across(high) and low < high - 0.04:
        low += 0.02
    (x, y), (ux, uy), t = direction(path, k.y(low), k.y(high))
    wide = {"serif": 0.12 * h, "wedge": -0.2 * t, "ink": 0.3 * t}.get(k.style, 0)
    # cut the arm square, and take away all that is ahead of the cut
    edge = x - 0.75 * t - wide
    ahead = polygon([(x - 1e3 * uy, y + 1e3 * ux), (x + 1e3 * uy, y - 1e3 * ux), (x + 1e3 * uy + 1e3 * ux, y - 1e3 * ux + 1e3 * uy), (x - 1e3 * uy + 1e3 * ux, y + 1e3 * ux + 1e3 * uy)])
    path = subtract(path, intersect(ahead, rect(edge, y - 1.2 * t, 1e4, 1e4)))
    own = t
    if k.style == "ink":
        t = max(t, 0.85 * k.S)
    path = without_specks(k, path)
    top = k.H + 0.04 * h - t / 2
    lead = 0.012 * h
    # straight on past the cut, then one bend, aimed at where the arm would reach the top
    on = 0.4 * t * abs(ux) + 0.01 * h
    reach = (top - y) / uy
    crest = x + reach * ux + 0.1 * h
    spec = (f"M {x - lead * ux} {y - lead * uy} L {x + on * ux} {y + on * uy} C {x + (on + 0.6 * (reach - on)) * ux} {y + (on + 0.6 * (reach - on)) * uy} {crest - 0.08 * h} {top} {crest} {top} "
            f"C {crest + 0.1 * h} {top} {crest + 0.17 * h} {top - 0.06 * h} {crest + 0.17 * h} {top - 0.17 * h}")
    ball = k.ball * 0.8 if k.style in ("serif", "ornate") else 0
    return widen(k, union(path, stroke(parse(spec), Nib(t, t, k.nib.cap), [own / t if k.style == "ink" else 1, 1, 1, 0.9], ball_end=ball, caps=("butt", k.nib.cap))), k.w(letter))


for _char, _letter in zip("ƘƳⱲ", "KYW"):
    CAPS[_char] = lambda k, letter=_letter: arm_hooked(k, letter)


@caps("Ɠ")
def _(k):
    return top_hooked(k, "G")


@caps("Ƈ")
def _(k):
    return top_hooked(k, "C")


def top_hooked(k, letter):
    """Ɠ Ƈ ƈ: the upper terminal turns and runs on into a hook."""
    path = k.g(letter)
    h = k.H - k.b
    if k.style == "wedge" and letter == "C":
        # the end of its C has no room for a hook: take the top of the G
        top = k.g("G")
        width = top.bounds[2] - top.bounds[0]
        path = union(clip(move(top, path.bounds[0] - top.bounds[0]), y0=k.y(0.56)), clip(path, y1=k.y(0.56)))
    x0, _, x1, _ = path.bounds
    if k.style == "wedge" and letter == "C":
        x1 = x0 + width
    if k.style == "ornate":
        return ornate_hooked(k, letter)
    # from where the bowl is level
    x = max((x0 + f / 100 * (x1 - x0) for f in range(40, 63, 2)), key=lambda x: sum(spans(path, x, 0)[-1]))
    low, high = spans(path, x, 0)[-1]
    y, t = (low + high) / 2, high - low
    slope = (y - sum(spans(path, x - 0.05 * h, 0)[-1]) / 2) / (0.05 * h)
    path = subtract(path, rect(x, k.y(0.56), 1e4, 1e4))
    # down to a small valley, then up and over
    vx, vy = x1 - 0.05 * h, k.y(0.83) + t / 2
    weight = max(t, 0.6 * k.S)
    lap = 0.02 * h
    q = max(0.09 * h, 0.05 * h + 0.45 * weight)
    r = max(0.11 * h, 0.5 * weight + 0.055 * h)  # room inside the last bend
    spec = (f"M {x - lap} {y - lap * slope} C {x + 0.4 * (vx - x)} {y + 0.4 * (vx - x) * slope} {vx - q} {vy} {vx} {vy} C {vx + q} {vy} {vx + 0.05 * h} {vy + 0.29 * h} {vx + 0.2 * h} {vy + 0.29 * h} "
            f"C {vx + 0.2 * h + 0.55 * r} {vy + 0.29 * h} {vx + 0.2 * h + 0.9 * r} {vy + 0.29 * h - 0.36 * r} {vx + 0.2 * h + r} {vy + 0.29 * h - r}")
    ball = k.ball * 0.8 if k.style == "serif" else 0
    hook = stroke(parse(spec), Nib(weight, weight, k.nib.cap), [t / weight, 1, 1, 0.9], ball_end=ball, caps=("butt", k.nib.cap))
    return widen(k, union(path, hook), k.w(letter))


def right_tail(k, path, x0, x1, advance, start=0.22, depth=0.24, reach=0.24):
    h = k.H - k.b
    path, start = without_foot(k, path, x0, x1, start)
    if k.style == "ink":  # an uneven stem: as it is where the tail takes over
        x0, x1 = k.stem(path, start + 0.01)
    return widen(k, union(path, tail(k, x0, x1, k.y(start), k.b - depth * h, reach * h, side=1)), advance)


@caps("Ʈ")
def _(k):
    path = k.g("T")
    x0, x1 = k.stem(path)
    return right_tail(k, path, x0, x1, k.w("T"))


@caps("Ɽ")
def _(k):
    leg = k.g("R")
    h = k.H - k.b
    if k.style == "ornate":
        x0, x1 = spans(leg, k.y(0.12))[-1]
        c, w = (x0 + x1) / 2, min(x1 - x0, k.S)
        return widen(k, union(leg, tail(k, c - w / 2, c + w / 2, k.y(0.1), k.b - 0.24 * h, 0.22 * h, side=1)), k.w("R"))
    # Both edges of the leg go on along their own slope, below the line and up again
    y, b = k.y(0.24 if k.style == "ink" else 0.3), k.b - 0.24 * h
    (l0, r0), (l1, r1) = spans(leg, y + 0.05 * h)[-1], spans(leg, y)[-1]
    # how far each goes to the right for every unit down; the leg of a handwritten R lies too flat to follow
    left, right = (0.75, 0.75) if k.style == "ink" else ((l1 - l0) / (0.05 * h), (r1 - r0) / (0.05 * h))
    t = (r1 - l1) / (1 + left * left) ** 0.5
    ball = 0.8 * k.ball if k.style == "serif" else 0
    thin = max(k.T, {"serif": 0.3, "ink": 0.7}.get(k.style, 0.5) * k.S, 0.45 * t)
    out, ins = l1 + left * (y - b), r1 + right * (y - b - thin)  # where the slopes reach the foot
    low = max(out + 0.3 * h, ins + 0.1 * h)
    spec = f"M {l1} {y} C {l1 + 0.68 * (out - l1)} {y - 0.68 * (y - b)} {out + 0.3 * (low - out)} {b} {low} {b} "
    if ball:
        end, high = low + max(0.15 * h, 0.95 * ball), b + 0.62 * ball
        spec += (f"C {low + 0.45 * (end - low)} {b} {end - 0.1 * ball} {high - 0.5 * ball} {end + 0.02 * ball} {high - 0.5 * ball}"
                 f" L {end - 0.35 * ball} {high + 0.2 * ball} C {end - 0.5 * ball} {b + 1.15 * thin} {low + 0.35 * (end - low)} {b + thin} {low} {b + thin} ")
    else:
        end, lift, lean = low + 0.2 * h, 0.045 * h, 0.3 * thin
        spec += (f"C {low + 0.35 * (end - low)} {b} {end - 0.35 * (end - low)} {b + 0.35 * lift} {end} {b + lift}"
                 f" L {end - lean} {b + lift + 0.95 * thin} C {end - lean - 0.35 * (end - low)} {b + 0.35 * lift + thin} {low + 0.3 * (end - low)} {b + thin} {low} {b + thin} ")
    spec += f"C {ins + 0.25 * (low - ins)} {b + thin} {r1 + 0.68 * (ins - r1)} {y - 0.68 * (y - b - thin)} {r1} {y} L {l1} {y}"
    tail_end = ellipse(end, high, ball / 2) if ball else ellipse(end - lean / 2, b + lift + 0.475 * thin, 0.5 * thin) if k.style == "ink" else None
    # the foot of the stem keeps clear of the leg
    foot = l1 - 0.01 * h if k.style == "ink" else max(k.stem(leg, 0.3)[1] + 0.015 * h, l1 + left * (y - k.b - k.T) - 0.06 * h)
    room = polygon([(l1 - 0.01 * h, y), (1e4, y), (1e4, -1e4), (foot, -1e4), (foot, k.b + 1.6 * k.T)])
    leg = without_specks(k, subtract(leg, room))
    return widen(k, union(leg, move(outline(parse(spec)), 0, 0.5), tail_end), k.w("R"))


@caps("Ȥ")
def _(k):
    path = k.g("Z")
    h = k.H - k.b
    if k.style == "ornate" and k.kind != "lc":
        # out of the curl on the right, and round to the left
        x, y = ornate_end(k, "Z")
        left, right = spans(path, y)[-1]
        start, x = (left + right) / 2, x - 0.045 * h
        spec = (f"M {start} {y} C {start} {y - 0.05 * h} {x} {y - 0.08 * h} {x} {y - 0.14 * h} C {x} {k.b - 0.19 * h} {x - 0.08 * h} {k.b - 0.27 * h} {x - 0.2 * h} {k.b - 0.27 * h}"
                f" C {x - 0.32 * h} {k.b - 0.27 * h} {x - 0.36 * h} {k.b - 0.2 * h} {x - 0.32 * h} {k.b - 0.135 * h}")
        hook = stroke(parse(spec), Nib(0.09 * h, 0.045 * h), ornate.swell([(right - left) / (0.09 * h), 1, 1, 0.7]), pieces=6)
        return widen(k, union(path, hook, ellipse(x - 0.3 * h, k.b - 0.143 * h, 0.047 * h)), k.w("Z"))
    y = path.bounds[1] + 0.4 * k.T
    x1 = spans(path, y)[-1][1] if k.style != "ornate" else path.bounds[2]
    x0 = x1 - 0.85 * k.S
    return widen(k, union(path, tail(k, x0, x1, y, k.b - 0.3 * h, 0.38 * h)), k.w("Z"))


@caps("Ƒ")
def _(k):
    path = k.g("F")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.25)
    path, start = without_foot(k, path, x0, x1, 0.22)
    if k.style == "ink":
        x0, x1 = k.stem(path, start + 0.01)
    return widen(k, union(path, tail(k, x0, x1, k.y(start), k.b - 0.24 * h, 0.3 * h)), k.w("F"))


@caps("Ʝ")
def _(k):
    path = k.g("J")
    h = k.H - k.b
    # where the tail drops below the line the stroke crosses it there, otherwise higher up the stem
    y = k.b + (0.12 if path.bounds[1] < k.y(-0.1) else 0.34) * h
    x1 = k.stem(path, 0.5, -1)[1] if k.style != "ink" else spans(path, y)[-1][1]
    return widen(k, curl(k, path, x1, y, f"M {-min(0.3, 1.6 * k.S / h)} {-min(0.35, 1.9 * k.S / h)} C -.1 .3 .3 .35 .62 .1", 0.32 * h, ball=False, nib=k.thin), k.w("J"))


@caps("Ʋ")
def _(k):
    spec = ("M .04 .98 C .1 .9 .1 .8 .1 .62 C .1 .2 .26 0 .52 0 C .82 0 1 .26 1 .6 C 1 .84 .86 1 .66 .93", dict(profile=[0.75, 1, 1, 1, 0.8], ball_end=k.ball * 0.8))
    return k.seat(k.draw(0.92 * k.Dw, spec))


# --- turned and mirrored ---------------------------------------------------------


def turned(k, letter):
    path = turn(k.g(letter))
    return move(path, k.w(letter) - path.bounds[2] - k.g(letter).bounds[0], k.b + k.H - path.bounds[1] - path.bounds[3] if k.kind != "lc" else 0), k.w(letter)


def mirrored(k, letter):
    path = k.g(letter)
    return affine(path, a=-1, e=k.w(letter)), k.w(letter)


CAPS["Ǝ"] = lambda k: mirrored(k, "E")
CAPS["Ɔ"] = lambda k: turned(k, "C") if k.style != "ornate" else mirrored(k, "C")
CAPS["Ʌ"] = lambda k: turned(k, "V")
CAPS["Λ"] = CAPS["Ꟛ"] = CAPS["Ʌ"]
CAPS["Ɐ"] = lambda k: turned(k, "A")
CAPS["Ƨ"] = lambda k: mirrored(k, "S")
CAPS["Ʞ"] = lambda k: turned(k, "K")
CAPS["Ꞁ"] = lambda k: turned(k, "L")
CAPS["Ʇ"] = lambda k: turned(k, "T")


@caps("Ꟶ")
def _(k):
    return mirrored(k, "F")


def ornate_arch(k, x0, x1, cut, top=1.0):
    """The bowl and right side of the ornate U, growing out of an upright with edges x0 and x1 at `cut`.

    `top` is how high the right side stands. Returns the shape and the underside of the bowl near its start.
    """
    path, u = k.g("U"), k.H - k.b
    parts = sorted(contours(path), key=lambda c: -abs(c.area))
    body, right = parts[0], parts[1]
    shift = x1 - spans(body, k.y(0.5))[0][1] + 0.015 * u
    # from just before the curl in the bowl
    start = spans(body, k.y(0.17))[1][0] - 0.008 * u
    # the curl hangs over the bowl, whose stroke is joined further on
    join = start + 0.085 * u
    (low, high), (low2, high2) = spans(body, join, 0)[0], spans(body, join + 0.02 * u, 0)[0]
    above = lambda x: sum((spans(body, x, 0)[0][1], spans(body, x, 0)[1][0])) / 2
    under_curl = polygon([(start - 1, -1e4), (join, -1e4), (join, above(join)), (join - 0.03 * u, above(join - 0.03 * u)), (start + 0.012 * u, above(start + 0.012 * u)), (start - 1, above(start + 0.012 * u))])
    part = subtract(clip(body, x0=start), under_curl, rect(-1e4, k.y(0.45), right.bounds[0] - 0.05 * u, 1e4))
    if top < 1:
        # a piece is taken out of both: of the stem where it is equally wide above and below
        d, level = (1 - top) * u, k.y(0.37)
        part = union(clip(part, y1=level), move(clip(part, y0=level + d), 0, -d))
        edges = lambda y: spans(right, y)[0]
        level = min((k.y(v / 100) for v in range(24, 43)), key=lambda y: abs(edges(y)[1] - edges(y + d)[1]))
        (a0, a1), (b0, b1) = edges(level), edges(level + d)
        wide = (a1 - a0) / (b1 - b0)
        right = union(clip(right, y1=level + 1), affine(clip(right, y0=level + d), a=wide, e=a0 - wide * b0, f=-d))
    part = combine(part, right)
    part, start = move(part, shift), join + shift
    under, over = (low2 - low) / (0.02 * u), (high2 - high) / (0.02 * u)
    drop = cut - low
    bowl = outline(parse(f"M {x0} {cut + 1} C {x0} {cut - 0.62 * drop} {start - 0.5 * (start - x0)} {low - 0.5 * (start - x0) * under} {start + 1} {low + under}"
                         f" L {start + 1} {high + over} C {start - 0.45 * (start - x1)} {high - 0.45 * (start - x1) * over} {x1} {cut - 0.55 * (cut - high)} {x1} {cut + 1} L {x0} {cut + 1}"))
    return union(part, bowl), (start, low, under)


@caps("Ɯ")
def _(k):
    path = k.g("U")
    if k.style == "ornate":
        # the middle stem carries the second bowl
        right = sorted(contours(path), key=lambda c: -abs(c.area))[1]
        cut = k.y(0.36)
        x0, x1 = spans(right, cut)[0]
        arch, _ = ornate_arch(k, x0, x1, cut)
        rest = combine(*(c for c in contours(path) if c.bounds != right.bounds))
        path = union(rest, clip(right, y0=cut), arch)
        return path, path.bounds[2] + k.w("U") - k.g("U").bounds[2]
    left, right = k.stem(path, 0.6, 0), k.stem(path, 0.6, -1)
    step = (right[0] + right[1] - left[0] - left[1]) / 2
    squeeze = 0.8
    narrow = scale(path, squeeze, 1)
    step *= squeeze
    return union(narrow, move(narrow, step)), k.w("U") * squeeze + step


@caps("Ə")
def _(k):
    w = 0.95 * k.Ow
    # the bar starts flush with the outer edge of the arm above it
    left = 0.02 - (0.45 * k.S / (w - k.S) if k.nib.cap == "butt" else 0)
    e = k.draw(
        w,
        ("M .0 .78 C .1 .93 .28 1 .48 1 C .8 1 1 .8 1 .5 C 1 .2 .8 0 .5 0 C .22 0 .03 .18 .02 .5", dict(profile=[0.7, 0.8, 1, 1, 1, 0.9])),
        (f"M {left} .5 L 1 .5", dict(nib=Nib(k.S, max(k.T, 0.3 * k.S if k.style == "ornate" else 0), k.nib.cap))),
    )
    return k.seat(e, k.sb)


CAPS["ɹ"] = lambda k: turned(k, "R")
CAPS["ʍ"] = lambda k: turned(k, "W")
CAPS["ʎ"] = lambda k: turned(k, "Y")
CAPS["ſ"] = lambda k: (k.g("S"), k.w("S"))


# --- drawn capitals ----------------------------------------------------------------


@caps("Ɛ")
def _(k):
    return k.seat(k.draw(
        0.74 * k.Dw,
        ("M .52 .53 C .2 .53 .05 .62 .05 .76 C .05 .92 .24 1 .5 1 C .7 1 .85 .94 .93 .82", dict(profile=[0.8, 1, 1, 0.8], ball_end=k.ball * 0.8)),
        ("M .56 .53 C .18 .53 0 .42 0 .26 C 0 .09 .2 0 .5 0 C .74 0 .9 .07 1 .2", dict(profile=[0.8, 1, 1, 0.7])),
    ), k.sb)


@caps("Ɜ")
def _(k):
    path, w = CAPS["Ɛ"](k)
    return mirror(path), w


def ezh(k, bottom=None, top=None, width=None):
    bottom = k.b if bottom is None else bottom
    top = k.H if top is None else top
    w = width or 0.76 * k.Dw
    full = 0.85 if k.source.config.bold else 1
    bowl = k.draw(w,
                  ("M .3 .56 C .78 .6 1 .48 1 .28 C 1 .1 .78 0 .46 0 C .26 0 .1 .04 0 .15", dict(profile=[0.6 * full, full, full, 0.85 * full], ball_end=k.ball * 0.8)),
                  bottom=bottom, top=top)
    # the lower corner is cut level with the start of the bowl
    x = k.S / 2 + 0.42 * (w - k.S)
    fold = spans(bowl, x, 0)[-1][0]
    if k.nib.cap == "butt":
        bowl = subtract(bowl, rect(-1e4, fold - 0.12 * (top - bottom), x, fold))
    diagonal = ("M 1.35 1.366 L .2 .44", dict(clip=True, nib=Nib(k.S * 0.9, max(k.T, 0.5 * k.S))))
    if k.style == "ink":
        fold, diagonal = -1e4, ("M .9 .985 L .3 .56", dict(nib=Nib(k.S * 0.8, max(k.T, 0.5 * k.S), "round")))
    parts = [
        k.draw(w, "M .06 1 L .9 1", bottom=bottom, top=top),
        clip(k.draw(w, diagonal, bottom=bottom, top=top), y0=fold),
        bowl,
    ]
    if k.style in ("serif", "wedge"):
        x, t = 0.06 * (w - k.S) + k.S / 2, k.T
        parts.append(polygon([(x, top), (x + 0.5 * k.S, top), (x + 0.25 * k.S, top - t), (x - 0.12 * k.S, top - 0.15 * (top - bottom))]))
    return union(*parts)


@caps("Ʒ")
def _(k):
    return k.seat(ezh(k), k.sb * 0.8)


@caps("Ƹ")
def _(k):
    return k.seat(mirror(ezh(k)), k.sb * 0.8)


@caps("Ƽ")
def _(k):
    w = 0.74 * k.Dw
    if k.style in ("ink", "ornate"):
        return k.seat(union(k.draw(w, "M .14 1 L .92 1", ("M .14 1 L .13 .56", dict(nib=k.thin)),
            ("M .12 .54 C .3 .64 1 .7 1 .32 C 1 .1 .78 0 .46 0 C .26 0 .1 .04 0 .15", dict(profile=[0.6, 1, 1, 0.85], ball_end=k.ball * 0.8)))), k.sb * 0.8)
    # the neck and the bar are one shape, and the bowl starts within the neck
    neck, x = k.thin.thick, 0.13 * w
    low, lean = k.y(0.47), 0.02 * w
    s, t = k.S / 2, k.T / 2
    end = f"{0.12 * w} {k.y(0.05)} {0.04 * w} {k.y(0.15)}" if k.style == "serif" else f"{0.13 * w} {k.b + t + 0.02 * k.H} {0.04 * w} {k.b + t + 0.075 * k.H}"
    bowl = tuple_stroke(
        k, f"M {x + 0.4 * neck} {low + 0.8 * t} C {x + neck + 0.1 * w} {k.y(0.6)} {w - s} {k.y(0.66)} {w - s} {k.y(0.32)} C {w - s} {k.y(0.12)} {0.76 * w} {k.b + t} {0.46 * w} {k.b + t} C {0.28 * w} {k.b + t} {end}",
        [0.6, 1, 1, 0.85], ball_end=k.ball * 0.8)
    low = spans(bowl, x + neck, 0)[-1][0]
    top = polygon([(x, low), (x + lean, k.H), (0.96 * w, k.H), (0.96 * w, k.H - k.T), (x + lean + neck, k.H - k.T), (x + neck, low)])
    bowl = subtract(bowl, rect(-1e4, k.y(0.4), x + 0.5 * neck, k.H), rect(-1e4, k.y(0.4), x + neck, low))
    return k.seat(union(top, bowl), k.sb * 0.8)


@caps("Ƅ")
def _(k):
    w = 0.86 * k.Dw
    x, h = 0.24 * w, k.H - k.b
    path = union(k.post(x, k.b, k.H), k.draw(w, ("M .25 .56 C .4 .6 1 .66 1 .3 C 1 .04 .7 0 .25 0", {})))
    if k.style == "serif":
        path = union(path, clip(k.serif(x, k.b), x1=x))
    t = max(k.T, 0.32 * k.S)
    path = union(path, hook_left(k, x, k.H - t / 2, t, x - k.S / 2 - hook_room(k), x - k.S / 2))
    return k.seat(subtract(path, rect(x + k.S / 2, k.y(0.75), 1e4, 1e4)), k.sb)


@caps("Ʃ")
def _(k):
    w, h = 0.78 * k.Dw, k.H - k.b
    if k.style == "ink":
        pen = Nib(k.S * 0.95, max(k.T, 0.6 * k.S), "round")
        return k.seat(k.draw(w, "M .0 1 L 1 1", "M .0 0 L 1 0", ("M 0 1 L .5 .5 L 0 0", dict(nib=pen))), k.sb * 0.8)
    t, thin = k.T, max(k.T, 0.55 * k.S) if k.style == "serif" else 0.95 * k.S
    # widths of the two diagonals, measured along the line
    a, b = 1.25 * k.S, 1.25 * thin
    x, y = 0.5 * w - 0.3 * a, k.y(0.5)
    slope = x / (h / 2)
    parts = [polygon([(0, k.H), (w, k.H), (w, k.H - t), (a + slope * t * 1.02, k.H - t), (x + a, y + 0.35 * (a - b) / slope if a > b else y), (x + b, y), (b + slope * t * 1.02, k.b + t), (w, k.b + t), (w, k.b), (0, k.b), (x, y)])]
    if k.style in ("serif", "wedge"):
        parts += [beak(k, w, k.H, 1), beak(k, w, k.b, 1, up=True)]
    return k.seat(union(*parts), k.sb * 0.8)


def beak(k, x, y, side, up=False, size=0.17):
    """The serif on the end of a horizontal arm whose outer edge is y; side 1 for a right end."""
    d, h, t = 1 if up else -1, k.H - k.b, k.T
    r = 0.55 * k.S if k.style == "serif" else 0.4 * k.S
    point = lambda u, v: (x + side * u, y + d * v)
    if k.style == "wedge":
        return union(polygon([point(0.12 * r, 0), point(-2.2 * r, 0), point(-2.2 * r, t * 0.98), point(-1.1 * r, t * 1.02), point(-0.5 * r, size * h), point(0, size * h)]))
    return union(polygon([point(0, 0), point(-1.7 * r, 0), point(-1.7 * r, t * 0.98), point(-0.95 * r, 0.03 * h + t), point(-0.45 * r, size * h), point(0, size * h)]))


def gamma(k, bottom, top, w):
    pen = Nib(0.8 * k.S, max(k.T, 0.45 * k.S), k.nib.cap)
    left = "M .04 1 C .16 .92 .26 .78 .38 .58 C .5 .38 .68 .26 .68 .12 C .68 .03 .6 0 .5 0 C .4 0 .32 .03 .32 .12"
    right = "M .32 .12 C .32 .26 .5 .38 .62 .58 C .74 .78 .84 .92 .96 1"
    thin = Nib(0.55 * k.S, max(k.T, 0.35 * k.S), k.nib.cap)
    return k.draw(w, (left, dict(profile=[1, 1, 1, 0.75, 0.7])), (right, dict(nib=thin)), bottom=bottom, top=top, nib=pen)


@caps("Ɣ")
def _(k):
    return k.seat(gamma(k, k.b, k.H, 0.92 * k.Dw), k.sb * 0.5)


def iota_head(k):
    """The head serif of the i or I, seated on a stem that starts at zero."""
    if k.kind == "lc":
        donor = k.g("i")
        return move(clip(donor, y0=0.7 * k.H, y1=1.02 * k.H), -k.stem(donor, 0.4)[0])
    donor = k.g("I")
    return move(clip(donor, y0=k.H - 0.2 * (k.H - k.b)), -k.stem(donor, 0.5)[0], k.H - donor.bounds[3])


@caps("Ɩ")
def _(k):
    w = max(0.42 * k.Dw, 2.5 * k.S)
    top = 1 if k.nib.cap == "round" else 1.2
    body = k.draw(w, (f"M .0 {top} L 0 .34 C 0 .1 .16 0 .5 0 C .7 0 .88 .05 1 .16", dict(profile=[1, 1, 0.8], clip=k.nib.cap == "butt")))
    if k.style == "wedge":
        body = union(body, k.serif(k.S / 2, k.H, up=True))
    if k.style == "serif":
        body = union(body, clip(iota_head(k), x1=k.S / 2))
    return k.seat(body, k.sb)


@caps("Ʊ")
def _(k):
    w = 0.98 * k.Dw
    t = max(k.T, 0.35 * k.S)
    body = k.draw(w, "M .27 .97 C .1 .86 0 .66 0 .46 C 0 .16 .2 0 .5 0 C .8 0 1 .16 1 .46 C 1 .66 .9 .86 .73 .97")
    return k.seat(union(body, k.bar(0.0, 0.27 * w + 0.45 * k.S, k.H - t / 2, t), k.bar(0.73 * w - 0.45 * k.S, w, k.H - t / 2, t)), k.sb)


@caps("Ʀ")
def _(k):
    return k.g("R"), k.w("R")


@caps("Ƣ")
def _(k):
    return gha(k, k.g("O"))


def gha(k, o):
    """O (or o) with a stem beside it, joined at the top and running below the line."""
    x0, y0, x1, y1 = o.bounds
    w = 0.86 * (x1 - x0)
    o = fit(o, 0, y0, w, y1)
    far = w + 0.12 * (x1 - x0) + 0.5 * k.S
    low = 0.75 * k.desc
    if k.nib.cap == "round":
        link = union(
            tuple_stroke(k, f"M {0.5 * w} {y1 - k.T / 2} L {far} {y1 - k.T / 2}", nib=Nib(k.T, k.T, "round")),
            tuple_stroke(k, f"M {far} {y1 - k.S / 2} L {far} {low + k.S / 2}"),
        )
    else:
        # the top of the o runs on, level, into the stem
        link = union(rect(0.5 * w, y1 - k.T, far, y1), rect(far - k.S / 2, low, far + k.S / 2, y1), k.serif(far, low) if k.style in ("serif", "wedge") else None)
    return k.seat(union(o, link), k.sb)


@caps("Ȝ")
def _(k):
    return k.seat(yogh(k, k.b, k.H, 0.74 * k.Dw), k.sb)


def yogh(k, bottom, top, w):
    return k.draw(w, ("M .02 .84 C .12 .95 .3 1 .46 1 C .74 1 .9 .9 .9 .77 C .9 .64 .7 .57 .34 .54", dict(profile=[0.8, 1, 1, 0.6])),
                  ("M .34 .54 C .8 .58 1 .46 1 .28 C 1 .1 .76 0 .42 0 C .24 0 .1 .03 0 .12", dict(profile=[0.6, 1, 1, 0.8], ball_end=k.ball * 0.8)), bottom=bottom, top=top)


@caps("Ƿ")
def _(k):
    w = max(0.78 * k.Dw, 3.1 * k.S)
    x = 0.2 * w + 0.2 * k.S
    far = w - k.S / 2
    bowl = tuple_stroke(k, f"M {x} {k.y(0.92)} C {x + 0.3 * w} {k.y(1.02)} {far} {k.y(1.0)} {far} {k.y(0.73)} C {far} {k.y(0.54)} {x + 0.34 * w} {k.y(0.37)} {x} {k.y(0.24)}", [0.7, 1, 0.7])
    return k.seat(union(k.post(x, k.b, k.H, foot=True, head=True), bowl), k.sb)


@caps("Ȣ")
def _(k):
    w = 0.86 * k.Dw
    return k.seat(k.draw(w, "M .5 0 C .82 0 1 .12 1 .3 C 1 .48 .78 .58 .5 .58 C .22 .58 0 .48 0 .3 C 0 .12 .18 0 .5 0",
        "M .15 1 C .13 .8 .24 .585 .5 .585 C .76 .585 .87 .8 .85 1" if k.style == "ink" else ("M .15 1.05 C .13 .8 .24 .585 .5 .585 C .76 .585 .87 .8 .85 1.05", dict(nib=k.thin, clip=True))), k.sb)


def glottal(k, bottom, top, w, foot=True):
    m = 0.5 * w
    # the heaviest stems are too wide for its bends
    nib = Nib(min(k.S, 0.29 * (top - bottom)), k.nib.thin, k.nib.cap)
    body = k.draw(w, ("M .5 0 L .5 .32 C .5 .52 1 .54 1 .73 C 1 .9 .8 1 .46 1 C .24 1 .08 .93 .02 .8", dict(profile=[1, 1, 1, 0.9, 0.75], ball_end=0.84 * k.ball, clip=k.nib.cap == "butt", nib=nib)), bottom=bottom, top=top)
    if foot and k.style in ("serif", "wedge", "ornate"):
        body = union(body, affine(k.serif(m, bottom), a=nib.thick / k.S, e=m * (1 - nib.thick / k.S)))
    return body


@caps("Ɂ", "ʔ")
def _(k):
    return k.seat(glottal(k, k.b, k.H, 0.7 * k.Dw), k.sb * 0.8)


@caps("ʕ")
def _(k):
    return k.seat(mirror(glottal(k, k.b, k.H, 0.7 * k.Dw)), k.sb * 0.8)


@caps("Ƕ")
def _(k):
    if k.style == "ornate":
        # the right stem of H bends into the bowl, and its hairline with it
        path, u = k.g("H"), k.H - k.b
        cut = min(contours(path), key=lambda c: c.bounds[0]).bounds[1] + 0.33 * u
        (h0, h1), (x0, x1) = spans(path, cut)[-2:]
        path = without_dust(k, subtract(path, rect(h0 - 0.05 * u, -1e4, 1e4, cut)))
        arch, (start, low, under) = ornate_arch(k, x0, x1, cut, 0.68)
        x, gap = (h0 + h1) / 2, x0 - (h0 + h1) / 2
        end, foot = start + 0.06 * u, low + 0.06 * u * under - gap
        hair = stroke(parse(f"M {x} {cut + 1} C {x} {cut - 0.52 * (cut - low)} {start - 0.5 * (start - x0)} {foot - 0.5 * (end - x0) * under} {end} {foot}"), Nib(h1 - h0, h1 - h0))
        path = union(path, arch, hair)
        return path, path.bounds[2] + k.w("U") - k.g("U").bounds[2]
    path = k.g("H")
    x0, x1 = k.stem(path, 0.34, -1)
    c, h = (x0 + x1) / 2, k.H - k.b
    far, top = c + max(0.6 * k.Ow, 2.3 * k.S), k.y(0.66)
    if k.style in ("serif", "wedge"):
        path = subtract(path, rect(x1, -1e4, 1e4, k.y(0.24)))
    if k.style == "ink":  # the bowl is the foot of the stem
        path = subtract(path, rect(x0 - 0.3 * k.S, -1e4, 1e4, k.y(0.3)))
    y = k.b + k.T / 2 - (0.012 * h if k.style != "ink" else 0)
    end = top - (k.S / 2 if k.nib.cap == "round" else 0)
    bowl = tuple_stroke(k, f"M {c} {k.y(0.34)} C {c} {k.y(0.1)} {c + 0.22 * (far - c)} {y} {(c + far) / 2} {y} C {far - 0.18 * (far - c)} {y} {far} {k.y(0.1)} {far} {k.y(0.3)} L {far} {end}", [(x1 - x0) / k.S, 1, 1, 1, 1])
    head = k.serif(far, top, up=True) if k.style in ("serif", "wedge") else None
    path = union(path, bowl, head)
    return without_dust(k, union(path, level(k, path, x1 - 1, far, k.b))), path.bounds[2] + k.sb * 0.8


@caps("Ɑ")
def _(k):
    o = k.g("O")
    x0, y0, x1, y1 = o.bounds
    xr = x1 - 0.35 * k.S
    path = union(o, k.post(xr, k.b, k.H))
    if k.style in ("serif", "wedge", "ornate"):
        path = union(path, polygon([(xr, k.b), (xr + 1.2 * k.S, k.b), (xr + 1.2 * k.S, k.b + k.T * 0.8), (xr + 0.5 * k.S, k.b + 2.2 * k.T), (xr, k.b + 2.2 * k.T)]))
    return path, path.bounds[2] + 0.8 * k.sb


@caps("Ɥ")
def _(k):
    if k.style == "ornate":
        return turned(k, "H")
    # mirrored, so that the heavy side is the one that goes down
    path = mirrored(k, "U")[0]
    x0, x1 = k.stem(path, 0.5, -1)
    c = (x0 + x1) / 2
    return union(path, k.post(c, k.b - 0.25 * (k.H - k.b), k.y(0.4), foot=True)), k.w("U")


@caps("Ɪ")
def _(k):
    path = k.g("I")
    if k.style in ("sans", "ink"):
        x0, x1 = k.stem(path)
        c, r = (x0 + x1) / 2, 0.2 * (k.H - k.b)
        path = union(path, k.bar(c - r, c + r, k.H - k.T / 2, k.T), k.bar(c - r, c + r, k.b + k.T / 2, k.T))
        return k.seat(path, k.sb)
    return path, k.w("I")


@caps("Ɬ")
def _(k):
    path = k.g("L")
    x0, x1 = k.stem(path, 0.5)
    return widen(k, belt(k, path, x0, x1, k.y(0.5), 0.2 * (k.H - k.b)), k.w("L"))


def belt(k, path, x0, x1, y, r):
    t = max(k.bar_t * 0.9, 0.3 * k.S)
    pen = Nib(t, t, k.nib.cap)
    c = x0 - 0.8 * r
    loop = stroke(parse(f"M {x1 + 1.1 * r} {y} L {x0} {y} C {x0 - 0.5 * r} {y} {c - 0.6 * r} {y + 0.1 * r} {c - 0.6 * r} {y + 0.65 * r} C {c - 0.6 * r} {y + 1.25 * r} {x0 - 0.1 * r} {y + 1.25 * r} {x0 + 0.2 * k.S} {y + 0.2 * r}"), pen)
    return union(path, loop)


@caps("Þ")
def _(k):
    p = k.g("P")
    x0, x1 = k.stem(p, 0.25)
    h = k.H - k.b
    if k.style == "ornate":
        bowl = clip(p, x0=(x0 + x1) / 2)
    else:
        bowl = clip(p, x0=(x0 + x1) / 2, y0=k.y(0.3))
        bowl = subtract(bowl, rect(-1e4, -1e4, x1 + 0.02 * h, k.y(0.33)))
    drop = 0.17 * h
    if k.style == "ink":
        # its P is nearly all bowl, so the bowl is made smaller to show the stem above it
        x, _, right, _ = bowl.bounds
        return union(k.post((x0 + x1) / 2, k.b, k.H), fit(bowl, x, k.y(0.18), right, k.y(0.78))), k.w("P")
    if k.style in ("serif", "wedge"):
        post = k.g("I")
        i0, i1 = k.stem(post)
        post = move(post, x0 - i0)
    else:
        post = clip(p, x1=x1)
    return union(post, move(bowl, 0, -drop)), k.w("P")


def level(k, path, x, end, y):
    """Fills the dip between the corner of a stem at x and the bowl beside it, up to where that reaches the line y."""
    up = y > k.y(0.5)
    step = (end - x) / 80
    for i in range(1, 80):
        rows = spans(path, x + i * step, 0)
        if rows and (rows[-1][1] >= y if up else rows[0][0] <= y):
            edge, t = x + i * step, 0.8 * k.T
            return rect(min(x, edge), y - t if up else y, max(x, edge), y if up else y + t)
    return None


@caps("Œ")
def _(k):
    return ligature_oe(k)


def ornate_arms(k, edge):
    """The rod and arms of the ornate E, set beside a stem whose straight right side is at `edge`.

    Returns them with the middle of the rod, its foot, the foot of the stem of E, and how far E moved.
    """
    parts = contours(k.g("E"))
    arms = max(parts, key=lambda c: c.bounds[2])
    stem = max((c for c in parts if c is not arms), key=lambda c: abs(c.area))
    shift = edge - stem.bounds[2]
    rod = spans(arms, k.y(0.45))[0]
    return move(arms, shift), sum(rod) / 2 + shift, arms.bounds[1], stem.bounds[1], shift


def ligature_oe(k):
    o, e = k.g("O"), k.g("E")
    x0, x1 = k.stem(e, 0.3)
    if k.style == "ornate":
        # the right side of O is the stem of E, cut straight where the rod stands
        left, right = max(spans(o, k.y(0.52)), key=lambda s: (s[1] - s[0]) * (s[0] > center(o)[0]))
        edge = left + 0.57 * (right - left)
        arms, rod, *_, shift = ornate_arms(k, edge)
        shadow = max(contours(o), key=lambda c: c.bounds[2])  # the hairline around the letter
        inside = [c for c in contours(o) if c is not shadow and c.bounds != shadow.bounds]
        body = clip(combine(*inside), x1=edge)
        return union(body, clip(shadow, x1=rod, y0=k.y(0.5)), arms), k.w("E") + shift
    ox0, _, ox1, _ = o.bounds
    at = ox1 - 0.24 * (ox1 - ox0) - (x1 - x0) / 2
    e = move(e, at - x0)
    if k.style in ("serif", "wedge"):
        e = subtract(e, rect(-1e4, -1e4, at, 1e4))
    path = union(clip(o, x1=at + 0.6 * k.S), e)
    middle = (ox0 + ox1) / 2
    return union(path, level(k, path, at + 1, middle, e.bounds[1]), level(k, path, at + 1, middle, e.bounds[3])), k.w("E") + at - x0


@caps("Æ")
def _(k):
    a, e = k.g("A"), k.g("E")
    x0, x1 = k.stem(e, 0.3)
    if k.style == "ornate":
        # one stem for both: that of A, its right side straight like that of E, with a new foot
        h, cut = k.H - k.b, k.y(0.32)
        (hair0, hair1), (left, edge) = spans(a, k.y(0.45))[-2:]
        arms, rod, low, foot, shift = ornate_arms(k, edge)
        body = subtract(clip(a, x1=edge), rect(hair0 - 0.05 * h, -1e4, 1e4, cut))
        left = spans(a, cut)[-1][0]
        toe = outline(parse(f"M {left} {cut + 1} L {edge} {cut + 1} L {edge} {foot} C {edge - 0.012 * h} {foot + 0.09 * h} {left} {foot + 0.12 * h} {left} {cut + 1}"))
        x, t = (hair0 + hair1) / 2, hair1 - hair0
        hair = stroke(parse(f"M {x} {cut + 1} C {x} {foot + 0.06 * h} {x + 0.035 * h} {low + 0.03 * h} {rod} {low + 0.012 * h}"), Nib(t, t))
        side = rect(edge - 0.02 * h, cut, edge, k.y(0.86))  # that of A bends a little
        return union(body, side, toe, hair, arms), k.w("E") + shift
    crown = ink_band(a, k.y(0.9), k.H)
    at = (crown[0] + crown[1]) / 2 + 0.05 * (a.bounds[2] - a.bounds[0])
    e = move(e, at - x0)
    e = subtract(e, rect(-1e4, k.y(0.0) - 1, at, k.y(0.9)))
    left = subtract(a, rect(at + 0.5 * k.S, -1e4, 1e4, 1e4))
    return union(left, e, rect(at - 0.02 * k.H, k.H - k.T, x1 + at - x0, k.H)), k.w("E") + at - x0


@caps("ẞ")
def _(k):
    w = {"wedge": 1.45, "sans": 0.88}.get(k.style, 0.95) * k.Ow
    s = k.S / 2
    x, full, foot = s + (0.75 * k.S if k.style == "serif" else 0), 1, None
    if k.style == "serif":
        if k.source.config.bold:
            # less room inside: a wider letter and lighter bowls
            w, full = 1.06 * w, 0.85
        h = k.g("H")
        x0, x1 = k.stem(h)
        left = h.bounds[0]
        x, foot = (x0 + x1) / 2 - left, move(clip(h, y1=k.y(0.3), x1=x1), -left)
    elif k.style != "ornate":
        foot = k.serif(x, k.b)
        foot = foot and clip(foot, x1=x)
    fold = 0.56
    # the bar runs to the middle of the diagonal
    y0, y1 = k.y(fold) - 0.27 * (k.H * 1.02 - k.y(fold)), k.H * 1.02 + 0.635 * (k.H * 1.02 - k.y(fold))
    bar = 0.9 * w if k.style == "ink" else (0.46 + 0.705 * (k.H - k.T / 2 - y0) / (y1 - y0)) * w
    end = 0.5 if k.style == "serif" and k.source.config.bold else 0.44
    body = [
        tuple_stroke(k, f"M {x} {k.b + (s if k.nib.cap == 'round' else 0)} L {x} {k.y(0.62)} C {x} {k.y(0.9)} {x + 0.18 * w} {k.H - k.T / 2} {0.55 * w} {k.H - k.T / 2} L {bar} {k.H - k.T / 2}"),
        stroke(parse(f"M {0.86 * w} {k.H - k.T / 2} L {0.55 * w} {k.y(fold)}"), Nib(0.7 * k.S, max(k.T, 0.5 * k.S), "round")) if k.style == "ink" else
        clip(stroke(parse(f"M {1.165 * w} {k.H * 1.02 + 0.5 * 1.27 * (k.H * 1.02 - k.y(fold))} L {0.46 * w} {k.y(fold) - 0.27 * (k.H * 1.02 - k.y(fold))}"), Nib(0.7 * k.S, max(k.T, 0.5 * k.S), k.nib.cap)), y0=k.y(fold + 0.01) - 0.3 * full * k.T, y1=k.H),
        tuple_stroke(k, f"M {0.54 * w} {k.y(fold + 0.01)} C {0.86 * w} {k.y(0.6)} {w} {k.y(0.46)} {w} {k.y(0.27)} C {w} {k.y(0.08)} {0.84 * w} {k.b + k.T / 2} {0.66 * w} {k.b + k.T / 2} C {(end + 0.12) * w} {k.b + k.T / 2} {(end + 0.05) * w} {k.b + k.T / 2 + 0.02 * k.H} {end * w} {k.b + k.T / 2 + 0.065 * k.H}", [0.6 * full, full, full, 0.8 * full]),
        foot,
    ]
    return k.seat(union(*body), k.sb)


@caps("Ꞵ")
def _(k):
    path = k.g("B")
    x0, x1 = k.stem(path)
    if k.style in ("serif", "wedge"):
        path = subtract(path, rect(-1e4, -1e4, x0, k.y(0.3 if k.style == "serif" else 0.1)))
    x, low = (x0 + x1) / 2, k.b - 0.25 * (k.H - k.b)
    if k.style == "ornate":
        # the stem tapers to its point further down
        u, cut = k.H - k.b, k.y(0.21)
        s0, s1 = next(s for s in spans(path, cut) if s[1] - s[0] > 0.04 * u and s[1] > x)
        return union(path, outline(parse(f"M {s0} {cut} C {s0 + 0.03 * u} {k.y(0.12)} {s1 - 0.085 * u} {k.y(0.04)} {s1 - 0.075 * u} {k.y(-0.06)} C {s1 - 0.07 * u} {k.y(-0.14)} {s1 - 0.045 * u} {k.y(-0.2)} {x1} {k.y(-0.28)}"
                                        f" L {x1} {k.y(0.3)} L {x1 - 0.02 * u} {k.y(0.3)} L {s0} {cut}"))), k.w("B")
    return union(path, k.post(x, low, k.y(0.3)) if k.style == "ink" else rect(x0, low, x1, k.y(0.3))), k.w("B")


@caps("Ꭓ", "Χ")
def _(k):
    path = k.g("X")
    x0, y0, x1, y1 = path.bounds
    return fit(path, x0, k.b - 0.22 * (k.H - k.b), x1, y1), k.w("X")


CAPS["Χ"] = lambda k: (k.g("X"), k.w("X"))


@caps("Ꞷ")
def _(k):
    w = 1.15 * k.Dw
    pen = "M .2 1 C .06 .86 0 .66 0 .42 C 0 .14 .1 0 .25 0 C .42 0 .5 .16 .5 .36 L .5 .7"
    right = "M .8 1 C .94 .86 1 .66 1 .42 C 1 .14 .9 0 .75 0 C .58 0 .5 .16 .5 .36"
    return k.seat(k.draw(w, pen, right), k.sb)


@caps("Ɤ")
def _(k):
    w = 0.86 * k.Dw
    return k.seat(k.draw(w, "M .5 0 C .76 0 .86 .1 .86 .24 C .86 .4 .7 .5 .5 .56 C .3 .5 .14 .4 .14 .24 C .14 .1 .24 0 .5 0",
        ("M .5 .56 C .24 .66 .1 .8 .04 1", dict(nib=k.thin, clip=True)), ("M .5 .56 C .76 .66 .9 .8 .96 1", dict(nib=k.thin, clip=True))), k.sb)


@caps("ƛ", "Ƛ", "Ꟙ")
def _(k):
    path, w = CAPS["Ʌ"](k)
    x0, _, x1, _ = path.bounds
    h = k.H - k.b
    c = (x0 + x1) / 2
    return union(path, k.slash(c - 0.24 * h, k.y(0.62), c + 0.2 * h, k.y(0.86))), w


@caps("Ꞓ", "ʗ")
def _(k):
    path = k.g("C")
    x0, x1 = k.stem(path, 0.5, 0)
    r = 0.24 * k.Ow
    return widen(k, union(path, k.bar(x0 - 0.4 * r, x1 + r, k.y(0.5))), k.w("C"))


@caps("ĸ")
def _(k):
    return k.g("K"), k.w("K")


@caps("Ỻ")
def _(k):
    path = k.g("L")
    left = clip(path, x1=k.stem(path)[1])
    x0, x1 = k.stem(path)
    step = 1.9 * k.S + 0.02 * k.H
    if k.style in ("serif", "wedge"):
        # an I whose serifs run on into those of L
        left = k.g("I")
        i0, _ = k.stem(left)
        left = fit(left, left.bounds[0] + x0 - i0, path.bounds[1], left.bounds[2] + x0 - i0, path.bounds[3])
        step = left.bounds[2] - path.bounds[0] + (-0.02 if k.style == "serif" else 0.045) * k.H
    if k.style == "ink":
        # the left stem of its H, which stands apart in the capitals
        cap = k.source.cap
        left = min(contours(cap.g("H")), key=lambda c: c.bounds[0])
        left = scale(left, k.S / cap.S, 1)
        left = fit(left, path.bounds[0], k.b, path.bounds[0] + left.bounds[2] - left.bounds[0], k.H)
    return union(left, move(path, step)), k.w("L") + step


@caps("Ỽ")
def _(k):
    k.g("V")
    return k.seat(k.draw(0.9 * k.Dw, "M .0 1 C -.02 .5 .1 0 .5 0 C .8 0 1 .14 1 .36 C 1 .56 .8 .66 .56 .62"), k.sb)


@caps("Ỿ")
def _(k):
    """The Welsh y: its foot curls up into a loop."""
    path = k.g("Y")
    x0, x1 = k.stem(path, 0.2)
    if k.style in ("serif", "wedge"):
        path = strip_foot(k, path, x0, x1, k.y(0.14))
        path = union(path, rect(x0, k.b, x1, k.y(0.16)))
    return widen(k, foot_loop(k, path, x0, x1, k.b), k.w("Y"))


def foot_loop(k, path, x0, x1, y):
    """The upright x0..x1 curls to the left at its foot and comes round into itself."""
    h = k.H - k.b
    c, w = (x0 + x1) / 2, x1 - x0
    # a heavy upright makes a lighter, wider loop
    t = max(k.T, 0.5 * w) if w < 0.18 * h else max(k.T * 0.9, 0.3 * w)
    pen = Nib(max((0.8 if w < 0.18 * h else 0.6) * w, t), t, k.nib.cap)
    r, b = 0.17 * h if w < 0.18 * h else 0.12 * h + 0.36 * w, y + t / 2
    path = subtract(path, rect(x0 - 0.35 * h, -1e4, x1 + 0.35 * h, y + 0.25 * h))
    spec = (f"M {c} {y + 0.34 * h} L {c} {y + 0.25 * h} C {c} {y + 0.11 * h} {c - 0.4 * r} {b} {c - 0.95 * r} {b} C {c - 1.6 * r} {b} {c - 2 * r} {b + 0.4 * r} {c - 2 * r} {b + 0.8 * r} "
            f"C {c - 2 * r} {b + 1.25 * r} {c - 1.55 * r} {b + 1.5 * r} {c - 1.1 * r} {b + 1.45 * r} C {c - 0.6 * r} {b + 1.4 * r} {c - 0.2 * r} {b + 1.1 * r} {c} {b + 0.75 * r}")
    return union(path, stroke(parse(spec), pen, [w / pen.thick, w / pen.thick, 0.95, 0.95, 0.9, 0.6]))


@caps("Ɡ")
def _(k):
    return k.g("G"), k.w("G")


@caps("Ƃ")
def _(k):
    w = 0.86 * k.Dw
    path = union(k.post(k.S / 2, k.b, k.H), k.draw(w, "M .0 1 L .85 1", "M 0 .56 C .4 .6 1 .66 1 .3 C 1 .04 .7 0 0 0"))
    if k.style in ("serif", "wedge"):
        # as wide as its own top stroke, with the serifs of the face
        far = k.S / 2 + 0.85 * (w - k.S)
        path = union(path, beak(k, far, k.H, 1), clip(k.serif(k.S / 2, k.H, up=True), x1=k.S / 2), clip(k.serif(k.S / 2, k.b), x1=k.S / 2))
    return k.seat(path, k.sb)


@caps("Ƌ")
def _(k):
    path, w = CAPS["Ƃ"](k)
    return mirror(path), w


@caps("ƫ")
def _(k):
    path = k.g("T")
    h = k.H - k.b
    x0, x1 = k.stem(path)
    t = max(k.T, 0.42 * k.S)
    if k.style in ("serif", "wedge"):
        path = subtract(path, rect(x1, -1e4, 1e4, k.y(0.3)))
    return widen(k, palatal(k, path, x1 - 0.5 * k.S, k.b + t / 2, t, x1 + 0.26 * h, k.b - 0.27 * h), k.w("T"))


@caps("Ɋ")
def _(k):
    o = k.g("O")
    c = o.bounds[2] - 0.35 * k.S
    h = k.H - k.b
    path = union(o, k.post(c, k.y(0.0), k.H), tail(k, c - k.S / 2, c + k.S / 2, k.y(0.1), k.b - 0.26 * h, 0.24 * h, side=1))
    return path, path.bounds[2] + 0.5 * k.sb


CAPS["ẜ"] = lambda k: slashed(k, "S", inset=0.02)
CAPS["ẝ"] = lambda k: through(k, "S", 0.5)


@caps("ẟ")
def _(k):
    top = k.H if k.kind != "lc" else k.asc
    return k.seat(k.draw(min(0.86 * k.Dw, 0.88 * (top - k.b)), ("M .86 .92 C .7 1.02 .24 1.05 .24 .84 C .24 .66 1 .68 1 .32 C 1 .1 .8 0 .5 0 C .2 0 0 .1 0 .31 C 0 .52 .3 .66 .62 .62", dict(profile=[0.7, 0.72, 1, 1, 0.7] if k.source.config.bold else [0.8, 0.9, 1, 1, 0.7])), top=top), k.sb)


# --- lowercase ------------------------------------------------------------------------


def stem_of(k, path, y, side=0):
    found = [s for s in spans(path, y) if s[1] - s[0] > 0.45 * k.S]
    x0, x1 = found[side]
    if x1 - x0 > 1.7 * k.S:
        x0, x1 = (x0, x0 + k.S) if side == 0 else (x1 - k.S, x1)
    return x0, x1


def dotless(k, letter):
    path = k.g(letter)
    keep = [c for c in contours(path) if c.bounds[1] < 0.96 * k.H]
    return combine(*keep), k.w(letter)


LOWER["ı"] = CAPS["ı"] = lambda k: dotless(k, "i") if k.kind == "lc" else (k.g("I"), k.w("I"))
LOWER["ȷ"] = CAPS["ȷ"] = lambda k: dotless(k, "j") if k.kind == "lc" else (k.g("J"), k.w("J"))


def f_top(k):
    """The hooked top of f, its stem centred on x=0, cut just above the crossbar."""
    path = k.g("f")
    cut = k.H + 0.07 * k.asc
    x0, x1 = stem_of(k, path, cut + 1)
    return move(clip(path, y0=cut), -(x0 + x1) / 2), cut, x1 - x0


def j_tail(k):
    """The tail of j, its stem centred on x=0, cut below the serif."""
    path, _ = dotless(k, "j")
    cut = 0.2 * k.H
    x0, x1 = stem_of(k, path, cut)
    return move(clip(path, y1=cut), -(x0 + x1) / 2), cut, x1 - x0


def with_f_top(k, path, x0, x1, squash=1.0):
    top, cut, w = f_top(k)
    c, width = (x0 + x1) / 2, x1 - x0
    top = affine(top, a=1, d=squash, e=c, f=cut * (1 - squash))
    body = subtract(path, rect(x0 - 1.6 * k.S, cut, x1 + 1.6 * k.S, 1e4))
    joint = polygon([(c - width / 2, k.H * 0.8), (c + width / 2, k.H * 0.8), (c + w / 2, cut + 1), (c - w / 2, cut + 1)])
    return union(body, joint, top)


def with_j_tail(k, path, x0, x1, side=-1, reach=1.0, clear=True, weld=True):
    bottom, cut, w = j_tail(k)
    c, width = (x0 + x1) / 2, x1 - x0
    top = (c - width / 2, c + width / 2)
    if k.style == "ornate":  # its stems are not quite straight
        run = min(spans(path, cut * 1.6 + 1), key=lambda s: abs((s[0] + s[1]) / 2 - c))
        top = run if abs((run[0] + run[1]) / 2 - c) < 0.3 * width and run[1] - run[0] < 1.3 * width else top
    if k.style == "ornate" and width > w:  # as heavy as the stem it goes on from
        reach, w = reach * width / w, width
    bottom = affine(bottom, a=-side * reach, e=c)
    r = 0.85 * k.S if k.style == "serif" else 0.1 * k.S
    if clear:
        path = subtract(path, rect(x0 - r, -1e4, x1 + r, cut * 0.75))
    # a little of the old stem stays, so that no hairline shows between a bowl and the new one
    low = min(0.0, cut * 1.6 - 1) - 0.04 * k.H
    path = subtract(path, rect(x0 - 0.5, -1e4, x1 + 0.5, low), rect(x0 + 2, low - 1, x1 - 2, cut * 1.6 - 1))
    joint = polygon([(top[0], cut * 1.6), (top[1], cut * 1.6), (c + w / 2, cut - 1), (c - w / 2, cut - 1)])
    # weld bowls to the new stem: they stopped a hair short of it
    strip = lambda left, right: rect(left, -0.04 * k.H, right, cut * 1.6 if cut > 0 else 0.3 * k.H)
    welds = (intersect(move(path, 1.5), strip(x0 - 1.5, x0 + 2)), intersect(move(path, -1.5), strip(x1 - 2, x1 + 1.5))) if weld else ()
    return union(path, *welds, joint, bottom)


def lbar(k, letter, height, side=0, left=0.95, right=0.95, path=None):
    path = path if path is not None else k.g(letter)
    x0, x1 = stem_of(k, path, height, side)
    r = max(k.S, 0.17 * k.H)
    return widen(k, union(path, k.bar(x0 - left * r, x1 + right * r, height)), k.w(letter))


ASC_BAR = lambda k: k.H + 0.5 * (k.asc - k.H)


def high_bar(k):
    """Midway between the bowl and the head serif of an ascender."""
    head = 1.9 * k.T if k.style == "serif" else 0.0
    return (k.H + 0.02 * k.H + k.asc - head) / 2



LOWER["đ"] = lambda k: lbar(k, "d", high_bar(k), -1, 1.5, 0.7)
LOWER["ħ"] = lambda k: lbar(k, "h", high_bar(k), 0, 0.7, 1.5)
LOWER["ƀ"] = lambda k: lbar(k, "b", high_bar(k), 0, 0.7, 1.5)
LOWER["ƚ"] = lambda k: lbar(k, "l", 0.5 * k.asc)
LOWER["ŧ"] = lambda k: lbar(k, "t", 0.5 * k.H)
LOWER["ɨ"] = lambda k: lbar(k, "i", 0.5 * k.H)
LOWER["ɉ"] = lambda k: lbar(k, "j", 0.5 * k.H)
LOWER["ɍ"] = lambda k: lbar(k, "r", 0.42 * k.H)
LOWER["ᵽ"] = lambda k: lbar(k, "p", 0.5 * k.H, right=0.6)
LOWER["ʉ"] = lambda k: through(k, "u", 0.5)
LOWER["ɏ"] = lambda k: through(k, "y", 0.3, over=0.14)
LOWER["ɇ"] = lambda k: slashed(k, "e", inset=0.05, top=k.H, thickness=slim(k))
LOWER["ⱥ"] = lambda k: slashed(k, "a", inset=0.05, top=k.H, thickness=slim(k))
LOWER["ȼ"] = lambda k: slashed(k, "c", inset=0.05, top=k.H, thickness=slim(k))
LOWER["ⱦ"] = lambda k: slashed(k, "t", inset=0.05, thickness=slim(k))
LOWER["ø"] = lambda k: slashed(k, "o", inset=0.08, top=k.H)
for _char, _letter in zip("ꞡꞣꞥꞧꞩ", "gknrs"):
    LOWER[_char] = lambda k, letter=_letter: oblique(k, letter)
LOWER["ꟍ"] = lambda k: slashed(k, "s", inset=0.02, top=k.H)
LOWER["ꞹ"] = lambda k: slashed(k, "u", inset=0.05, top=k.H)
LOWER["ɵ"] = CAPS["Ɵ"]
LOWER["ƶ"] = CAPS["Ƶ"]
LOWER["ꟈ"] = lambda k: lbar(k, "d", 0.5 * k.H, -1, 0.9, 0.0)


@lower("θ")
def _(k):
    o = k.g("O")
    x0, _, x1, _ = o.bounds
    path = fit(o, x0, -0.02 * k.H, x0 + 0.94 * (x1 - x0), k.asc)
    a0, _, a1, _ = path.bounds
    return union(path, rect(a0 + 0.4 * k.S, k.asc / 2 - k.T / 2, a1 - 0.4 * k.S, k.asc / 2 + k.T / 2)), k.w("O") - 0.06 * (x1 - x0)


@lower("ł")
def _(k):
    path = k.g("l")
    x0, x1 = stem_of(k, path, 0.5 * k.asc)
    r = max(0.95 * k.S, 0.2 * k.H)
    y = 0.52 * k.asc
    return widen(k, union(path, k.slash(x0 - r, y - 0.17 * k.H, x1 + r, y + 0.17 * k.H)), k.w("l"))


@lower("ⱡ")
def _(k):
    path = k.g("l")
    x0, x1 = stem_of(k, path, 0.5 * k.asc)
    r, d = 0.2 * k.H, max(1.05 * k.bar_t, 0.09 * k.H)
    return widen(k, union(path, *(k.bar(x0 - r, x1 + r, 0.52 * k.asc + s * d) for s in (-1, 1))), k.w("l"))


@lower("ɫ")
def _(k):
    path = k.g("l")
    x0, x1 = stem_of(k, path, 0.5 * k.asc)
    return widen(k, tilde_through(k, path, (x0 + x1) / 2, 0.5 * k.asc, (x1 - x0) + 0.5 * k.H), k.w("l"))


@lower("ɬ")
def _(k):
    path = k.g("l")
    x0, x1 = stem_of(k, path, 0.5 * k.asc)
    return widen(k, belt(k, path, x0, x1, 0.42 * k.asc, 0.26 * k.H), k.w("l"))


@lower("ǥ")
def _(k):
    path = k.g("g")
    y = 0.42 * k.desc
    band = ink_band(path, y - k.bar_t, y + k.bar_t)
    c, r = band[1] - 0.12 * k.H, 0.24 * k.H
    return widen(k, union(path, k.bar(c - r, c + r, y)), k.w("g"))


def topbar(k, path, x0, x1, side):
    """A bar on the head of an ascender, in place of its flag."""
    t = max(k.T, 0.8 * k.bar_t)
    # a new, square head from just above the bowl
    cut = 1.1 * k.H
    stem = stem_of(k, path, cut, 0 if side == 1 else -1)
    path = subtract(path, rect(stem[0] - 1.6 * k.S, cut, stem[1] + 1.6 * k.S, 1e4))
    end = x1 if side == 1 else x0
    shape = union(path, rect(stem[0], cut - 1, stem[1], k.asc), k.bar(stem[0], end, k.asc - t / 2, t) if side == 1 else k.bar(end, stem[1], k.asc - t / 2, t))
    return union(shape, beak(k, end, k.asc, side, size=0.2)) if k.style == "serif" else shape


@lower("ƃ")
def _(k):
    path = k.g("b")
    x0, x1 = stem_of(k, path, min(ASC_BAR(k), 1.1 * k.H))
    return topbar(k, path, (x0 + x1) / 2, x1 + 0.72 * k.Ow, 1), k.w("b")


@lower("ƌ")
def _(k):
    path = k.g("d")
    x0, x1 = stem_of(k, path, min(ASC_BAR(k), 1.1 * k.H), -1)
    return topbar(k, path, x0 - 0.72 * k.Ow, (x0 + x1) / 2, -1), k.w("d")


@lower("ƫ")
def _(k):
    path = k.g("t")
    x0, x1 = k.stem(path, 0.5)
    w, c = x1 - x0, (x0 + x1) / 2
    path = subtract(path, rect(x0 - 0.6 * k.S, -1e4, 1e4, 0.42 * k.H))
    pen = Nib(w, max(k.T, 0.45 * k.S), k.nib.cap)
    t, right = pen.thin / 2, x1 + 0.36 * k.H - 0.33 * w
    start, middle, end = 0.44 * k.H, -0.17 * k.H, -0.37 * k.H + pen.thin / 2
    level = c + 0.55 * (right - c)
    spec = (f"M {c} {start} L {c} {0.34 * k.H} C {c} {0.1 * k.H} {c + 0.3 * (level - c)} {t} {level} {t}"
            f" C {level + 0.6 * (right - level)} {t} {right} {t - 0.4 * (t - middle)} {right} {middle}"
            f" C {right} {end + 0.4 * (middle - end)} {level + 0.45 * (right - level)} {end} {level - 0.3 * (right - level)} {end + 0.02 * k.H}")
    return widen(k, union(path, stroke(parse(spec), pen, [1, 1, 1, 0.52 if k.source.config.bold else 0.66, 1], caps=("butt", pen.cap))), k.w("t"))


@lower("ɋ")
def _(k):
    path = k.g("q")
    x0, x1 = stem_of(k, path, 0.5 * k.desc, -1)
    path = clip(path, y0=min(-0.05 * k.H, -k.T))
    path = subtract(path, rect(x0 - 0.1, -1e4, x1 + 0.1, 0.12 * k.H))
    return widen(k, with_j_tail(k, path, x0, x1, side=1, clear=False), k.w("q"))


@lower("ẜ")
def _(k):
    path, w = LOWER["ſ"](k)
    x0, x1 = stem_of(k, path, 0.5 * k.H)
    r = 0.2 * k.H
    return widen(k, union(path, k.slash(x0 - r, 0.32 * k.H, x1 + r, 0.62 * k.H)), w)


@lower("ẝ")
def _(k):
    path, w = LOWER["ſ"](k)
    x0, x1 = stem_of(k, path, 0.5 * k.H)
    r = 0.2 * k.H
    return widen(k, union(path, k.bar(x0 - r, x1 + r, k.H - k.bar_t / 2)), w)


LOWER["ẟ"] = lambda k: CAPS["ẟ"](k)
LOWER["ɓ"] = lambda k: ascender_hooked(k, "b")
LOWER["ɗ"] = lambda k: ascender_hooked(k, "d", -1)
LOWER["ɦ"] = lambda k: ascender_hooked(k, "h")
LOWER["ƙ"] = lambda k: ascender_hooked(k, "k")
LOWER["ƭ"] = lambda k: hooked_t(k)


def ascender_hooked(k, letter, side=0):
    path = k.g(letter)
    # just above the bowl, clear of the head serif
    x0, x1 = stem_of(k, path, min(ASC_BAR(k), 1.1 * k.H), side)
    # the hook may reach over the next letter as far as that of f does
    return widen(k, with_f_top(k, path, x0, x1), k.w(letter), right=min(k.w("f") - k.g("f").bounds[2], 0.25 * k.sb) - 0.06 * k.H)


def hooked_t(k):
    path = k.g("t")
    x0, x1 = stem_of(k, path, 0.5 * k.H)
    return widen(k, with_f_top(k, path, x0, x1), k.w("t"))


@lower("ƥ")
def _(k):
    path = k.g("p")
    x0, x1 = stem_of(k, path, 0.5 * k.H)
    return widen(k, with_f_top(k, path, x0, x1), k.w("p"))


def single_storey_g(k):
    path = k.g("q")
    x0, x1 = stem_of(k, path, 0.5 * k.desc, -1)
    path = clip(path, y0=min(-0.05 * k.H, -k.T))
    path = subtract(path, rect(x0 - 0.1, -1e4, x1 + 0.1, 0.12 * k.H))
    return with_j_tail(k, path, x0, x1, clear=False), x0, x1


@lower("ɡ")
def _(k):
    return single_storey_g(k)[0], k.w("q")


@lower("ɠ")
def _(k):
    path, x0, x1 = single_storey_g(k)
    path = with_f_top(k, path, x0, x1, squash=0.8)
    if k.style == "ornate":  # the shoulder of q falls away under it
        low, high = spans(path, 0.7 * k.H)[-1][1], max(spans(path, v / 100 * k.H)[-1][1] for v in range(82, 91))
        path = union(path, polygon([(x0 + 1, 0.7 * k.H), (low, 0.7 * k.H), (high, 0.84 * k.H), (high, 0.855 * k.H), (x0 + 1, 0.855 * k.H)]))
    return widen(k, path, k.w("q"))


LOWER["ƈ"] = lambda k: top_hooked(k, "c")


def lc_arm_hooked(k, letter):
    return arm_hooked(k, letter)


LOWER["ƴ"] = lambda k: lc_arm_hooked(k, "y")
LOWER["ⱳ"] = lambda k: lc_arm_hooked(k, "w")


@lower("ŋ")
def _(k):
    path = k.g("n")
    x0, x1 = stem_of(k, path, 0.35 * k.H, -1)
    return with_j_tail(k, path, x0, x1), k.w("n")


@lower("ɲ")
def _(k):
    path = k.g("n")
    x0, x1 = stem_of(k, path, 0.35 * k.H, 0)
    return widen(k, with_j_tail(k, path, x0, x1), k.w("n"))


@lower("ƞ")
def _(k):
    path = k.g("n")
    x0, x1 = stem_of(k, path, 0.35 * k.H, -1)
    if k.style == "serif":
        path = subtract(path, rect(x0 - 0.85 * k.S, -1e4, x1 + 0.85 * k.S, 0.15 * k.H), rect(x0 - 0.1 * k.S, -1e4, 1e4, 0.35 * k.H))
    leg = k.post((x0 + x1) / 2, k.desc, 0.4 * k.H) if k.style == "ink" else rect(x0, k.desc, x1, 0.36 * k.H)
    return union(path, leg), k.w("n")


def lc_right_tail(k, letter, side, y=0.35):
    path = k.g(letter)
    x0, x1 = stem_of(k, path, y * k.H, side)
    if letter == "t":
        path = union(clip(path, y0=y * k.H), rect(x0, 0.3 * k.H, x1, y * k.H + 1))
    elif letter == "d":
        path = subtract(path, rect(x1 - 0.02 * k.S, -1e4, 1e4, 0.18 * k.H))
    return widen(k, with_j_tail(k, path, x0, x1, side=1, clear=letter not in "td", weld=letter not in "tr"), k.w(letter))


LOWER["ɖ"] = lambda k: lc_right_tail(k, "d", -1)
LOWER["ʈ"] = lambda k: lc_right_tail(k, "t", 0, 0.5)
LOWER["ɽ"] = lambda k: lc_right_tail(k, "r", 0)


@lower("ƒ")
def _(k):
    path = k.g("f")
    x0, x1 = stem_of(k, path, 0.5 * k.H)
    return widen(k, with_j_tail(k, path, x0, x1), k.w("f"))


@lower("ſ")
def _(k):
    f = k.g("f")
    x0, x1 = stem_of(k, f, 0.5 * k.H)
    foot = clip(f, y1=0.6 * k.H)
    path = union(foot, rect(x0, 0.5 * k.H, x1, 0.8 * k.H))
    path = with_f_top(k, path, x0, x1)
    if k.style == "serif":
        path = union(path, polygon([(x0 + 1, k.H - 1.2 * k.T), (x0 - 0.75 * k.S, k.H - 1.0 * k.T), (x0 - 0.75 * k.S, k.H - 0.2 * k.T), (x0 + 1, k.H)]))
    return path, k.w("f")


@lower("ʃ")
def _(k):
    f = k.g("f")
    x0, x1 = stem_of(k, f, 0.5 * k.H)
    path = with_f_top(k, rect(x0, 0.2 * k.H, x1, k.H), x0, x1)
    path = with_j_tail(k, path, x0, x1, clear=False)
    return k.seat(path, -0.02 * k.H, -0.02 * k.H)


LOWER["ɔ"] = lambda k: turned(k, "c")
LOWER["ə"] = LOWER["ǝ"] = lambda k: turned(k, "e") if k.style != "ornate" else CAPS["Ə"](k)
LOWER["ʌ"] = lambda k: turned(k, "v")
LOWER["ɯ"] = lambda k: turned(k, "m")
LOWER["ɐ"] = lambda k: turned(k, "a")
LOWER["ʍ"] = lambda k: turned(k, "w")
LOWER["ɹ"] = lambda k: turned(k, "r")
LOWER["ƨ"] = lambda k: mirrored(k, "s")
LOWER["ɘ"] = lambda k: mirrored(k, "e")


def drop_turned(k, letter):
    """Turn an ascending letter so its ascender hangs below the line."""
    path = k.g(letter)
    out = affine(path, a=-1, d=-1, e=k.w(letter), f=k.H)
    return out, k.w(letter)


LOWER["ɥ"] = lambda k: drop_turned(k, "h")
LOWER["ʇ"] = lambda k: drop_turned(k, "t")
LOWER["ʞ"] = lambda k: drop_turned(k, "k")
LOWER["ʎ"] = lambda k: drop_turned(k, "y")


@lower("λ", "ꟛ")
def _(k):
    # y upside down is a lambda, bar the serifs
    pen = Nib(0.95 * k.S, 0.85 * k.S, k.nib.cap)
    thin = Nib(0.7 * k.S, max(k.T, 0.6 * k.S), k.nib.cap)
    w = 0.98 * k.Ow
    v = 0.58 * k.asc
    path = union(
        stroke(parse(f"M {-0.02 * w} {k.asc - 0.75 * k.T} C {0.16 * w} {k.asc - 0.55 * k.T} {0.254 * w} {0.86 * k.asc} {0.34 * w} {0.74 * k.asc} L {0.976 * w} {-0.1 * k.asc}"), pen, [0.7, 1, 1]),
        stroke(parse(f"M {0.0596 * w} {-0.1 * k.asc} L {0.47 * w} {v}"), thin),
    )
    return k.seat(clip(path, y0=0), 0.4 * k.sb)


@lower("ƛ")
def _(k):
    path, w = LOWER["λ"](k)
    x0, x1 = spans(path, 0.78 * k.asc)[0]
    c = (x0 + x1) / 2
    return union(path, k.slash(c - 0.24 * k.H, 0.7 * k.asc, c + 0.26 * k.H, 0.9 * k.asc)), w


@lower("ɛ")
def _(k):
    return CAPS["Ɛ"](k)


LOWER["ɜ"] = lambda k: CAPS["Ɜ"](k)


@lower("ʒ")
def _(k):
    return k.seat(ezh(k, k.desc, k.H, 0.86 * k.Ow), 0.5 * k.sb)


@lower("ƹ")
def _(k):
    return k.seat(mirror(ezh(k, k.desc, k.H, 0.86 * k.Ow)), 0.5 * k.sb)


LOWER["ƽ"] = lambda k: CAPS["Ƽ"](k)
LOWER["ƅ"] = lambda k: CAPS["Ƅ"](k)


@lower("ɣ")
def _(k):
    return k.seat(gamma(k, k.desc, k.H, 0.98 * k.Ow), 0.3 * k.sb)


@lower("ɤ")
def _(k):
    return CAPS["Ɤ"](k)


@lower("ɩ")
def _(k):
    return CAPS["Ɩ"](k)


LOWER["ʊ"] = lambda k: CAPS["Ʊ"](k)
LOWER["ʋ"] = lambda k: CAPS["Ʋ"](k)
LOWER["ȣ"] = lambda k: ou_lower(k)


def ou_lower(k):
    w = 0.92 * k.Ow
    return k.seat(k.draw(w, "M .5 0 C .82 0 1 .16 1 .34 C 1 .54 .78 .64 .5 .64 C .22 .64 0 .54 0 .34 C 0 .16 .18 0 .5 0",
        ("M .17 1.05 C .15 .84 .26 .645 .5 .645 C .74 .645 .85 .84 .83 1.05", dict(nib=k.thin, clip=True)), top=k.asc * 0.95), k.sb)


@lower("ʔ")
def _(k):
    return k.seat(glottal(k, 0, k.asc, 0.78 * k.Ow), 0.8 * k.sb)


@lower("ʕ")
def _(k):
    return k.seat(mirror(glottal(k, 0, k.asc, 0.78 * k.Ow)), 0.8 * k.sb)


@lower("ɂ")
def _(k):
    return k.seat(glottal(k, 0, k.H, max(0.7 * k.Ow, 2.35 * k.S)), 0.8 * k.sb)


@lower("ɑ")
def _(k):
    d = k.g("d")
    x0, x1 = stem_of(k, d, ASC_BAR(k), -1)
    cut = k.H * 0.99
    path = clip(d, y1=cut)
    return path, k.w("d")


def small_capital(k, letter):
    cap = k.source.cap
    path = cap.g(letter)
    s = k.H / cap.H
    wide = min(1.0, s * 1.12)
    return affine(path, a=wide, d=s), cap.w(letter) * wide


LOWER["ɪ"] = lambda k: small_i(k)
LOWER["ʀ"] = lambda k: small_capital(k, "R") if k.style != "ornate" else drawn_r(k)


def drawn_r(k):
    w = 0.85 * k.Ow
    return k.seat(union(k.post(k.S / 2, 0, k.H), k.draw(w, "M .0 1 L .4 1 C .9 1 .9 .5 .4 .5 L 0 .5", "M .45 .5 L 1 0")), k.sb)


def small_i(k):
    r = 0.24 * k.H
    path = union(rect(-k.S / 2, 0, k.S / 2, k.H), k.bar(-r, r, k.H - k.T / 2, k.T), k.bar(-r, r, k.T / 2, k.T))
    return k.seat(path, k.sb)


@lower("ʝ")
def _(k):
    path = k.g("j")
    y = k.desc * 0.2
    x0, x1 = stem_of(k, path, 0.4 * k.H, -1)
    lead = 0.6 * (x1 - x0) / (0.42 * k.H)
    return widen(k, curl(k, path, x1, y, f"M {-lead} {-0.4 * lead} C -.3 .3 .3 .35 .62 0", 0.42 * k.H, ball=False, nib=k.thin), k.w("j"))


LOWER["ƣ"] = lambda k: gha(k, k.g("o"))


@lower("ȝ")
def _(k):
    return k.seat(yogh(k, k.desc, k.H, 0.86 * k.Ow), 0.6 * k.sb)


@lower("ƿ")
def _(k):
    p = k.g("p")
    x0, x1 = stem_of(k, p, 0.5 * k.desc)
    x = (x0 + x1) / 2
    w = 0.9 * k.Ow
    base = clip(p, x1=x1, y1=0.9 * k.H) if k.style != "serif" else subtract(clip(p, y1=k.H), rect(x1, 0.0 - 1, 1e4, 1e4))
    base = subtract(base, rect(x1, -0.05 * k.H, 1e4, 1e4))
    bowl = tuple_stroke(k, f"M {x} {0.84 * k.H} C {x + 0.3 * w} {1.02 * k.H} {x + 0.87 * w} {1.0 * k.H} {x + 0.87 * w} {0.64 * k.H} C {x + 0.87 * w} {0.38 * k.H} {x + 0.42 * w} {0.08 * k.H} {x} {-0.12 * k.H}", [0.65, 1, 0.6])
    return union(base, bowl), x + 0.95 * w + k.S / 2


@lower("ƕ")
def _(k):
    h, u = k.g("h"), k.g("u")
    b0, b1 = stem_of(k, h, 0.3 * k.H, -1)
    a0, a1 = stem_of(k, u, 0.5 * k.H, 0)
    u = move(u, b0 - a0)
    u = subtract(u, rect(-1e4, 0.42 * k.H, b0, 1e4))
    if k.style == "ornate":  # the arch above, the bowl below
        a1 = spans(u, 0.42 * k.H)[0][1]
        u = subtract(u, rect(-1e4, 0.42 * k.H, max(b1, a1) + 1, 1e4))
        h = subtract(h, rect(b0 - 0.02 * k.H, -1e4, 1e4, 0.42 * k.H))
        h = union(h, polygon([(b0, 0.42 * k.H - 1), (a1, 0.42 * k.H - 1), (b1, 0.6 * k.H), (b0, 0.6 * k.H)]))
    h = subtract(h, rect(b1, -1e4, 1e4, 0.15 * k.H))
    path = union(h, u)
    return path, k.w("u") + b0 - a0


@lower("ꞵ")
def _(k):
    """Both bowls closed, unlike the sharp s."""
    w, top, t = 0.86 * k.Ow, k.asc, k.T / 2
    y = lambda v: v * top
    waist = y(0.56)
    path = union(
        rect(-k.S / 2, k.desc, k.S / 2, y(0.72)),
        tuple_stroke(k, f"M 0 {y(0.7)} C 0 {y(0.92)} {0.18 * w} {top - t} {0.42 * w} {top - t} C {0.66 * w} {top - t} {0.78 * w} {y(0.92)} {0.78 * w} {y(0.79)} C {0.78 * w} {y(0.65)} {0.6 * w} {waist} {0.34 * w} {waist}", [1, 1, 1, 0.8]),
        tuple_stroke(k, f"M {0.34 * w} {waist} C {0.7 * w} {waist} {0.92 * w} {y(0.45)} {0.92 * w} {y(0.27)} C {0.92 * w} {y(0.1)} {0.72 * w} {t} {0.46 * w} {t} C {0.24 * w} {t} {0.08 * w} {y(0.03)} 0 {y(0.1)}", [0.8, 1, 1, 0.8]),
    )
    return k.seat(path, 1.1 * k.sb, 0.8 * k.sb)


@lower("ꭓ", "χ")
def _(k):
    path = k.g("x")
    x0, y0, x1, y1 = path.bounds
    return fit(path, x0, k.desc, x1, y1), k.w("x")


LOWER["ꞷ"] = lambda k: CAPS["Ꞷ"](k)


@lower("ĸ")
def _(k):
    if k.style == "ornate":  # cut off at this height its k is an n
        w = 0.8 * k.Ow
        return k.seat(union(k.post(k.S / 2, 0, k.H), k.draw(w, "M .1 .42 L .95 1", ("M .38 .6 L 1 0", {}))), k.sb)
    path = clip(k.g("k"), y1=k.H)
    return path, k.w("k")


@lower("ⱨ")
def _(k):
    return widen(k, descender(k, k.g("h")), k.w("h"))


LOWER["ⱪ"] = lambda k: widen(k, descender(k, k.g("k")), k.w("k"))
LOWER["ⱬ"] = lambda k: widen(k, descender(k, k.g("z")), k.w("z"))
LOWER["ꞑ"] = lambda k: widen(k, descender(k, k.g("n")), k.w("n"))


@lower("ȥ")
def _(k):
    return CAPS["Ȥ"](k)


@lower("ꞓ")
def _(k):
    return CAPS["Ꞓ"](k)


@lower("œ")
def _(k):
    o, e = k.g("o"), k.g("e")
    at = o.bounds[2] - 0.75 * k.S - e.bounds[0]
    return union(o, move(e, at)), k.w("e") + at


@lower("æ")
def _(k):
    a, e = k.g("a"), k.g("e")
    at = a.bounds[2] - 0.8 * k.S - e.bounds[0]
    return union(a, move(e, at)), k.w("e") + at


@lower("ð")
def _(k):
    o = k.g("o")
    x0, _, x1, _ = o.bounds
    c, w = (x0 + x1) / 2, x1 - x0
    top = tuple_stroke(k, f"M {x1 - 0.55 * k.S} {0.45 * k.H} C {x1 - 0.5 * k.S} {0.95 * k.H} {c + 0.05 * w} {1.35 * k.H} {c - 0.3 * w} {k.asc * 0.97}", [1, 1, 0.7])
    y = k.H + 0.55 * (k.asc - k.H)
    return union(o, top, k.slash(c - 0.24 * w, y - 0.1 * k.H, c + 0.4 * w, y + 0.12 * k.H, max(k.T, 0.35 * k.S))), k.w("o")


@lower("þ")
def _(k):
    p, b = k.g("p"), k.g("b")
    x0, x1 = stem_of(k, p, 0.5 * k.desc)
    b0, b1 = stem_of(k, b, ASC_BAR(k))
    stem = move(clip(b, y0=0.6 * k.H, x1=b1 + 1), x0 - b0)
    return union(p, stem, rect(x0, 0, x1, k.H)), k.w("p")


@lower("ß")
def _(k):
    f = k.g("f")
    x0, x1 = stem_of(k, f, 0.5 * k.H)
    c = (x0 + x1) / 2
    w = 0.95 * k.Ow
    y = lambda v: v * k.asc
    body = [
        clip(f, y1=0.5 * k.H, x1=x1 + 0.2 * k.S),
        tuple_stroke(k, f"M {c} {0.4 * k.H} L {c} {y(0.7)} C {c} {y(0.92)} {c + 0.2 * w} {y(1) - k.T / 2} {c + 0.45 * w} {y(1) - k.T / 2} C {c + 0.7 * w} {y(1) - k.T / 2} {c + 0.8 * w} {y(0.9)} {c + 0.8 * w} {y(0.8)} C {c + 0.8 * w} {y(0.68)} {c + 0.6 * w} {y(0.62)} {c + 0.4 * w} {y(0.58)}", [1, 1, 1, 1, 0.6]),
        tuple_stroke(k, f"M {c + 0.4 * w} {y(0.58)} C {c + 0.75 * w} {y(0.56)} {c + 0.95 * w} {y(0.42)} {c + 0.95 * w} {y(0.25)} C {c + 0.95 * w} {y(0.08)} {c + 0.75 * w} {k.T / 2} {c + 0.6 * w} {k.T / 2} C {c + 0.5 * w} {k.T / 2} {c + 0.42 * w} {y(0.03)} {c + 0.36 * w} {y(0.09)}", [0.6, 1, 1, 0.7]),
    ]
    path = union(*body)
    return path, path.bounds[2] + 0.8 * k.sb


@lower("ỻ")
def _(k):
    l = k.g("l")
    x0, x1 = stem_of(k, l, 0.5 * k.asc)
    step = 1.0 * k.w("l")
    c = (x0 + x1) / 2
    return union(l, move(l, step), k.bar(c, c + step, k.asc * 0.55)), k.w("l") + step


LOWER["ỽ"] = lambda k: CAPS["Ỽ"](k)


@lower("ỿ")
def _(k):
    path = k.g("y")
    # the tail keeps its slope, then turns left and comes back into itself
    high, low = -0.02 * k.H, 0.3 * k.desc
    path = clip(path, y0=low)
    path = subtract(path, rect(-1e4, -1e4, spans(path, low + 1)[-1][0] - 1, high - 0.1 * k.H))
    (x, y), (ux, uy), t = direction(path, high, low + 1)
    h, b = k.H, 0.8 * k.desc
    pen = Nib(max(t, 0.6 * k.S), max(k.T, 0.5 * k.S), k.nib.cap)
    left, middle = x - 0.55 * h, b + 0.15 * h
    out = (f"M {x - 0.05 * h * ux} {y - 0.05 * h * uy} C {x + 0.2 * h * ux} {y + 0.2 * h * uy} {x - 0.12 * h} {b} {x - 0.32 * h} {b} "
           f"C {x - 0.46 * h} {b} {left} {b + 0.06 * h} {left} {middle}")
    # drawn apart: a stroke that crosses itself would leave a hole there
    back = f"M {left} {middle} C {left} {b + 0.25 * h} {x - 0.45 * h} {b + 0.29 * h} {x - 0.35 * h} {b + 0.28 * h} C {x - 0.25 * h} {b + 0.27 * h} {x - 0.12 * h} {b + 0.21 * h} {x - 0.04 * h} {b + 0.14 * h}"
    path = union(path, stroke(parse(out), pen, [t / pen.thick, 1, 0.95], caps=("butt", "butt")), stroke(parse(back), pen, [0.95, 0.9, 0.7], caps=("butt", "round")))
    return widen(k, path, k.w("y"))


# --- which recipe draws which character ---------------------------------------------------

# Lowercase characters whose capital Python does not know, or that have none.
SMALL_FORM = {
    "ʔ": "ʔ", "ʕ": "ʕ", "ɂ": "Ɂ", "ĸ": "ĸ", "ƛ": "ƛ", "ɪ": "Ɪ", "ʀ": "Ʀ", "ɤ": "Ɤ", "ß": "ẞ", "ǝ": "Ǝ", "ə": "Ə",
    "λ": "Λ", "ꟛ": "Ꟛ", "θ": "Θ", "χ": "Χ", "ꭓ": "Ꭓ", "ɜ": "Ɜ", "ı": "ı", "ȷ": "ȷ", "ɘ": "Ǝ", "ꟍ": "Ꟍ", "ɹ": "ɹ", "ʍ": "ʍ", "ʎ": "ʎ", "ſ": "ſ", "ʃ": "Ʃ", "ʌ": "Ʌ",
    "ƫ": "ƫ", "ẜ": "ẜ", "ẝ": "ẝ", "ẟ": "ẟ", }


def build(case, char):
    """Outline and advance for a special letter, or None if there is no recipe."""
    if case.kind == "lc":
        recipe = LOWER.get(char)
    else:
        form = char if case.kind == "cap" else SMALL_FORM.get(char, char.upper())
        if case.style == "ornate" and form in ornate.CAPITALS:
            return case.seat(ornate.draw(ornate.CAPITALS[form], case), 0.6 * case.sb)
        if case.style == "ornate" and form in ORNATE_ADDED:
            return ornate_added(case, form)
        if case.style == "ornate" and form in ORNATE_REDONE:
            return ORNATE_REDONE[form](case)
        recipe = CAPS.get(form)
    return recipe(case) if recipe else None
