"""Recipes for the letters that are not simply a base letter plus an accent.

Each recipe takes a `Case` and returns (outline, advance). `CAPS` covers capitals
and small capitals, `LOWER` true lowercase. Shapes are derived from the face's own
letters wherever a donor exists; the rest is drawn with the face's stem weights.
"""

from . import ornate
from .geometry import (
    Nib, affine, clip, combine, contours, ellipse, fit, ink_band, mirror, move, parse, polygon,
    rect, scale, spans, stroke, subtract, turn, union,
)

CAPS, LOWER = {}, {}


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


def slashed(k, letter, path=None, over=0.07, bottom=None, top=None, inset=0.12):
    """A diagonal through the whole letter, lower left to upper right."""
    path = path if path is not None else k.g(letter)
    x0, y0, x1, y1 = path.bounds
    if k.style == "ornate":
        x0, x1 = x0 + 0.12 * (x1 - x0), x1 - 0.12 * (x1 - x0)
    y0 = max(y0, k.b) if bottom is None else bottom
    y1 = min(y1, k.asc) if top is None else top
    o, w = over * (k.H - k.b), x1 - x0
    return widen(k, union(path, k.slash(x0 + inset * w - o * 0.4, y0 - o, x1 - inset * w + o * 0.4, y1 + o)), k.w(letter))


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
    return through(k, "H", 0.76, over=0.07)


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
    return slashed(k, "E")


@caps("Ɉ")
def _(k):
    return barred(k, "J", 0.5, side=-1, left=0.75, right=0.6)


@caps("Ⱥ")
def _(k):
    return slashed(k, "A")


@caps("Ȼ")
def _(k):
    return slashed(k, "C")


@caps("Ⱦ")
def _(k):
    return slashed(k, "T", inset=0.2)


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


def tail(k, x0, x1, start, depth, reach, side=-1, nib=None):
    """A stem of width x0..x1 leaving `start` downwards and curling to one side."""
    c, w = (x0 + x1) / 2, x1 - x0
    nib = nib or k.nib
    pen = Nib(max(w, 0.45 * k.S), max(k.T, 0.3 * k.S), nib.cap)
    end = Nib(pen.thick, pen.thin, pen.cap)
    r = reach
    spec = f"M {c} {start} L {c} {start - 0.45 * (start - depth)} C {c} {depth + 0.1 * (start - depth)} {c + side * 0.35 * r} {depth + pen.thin / 2} {c + side * r} {depth + pen.thin * 0.9}"
    ball = k.ball * 0.8 if k.style in ("serif", "ornate") else 0
    return stroke(parse(spec), end, [1, 1, 1.0], ball_end=ball)


def curl(k, path, x, y, spec, size, profile=(0.9, 1, 1), nib=None, ball=True):
    """Union a small hook, drawn in units of `size` from (x, y), onto a letter."""
    segs = [tuple((x + px * size, y + py * size) for px, py in seg) for seg in parse(spec)]
    pen = nib or Nib(max(0.75 * k.S, k.T), max(k.T, 0.3 * k.S), k.nib.cap)
    return union(path, stroke(segs, pen, list(profile), ball_end=k.ball * 0.8 if ball and k.style in ("serif", "ornate") else 0))


def descender(k, path, x=None):
    """The square drop at the lower right of Ⱨ, Ⱪ, Ⱬ."""
    h = k.H - k.b
    band = ink_band(path, k.b, k.b + 0.05 * h)
    x = band[1] if x is None else x
    w = max(0.6 * k.S, k.T)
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
    if k.style == "ornate":
        x0, x1 = path.bounds[2] - 0.32 * k.Ow, path.bounds[2] - 0.32 * k.Ow + 0.7 * k.S
    return widen(k, union(path, tail(k, x0, x1, k.y(0.22), k.b - 0.24 * h, 0.27 * k.Ow + 0.04 * h)), k.w("N"))


@caps("Ɲ")
def _(k):
    path = k.g("N")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.2, 0, limit=1.3)
    if k.style == "serif":
        # up to where the bracket starts, but not as far as the diagonal
        path = strip_foot(k, path, x0, x1, k.y(0.24), reach=0.2 * h)
    elif k.style == "wedge":
        path = strip_foot(k, path, x0, x1, k.y(0.1))
    return widen(k, union(path, tail(k, x0, x1, k.y(0.3 if k.style == "serif" else 0.22), k.b - 0.2 * h, 0.2 * k.Ow + 0.03 * h)), k.w("N"))


@caps("Ƞ")
def _(k):
    path = clip(k.g("H"), x1=k.stem(k.g("H"), 0.3, 0)[1])
    h = k.H - k.b
    w = 0.88 * k.Ow
    x0, x1 = k.stem(path, 0.3, 0)
    path = clip(path, y1=k.y(0.97))
    arch = tuple_stroke(k, f"M {x0 + k.S * 0.6} {k.y(0.72)} C {x0 + 0.25 * w} {k.y(0.98)} {x0 + 0.5 * w} {k.H - k.T / 2} {x0 + 0.62 * w} {k.H - k.T / 2} C {x0 + 0.95 * w} {k.H - k.T / 2} {x0 + w} {k.y(0.8)} {x0 + w} {k.y(0.6)} L {x0 + w} {k.b - 0.24 * h}")
    return k.seat(union(path, arch), k.sb)


def tuple_stroke(k, spec, profile=None, nib=None, **kw):
    return stroke(parse(spec), nib or k.nib, profile, **kw)


LEFT_HOOK = "M .5 0 C .1 0 -.32 .02 -.52 -.2 C -.66 -.36 -.64 -.6 -.5 -.78"


def left_hooked(k, letter):
    path = k.g(letter)
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.7 if letter != "T" else 0.5)
    t = max(k.T, 0.32 * k.S)
    pen = Nib(max(0.75 * k.S, k.T), t, k.nib.cap)
    if letter == "T":
        x0 = path.bounds[0] + 0.12 * k.Ow
        if k.style in ("serif", "wedge"):
            path = subtract(path, rect(-1e4, k.y(0.6), x0, k.H - k.T * (1.3 if k.style == "serif" else 1.05)))
    elif k.style in ("serif", "wedge"):
        path = subtract(path, rect(-1e4, k.y(0.88), x0, 1e4))
    else:
        x0 = min(x0, spans(path, k.y(0.9))[0][0] + 0.3 * k.S)
    return widen(k, curl(k, path, x0, k.H - t / 2, LEFT_HOOK, 0.34 * h, nib=pen), k.w(letter))


for _char, _letter in zip("ƁƊƤƬꞪ", "BDPTH"):
    CAPS[_char] = lambda k, letter=_letter: left_hooked(k, letter)


def arm_hooked(k, letter, size=0.3, inset=0.55):
    """Ƙ Ƴ Ⱳ: a hook growing out of the upper right arm."""
    path = k.g(letter)
    h = k.H - k.b
    x0, x1 = spans(path, k.y(0.86))[-1]
    if k.style in ("serif", "wedge"):
        cut = k.y(0.9)
        path = subtract(path, rect(x0 - 0.9 * k.S - 0.05 * h, cut, 1e4, 1e4))
    w = min(x1 - x0, k.S)
    pen = Nib(max(0.62 * k.S, k.T, min(w, 0.8 * k.S)), max(k.T, 0.32 * k.S), k.nib.cap)
    return widen(k, curl(k, path, (x0 + x1) / 2, k.y(0.84), "M -.03 -.12 C .1 .2 .2 .44 .5 .44 C .72 .44 .82 .28 .8 .02", size * h, nib=pen), k.w(letter))


for _char, _letter in zip("ƘƳⱲ", "KYW"):
    CAPS[_char] = lambda k, letter=_letter: arm_hooked(k, letter)


@caps("Ɠ")
def _(k):
    return top_hooked(k, "G")


@caps("Ƈ")
def _(k):
    return top_hooked(k, "C")


def top_hooked(k, letter):
    """Ɠ Ƈ ƈ: the upper terminal runs on into a hook."""
    path = k.g(letter)
    h = k.H - k.b
    x0, x1 = spans(path, k.y(0.84))[-1]
    pen = Nib(max(0.6 * k.S, k.T), max(k.T, 0.32 * k.S), k.nib.cap)
    x = x1 - pen.thick / 2
    if k.style == "ornate":
        x = path.bounds[2] - 0.22 * k.Ow
    return widen(k, curl(k, path, x, k.y(0.82), "M 0 0 C 0 .5 .14 .84 .44 .84 C .62 .84 .74 .74 .8 .56", 0.32 * h, nib=pen), k.w(letter))


def right_tail(k, path, x0, x1, advance, start=0.22, depth=0.24, reach=0.24):
    h = k.H - k.b
    if k.style in ("serif", "wedge"):
        path = strip_foot(k, path, x0, x1, k.y(0.1))
    return widen(k, union(path, tail(k, x0, x1, k.y(start), k.b - depth * h, reach * h, side=1)), advance)


@caps("Ʈ")
def _(k):
    path = k.g("T")
    x0, x1 = k.stem(path)
    return right_tail(k, path, x0, x1, k.w("T"))


@caps("Ɽ")
def _(k):
    k.g("P")
    leg = k.g("R")
    x0, x1 = spans(leg, k.y(0.12))[-1]
    c = (x0 + x1) / 2
    w = min(x1 - x0, k.S)
    return widen(k, union(leg, tail(k, c - w / 2, c + w / 2, k.y(0.1), k.b - 0.24 * (k.H - k.b), 0.22 * (k.H - k.b), side=1)), k.w("R"))


@caps("Ȥ")
def _(k):
    path = k.g("Z")
    h = k.H - k.b
    x = path.bounds[2] - 0.1 * h
    return widen(k, curl(k, path, x, k.b + k.T * 0.5, "M -.1 .02 C .22 .06 .3 -.2 .12 -.42 C .02 -.56 -.2 -.6 -.42 -.52", 0.42 * h), k.w("Z"))


@caps("Ƒ")
def _(k):
    path = k.g("F")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.25)
    if k.style in ("serif", "wedge"):
        path = strip_foot(k, path, x0, x1, k.y(0.1))
    return widen(k, union(path, tail(k, x0, x1, k.y(0.22), k.b - 0.24 * h, 0.3 * h)), k.w("F"))


@caps("Ʝ")
def _(k):
    path = k.g("J")
    h = k.H - k.b
    x0, x1 = k.stem(path, 0.5, -1)
    low = path.bounds[1]
    return widen(k, curl(k, path, x1, max(low, k.b) + 0.12 * h, "M -.3 -.35 C -.1 .3 .3 .35 .62 .1", 0.32 * h, ball=False, nib=k.thin), k.w("J"))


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


@caps("Ɯ")
def _(k):
    path = k.g("U")
    if k.style == "ornate":
        path = clip(path, x1=path.bounds[2])
    left, right = k.stem(path, 0.6, 0), k.stem(path, 0.6, -1)
    step = (right[0] + right[1] - left[0] - left[1]) / 2
    squeeze = 0.8
    narrow = scale(path, squeeze, 1)
    step *= squeeze
    return union(narrow, move(narrow, step)), k.w("U") * squeeze + step


@caps("Ə")
def _(k):
    max(k.T, 0.35 * k.S)
    e = k.draw(
        0.95 * k.Ow,
        ("M .0 .78 C .1 .93 .28 1 .48 1 C .8 1 1 .8 1 .5 C 1 .2 .8 0 .5 0 C .22 0 .03 .18 .02 .5", dict(profile=[0.7, 0.8, 1, 1, 1, 0.9])),
        ("M -.02 .5 L 1 .5", dict(nib=Nib(k.S, max(k.T, 0.3 * k.S if k.style == "ornate" else 0), k.nib.cap))),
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
    parts = [
        k.draw(w, "M .06 1 L .9 1", ("M .95 1.05 L .32 .54", dict(clip=True, nib=Nib(k.S * 0.9, max(k.T, 0.5 * k.S), k.nib.cap))),
               ("M .3 .56 C .78 .6 1 .48 1 .28 C 1 .1 .78 0 .46 0 C .26 0 .1 .04 0 .15", dict(profile=[0.6 * full, full, full, 0.85 * full], ball_end=k.ball * 0.8)),
               bottom=bottom, top=top),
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
    return k.seat(union(k.draw(w, "M .14 1 L .92 1", ("M .16 1 L .14 .56", dict(nib=k.thin)),
        ("M .12 .54 C .3 .64 1 .7 1 .32 C 1 .1 .78 0 .46 0 C .26 0 .1 .04 0 .15", dict(profile=[0.6, 1, 1, 0.85], ball_end=k.ball * 0.8)))), k.sb * 0.8)


@caps("Ƅ")
def _(k):
    w = 0.86 * k.Dw
    x = 0.24 * w
    return k.seat(union(k.post(x, k.b, k.H), k.draw(w, "M .0 .8 C .06 1 .2 1 .3 .98", ("M .25 .56 C .4 .6 1 .66 1 .3 C 1 .04 .7 0 .25 0", {}))), k.sb)


@caps("Ʃ")
def _(k):
    w = 0.78 * k.Dw
    d = Nib(k.S * 0.95, max(k.T, 0.6 * k.S), k.nib.cap)
    parts = [k.draw(w, "M .0 1 L 1 1", "M .0 0 L 1 0", ("M -.02 1.04 L .5 .5", dict(nib=d, clip=True)), ("M .5 .5 L -.02 -.04", dict(nib=k.thin, clip=True)),
                    ("M .47 .53 L .53 .47", dict(nib=d)))]
    if k.style == "serif":
        for y, s in ((k.H, -1), (k.b, 1)):
            parts.append(polygon([(w, y), (w - 0.6 * k.S, y), (w - 0.6 * k.S, y + s * k.T), (w - 0.35 * k.S, y + s * k.T), (w - 0.02 * k.S, y + s * 0.2 * (k.H - k.b))]))
    return k.seat(union(*parts), k.sb * 0.8)


def gamma(k, bottom, top, w):
    pen = Nib(0.8 * k.S, max(k.T, 0.45 * k.S), k.nib.cap)
    left = "M .04 1 C .16 .92 .26 .78 .38 .58 C .5 .38 .68 .26 .68 .12 C .68 .03 .6 0 .5 0 C .4 0 .32 .03 .32 .12"
    right = "M .32 .12 C .32 .26 .5 .38 .62 .58 C .74 .78 .84 .92 .96 1"
    thin = Nib(0.55 * k.S, max(k.T, 0.35 * k.S), k.nib.cap)
    return k.draw(w, (left, dict(profile=[1, 1, 1, 0.75, 0.7])), (right, dict(nib=thin)), bottom=bottom, top=top, nib=pen)


@caps("Ɣ")
def _(k):
    return k.seat(gamma(k, k.b, k.H, 0.92 * k.Dw), k.sb * 0.5)


@caps("Ɩ")
def _(k):
    w = max(0.42 * k.Dw, 1.9 * k.S)
    body = k.draw(w, ("M .0 1 L 0 .26 C 0 .08 .12 0 .42 0 C .66 0 .85 .04 1 .13", dict(profile=[1, 1, 0.8])))
    if k.style == "wedge":
        body = union(body, k.serif(k.S / 2, k.H, up=True))
    if k.style == "serif":
        body = union(body, polygon([(k.S / 2, k.H), (-0.75 * k.S, k.H - 0.5 * k.T), (-0.75 * k.S, k.H - 1.4 * k.T), (0, k.H - 2.5 * k.T), (k.S / 2, k.H - 2.5 * k.T)]))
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
    # the top of the o runs on into the stem
    top, end = min(k.H, y1) - k.T / 2, k.S / 2 if k.nib.cap == "round" else 0
    link = union(
        tuple_stroke(k, f"M {0.5 * w} {max(top, y1 - k.T / 2)} L {far} {top}", nib=Nib(k.T, k.T, k.nib.cap)),
        tuple_stroke(k, f"M {far} {k.H - end} L {far} {0.75 * k.desc + end}"),
    )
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
    bowl = tuple_stroke(k, f"M {x} {k.y(0.92)} C {x + 0.3 * w} {k.y(1.02)} {w} {k.y(0.98)} {w - k.S / 2} {k.y(0.72)} C {w - 0.6 * k.S} {k.y(0.52)} {x + 0.3 * w} {k.y(0.36)} {x} {k.y(0.24)}", [0.7, 1, 1, 0.7])
    return k.seat(union(k.post(x, k.b, k.H, foot=True, head=True), bowl), k.sb)


@caps("Ȣ")
def _(k):
    w = 0.86 * k.Dw
    return k.seat(k.draw(w, "M .5 0 C .82 0 1 .12 1 .3 C 1 .48 .78 .58 .5 .58 C .22 .58 0 .48 0 .3 C 0 .12 .18 0 .5 0",
        ("M .5 .57 C .22 .62 .14 .78 .16 1", dict(nib=k.thin, clip=True)), ("M .5 .57 C .78 .62 .86 .78 .84 1", dict(nib=k.thin, clip=True))), k.sb)


def glottal(k, bottom, top, w, foot=True):
    m = 0.5 * w
    body = k.draw(w, ("M .02 .8 C .08 .93 .24 1 .46 1 C .8 1 1 .9 1 .73 C 1 .54 .5 .52 .5 .32 L .5 0", dict(profile=[0.75, 0.9, 1, 1, 1], ball_end=0, clip=k.nib.cap == "butt")), bottom=bottom, top=top)
    if foot and k.style in ("serif", "wedge", "ornate"):
        body = union(body, k.serif(m, bottom))
    if k.style in ("serif", "ornate"):
        body = union(body, ellipse(k.S / 2 + 0.05 * w, bottom + 0.8 * (top - bottom), 0.42 * k.ball))
    return body


@caps("Ɂ", "ʔ")
def _(k):
    return k.seat(glottal(k, k.b, k.H, 0.7 * k.Dw), k.sb * 0.8)


@caps("ʕ")
def _(k):
    return k.seat(mirror(glottal(k, k.b, k.H, 0.7 * k.Dw)), k.sb * 0.8)


@caps("Ƕ")
def _(k):
    h, u = k.g("H"), k.g("U")
    a0, a1 = k.stem(u, 0.5, 0)
    b0, b1 = k.stem(h, 0.2, -1)
    part = fit(u, 0, k.b, (u.bounds[2] - u.bounds[0]) * 0.82, k.y(0.62))
    p0, p1 = spans(part, k.y(0.4))[0]
    part = move(part, b0 - p0)
    part = subtract(part, rect(-1e4, k.y(0.45), b0, 1e4))
    path = union(h, part)
    return path, path.bounds[2] + k.sb * 0.6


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
    path = k.g("U")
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


@caps("Œ")
def _(k):
    return ligature_oe(k)


def ligature_oe(k):
    o, e = k.g("O"), k.g("E")
    x0, x1 = k.stem(e, 0.3)
    if k.style == "ornate":
        w = o.bounds[2] - o.bounds[0]
        shift = o.bounds[2] - 0.14 * w - e.bounds[0]
        return union(o, move(e, shift)), k.w("E") + shift
    ox0, _, ox1, _ = o.bounds
    at = ox1 - 0.24 * (ox1 - ox0) - (x1 - x0) / 2
    e = move(e, at - x0)
    if k.style in ("serif", "wedge"):
        e = subtract(e, rect(-1e4, -1e4, at, 1e4))
    return union(clip(o, x1=at + 0.6 * k.S), e), k.w("E") + at - x0


@caps("Æ")
def _(k):
    a, e = k.g("A"), k.g("E")
    x0, x1 = k.stem(e, 0.3)
    if k.style == "ornate":
        w = a.bounds[2] - a.bounds[0]
        shift = a.bounds[2] - 0.12 * w - e.bounds[0]
        return union(a, move(e, shift)), k.w("E") + shift
    crown = ink_band(a, k.y(0.9), k.H)
    at = (crown[0] + crown[1]) / 2 + 0.05 * (a.bounds[2] - a.bounds[0])
    e = move(e, at - x0)
    e = subtract(e, rect(-1e4, k.y(0.0) - 1, at, k.y(0.9)))
    left = subtract(a, rect(at + 0.5 * k.S, -1e4, 1e4, 1e4))
    return union(left, e, rect(at - 0.02 * k.H, k.H - k.T, x1 + at - x0, k.H)), k.w("E") + at - x0


@caps("ẞ")
def _(k):
    w = {"wedge": 1.3, "sans": 0.88}.get(k.style, 0.95) * k.Ow
    s = k.S / 2
    x, full, foot = s + (0.75 * k.S if k.style in ("serif", "wedge") else 0), 1, None
    if k.source.config.bold:
        # less room inside: a wider letter, lighter bowls and a foot cut from the H
        w, full = 1.06 * w, 0.85
        h = k.g("H")
        x0, x1 = k.stem(h)
        left = h.bounds[0]
        x, foot = (x0 + x1) / 2 - left, move(clip(h, y1=k.y(0.3), x1=x1 + 0.2 * k.S), -left)
    elif k.style != "ornate":
        foot = k.serif(x, k.b)
    fold = 0.56
    body = [
        tuple_stroke(k, f"M {x} {k.b + (s if k.nib.cap == 'round' else 0)} L {x} {k.y(0.62)} C {x} {k.y(0.9)} {x + 0.18 * w} {k.H - k.T / 2} {0.55 * w} {k.H - k.T / 2} L {0.9 * w} {k.H - k.T / 2}"),
        clip(stroke(parse(f"M {0.93 * w} {k.H + 0.02 * k.H} L {0.56 * w} {k.y(fold)}"), Nib(0.7 * k.S, max(k.T, 0.5 * k.S), k.nib.cap)), y1=k.H),
        tuple_stroke(k, f"M {0.54 * w} {k.y(fold + 0.01)} C {0.86 * w} {k.y(0.6)} {w} {k.y(0.46)} {w} {k.y(0.27)} C {w} {k.y(0.08)} {0.84 * w} {k.b + k.T / 2} {0.66 * w} {k.b + k.T / 2} C {0.56 * w} {k.b + k.T / 2} {0.5 * w} {k.y(0.05)} {0.44 * w} {k.y(0.13)}", [0.6 * full, full, full, 0.8 * full]),
        foot,
    ]
    return k.seat(union(*body), k.sb)


@caps("Ꞵ")
def _(k):
    path = k.g("B")
    x0, x1 = k.stem(path)
    if k.style in ("serif", "wedge"):
        path = subtract(path, rect(-1e4, -1e4, x0, k.y(0.1)))
    x, low = (x0 + x1) / 2, k.b - 0.25 * (k.H - k.b)
    if k.style == "ornate":
        return union(path, polygon([(x0, k.y(0.3)), (x1, k.y(0.3)), (x1, low + k.S), (x, low), (x0, low + k.S)])), k.w("B")
    return union(path, k.post(x, low, k.y(0.3))), k.w("B")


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
    """Add a ring standing on y, its right side in the upright x0..x1."""
    t = max(k.T, 0.5 * k.S)
    r = max(0.15 * (k.H - k.b), 2 * t)
    cx = min(x1, x0 + t) - r
    return subtract(union(path, ellipse(cx, y + r, r)), ellipse(cx, y + r, r - t))


@caps("Ɡ")
def _(k):
    return k.g("G"), k.w("G")


@caps("Ƃ")
def _(k):
    w = 0.86 * k.Dw
    return k.seat(union(k.post(k.S / 2, k.b, k.H), k.draw(w, "M .0 1 L .85 1", "M 0 .56 C .4 .6 1 .66 1 .3 C 1 .04 .7 0 0 0")), k.sb)


@caps("Ƌ")
def _(k):
    path, w = CAPS["Ƃ"](k)
    return mirror(path), w


@caps("ƫ")
def _(k):
    path = k.g("T")
    x0, x1 = k.stem(path)
    return widen(k, curl(k, path, x1 - 0.3 * k.S, k.b + 0.02 * k.H, "M 0 .3 C .5 .3 .5 -.35 .1 -.5", 0.3 * (k.H - k.b), ball=False, nib=k.thin), k.w("T"))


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
    return k.seat(k.draw(0.86 * k.Dw, ("M .8 .93 C .6 1.03 .25 1.02 .27 .84 C .3 .66 1 .66 1 .32 C 1 .1 .8 0 .5 0 C .2 0 0 .1 0 .3 C 0 .5 .2 .6 .5 .6", dict(profile=[0.8, 1, 1, 1, 0.7])), top=top), k.sb)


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


def with_j_tail(k, path, x0, x1, side=-1, reach=1.0, clear=True):
    bottom, cut, w = j_tail(k)
    c, width = (x0 + x1) / 2, x1 - x0
    bottom = affine(bottom, a=-side * reach, e=c)
    r = 0.85 * k.S if k.style == "serif" else 0.1 * k.S
    if clear:
        path = subtract(path, rect(x0 - r, -1e4, x1 + r, cut * 0.75))
    joint = polygon([(c - width / 2, cut * 1.6), (c + width / 2, cut * 1.6), (c + w / 2, cut - 1), (c - w / 2, cut - 1)])
    return union(path, joint, bottom)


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
LOWER["ɇ"] = lambda k: slashed(k, "e", inset=0.05, top=k.H)
LOWER["ⱥ"] = lambda k: slashed(k, "a", inset=0.05, top=k.H)
LOWER["ȼ"] = lambda k: slashed(k, "c", inset=0.05, top=k.H)
LOWER["ⱦ"] = lambda k: slashed(k, "t", inset=0.05)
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


@lower("ƃ")
def _(k):
    path = k.g("b")
    x0, x1 = stem_of(k, path, ASC_BAR(k))
    return union(path, k.bar((x0 + x1) / 2, x1 + 0.75 * k.Ow, k.asc - k.bar_t * 0.7)), k.w("b")


@lower("ƌ")
def _(k):
    path = k.g("d")
    x0, x1 = stem_of(k, path, ASC_BAR(k), -1)
    return union(path, k.bar(x0 - 0.75 * k.Ow, (x0 + x1) / 2, k.asc - k.bar_t * 0.7)), k.w("d")


@lower("ƫ")
def _(k):
    path = k.g("t")
    x1 = path.bounds[2]
    return widen(k, curl(k, path, x1 - 0.35 * k.S, 0.1 * k.H, "M -.3 -.1 C .4 -.1 .4 -.6 0 -.75", 0.34 * k.H, ball=False, nib=k.thin), k.w("t"))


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
    x0, x1 = stem_of(k, path, ASC_BAR(k), side)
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
    return widen(k, with_f_top(k, path, x0, x1, squash=0.8), k.w("q"))


LOWER["ƈ"] = lambda k: top_hooked(k, "c")


def lc_arm_hooked(k, letter):
    path = k.g(letter)
    x0, x1 = spans(path, 0.8 * k.H)[-1]
    if k.style == "serif":
        path = subtract(path, rect(x0 - 0.7 * k.S - 0.04 * k.H, 0.86 * k.H, 1e4, 1e4))
    pen = Nib(max(0.7 * k.S, k.T), max(k.T, 0.35 * k.S), k.nib.cap)
    return widen(k, curl(k, path, (x0 + x1) / 2, 0.8 * k.H, "M -.06 -.14 C .1 .3 .2 .72 .56 .72 C .78 .72 .88 .56 .86 .34", 0.4 * k.H, nib=pen), k.w(letter))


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
        path = subtract(path, rect(x0 - 0.85 * k.S, -1e4, x1 + 0.85 * k.S, 0.15 * k.H))
    return union(path, k.post((x0 + x1) / 2, k.desc, 0.4 * k.H)), k.w("n")


def lc_right_tail(k, letter, side, y=0.35):
    path = k.g(letter)
    x0, x1 = stem_of(k, path, y * k.H, side)
    if letter == "t":
        path = clip(path, y0=0.3 * k.H)
    elif letter == "d":
        path = subtract(path, rect(x1 - 0.02 * k.S, -1e4, 1e4, 0.18 * k.H))
    return widen(k, with_j_tail(k, path, x0, x1, side=1, clear=letter not in "td"), k.w(letter))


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
        stroke(parse(f"M {0.05 * w} {k.asc - 0.6 * k.T} C {0.2 * w} {k.asc} {0.27 * w} {0.92 * k.asc} {0.34 * w} {0.74 * k.asc} L {0.9 * w} {0}"), pen, [0.7, 1, 1]),
        stroke(parse(f"M {0.12 * w} 0 L {0.47 * w} {v}"), thin),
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
        ("M .5 .62 C .24 .68 .16 .82 .18 1", dict(nib=k.thin, clip=True)), ("M .5 .62 C .76 .68 .84 .82 .82 1", dict(nib=k.thin, clip=True)), top=k.asc * 0.95), k.sb)


@lower("ʔ")
def _(k):
    return k.seat(glottal(k, 0, k.asc, 0.78 * k.Ow), 0.8 * k.sb)


@lower("ʕ")
def _(k):
    return k.seat(mirror(glottal(k, 0, k.asc, 0.78 * k.Ow)), 0.8 * k.sb)


@lower("ɂ")
def _(k):
    return k.seat(glottal(k, 0, k.H, 0.7 * k.Ow), 0.8 * k.sb)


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
    y = k.desc * 0.35
    x0, x1 = stem_of(k, path, 0.4 * k.H, -1)
    return widen(k, curl(k, path, x1, y, "M -.55 -.62 C -.3 .3 .3 .35 .62 0", 0.42 * k.H, ball=False, nib=k.thin), k.w("j"))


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
    bowl = tuple_stroke(k, f"M {x} {0.84 * k.H} C {x + 0.3 * w} {1.02 * k.H} {x + 0.92 * w} {1.0 * k.H} {x + 0.86 * w} {0.58 * k.H} C {x + 0.82 * w} {0.3 * k.H} {x + 0.4 * w} {0.05 * k.H} {x} {-0.12 * k.H}", [0.65, 1, 1, 0.6])
    return union(base, bowl), x + 0.95 * w + k.S / 2


@lower("ƕ")
def _(k):
    h, u = k.g("h"), k.g("u")
    b0, b1 = stem_of(k, h, 0.3 * k.H, -1)
    a0, a1 = stem_of(k, u, 0.5 * k.H, 0)
    u = move(u, b0 - a0)
    u = subtract(u, rect(-1e4, 0.42 * k.H, b0, 1e4))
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
    low = 0.62 * k.desc
    x0, x1 = spans(path, low)[-1]
    path = subtract(clip(path, y0=low), rect(-1e4, -1e4, x0, -0.1 * k.H))  # the old tail
    return widen(k, foot_loop(k, path, x0, x1, low - 0.06 * k.H), k.w("y"))


# --- which recipe draws which character ---------------------------------------------------

# Lowercase characters whose capital Python does not know, or that have none.
SMALL_FORM = {
    "ʔ": "ʔ", "ʕ": "ʕ", "ɂ": "Ɂ", "ĸ": "ĸ", "ƛ": "ƛ", "ɪ": "Ɪ", "ʀ": "Ʀ", "ɤ": "Ɤ", "ß": "ẞ", "ǝ": "Ǝ", "ə": "Ə",
    "λ": "Λ", "ꟛ": "Ꟛ", "θ": "Θ", "χ": "Χ", "ꭓ": "Ꭓ", "ɜ": "Ɜ", "ı": "ı", "ȷ": "ȷ", "ɘ": "Ǝ", "ꟍ": "Ꟍ", "ɹ": "ɹ", "ʍ": "ʍ", "ʎ": "ʎ", "ſ": "ſ", "ʃ": "Ʃ", "ʌ": "Ʌ",
    "ƫ": "ƫ", "ẜ": "ẜ", "ẝ": "ẝ", "ẟ": "ẟ", "ꟛ": "Ꟛ",
}


def build(case, char):
    """Outline and advance for a special letter, or None if there is no recipe."""
    if case.kind == "lc":
        recipe = LOWER.get(char)
    else:
        form = char if case.kind == "cap" else SMALL_FORM.get(char, char.upper())
        if case.style == "ornate" and form in ornate.CAPITALS:
            return case.seat(ornate.draw(ornate.CAPITALS[form], case), 0.6 * case.sb)
        recipe = CAPS.get(form)
    return recipe(case) if recipe else None
