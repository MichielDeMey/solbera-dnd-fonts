"""Diacritics for one case of one font.

Every mark is centred on x=0. Marks above have y=0 at the top of the letter,
marks below at its foot, overlays at mid-height, so placing a mark is a move.
"""

from .geometry import (
    Nib, affine, center, clip, combine, contours, ellipse, flip, mirror, move, parse, polygon, rect,
    scale, spans, stroke, subtract, turn, union,
)

GRAVE, ACUTE, CIRCUMFLEX, TILDE, MACRON, OVERLINE = 0x300, 0x301, 0x302, 0x303, 0x304, 0x305
BREVE, DOT, DIERESIS, HOOK, RING, DOUBLE_ACUTE, CARON = 0x306, 0x307, 0x308, 0x309, 0x30A, 0x30B, 0x30C
HORN, DOT_BELOW, COMMA_BELOW, CEDILLA, OGONEK = 0x31B, 0x323, 0x326, 0x327, 0x328


def _single(path, wanted):
    """The contours of a composite that satisfy `wanted(bounds)`."""
    out = [contour for contour in contours(path) if wanted(contour.bounds)]
    return combine(*out) if out else None


def _above(source, char, height):
    if not (source.has(char) or char in source.donors):
        return None
    return _single(source.path(char), lambda b: b[1] > 0.96 * height)


def _centred(path):
    return move(path, -center(path)[0])


def _cut_cedilla(path, plain, H):
    """The cedilla of a letter it was drawn onto: what is left below when the plain letter is taken away."""
    rest = clip(subtract(path, plain), y1=plain.bounds[1] - 0.004 * H)
    rest = [c for c in contours(rest) if c.bounds[1] < -0.12 * H]
    return move(max(rest, key=lambda c: abs(c.area)), 0, 0.04 * H) if rest else None


def _longer_neck(cedilla, H):
    """A cedilla cut from a letter, its neck trimmed square and drawn on upwards, for letters with a flat foot."""
    top = cedilla.bounds[3]
    high, low = top - 0.03 * H, top - 0.05 * H
    (left, right), (left_low, _) = spans(cedilla, high)[0], spans(cedilla, low)[0]
    lean = (left - left_low) / (high - low)
    rise = 0.09 * H
    neck = polygon([(left, high), (left + lean * rise, high + rise), (right + lean * rise, high + rise), (right, high)])
    return union(clip(cedilla, y1=high + 1), neck)


def build_marks(source, case):
    lower = case.kind != "cap" and source.config.kind != "dropcaps"
    pick = (lambda s: s.lower()) if lower else (lambda s: s)
    H, S, T, style = case.H, case.S, case.T, case.style
    span = (H - case.b) if lower else 0.7 * (H - case.b)
    narrow = min(1, max(0.72, case.Ow / (1.0 * (H - case.b)))) if case.kind != "lc" else 1
    u = span * narrow
    ink = style == "ink"
    cap = "round" if ink else "butt"
    # room added between the letter and what stands above it
    lift = source.config.raised * source.upm
    # Heavy strokes eat the white between a round mark and its letter
    big = source.cap
    heavyset = style in ("serif", "sans") and big.S > 0.17 * (big.H - big.b)
    # any font as heavy as that, whatever its style
    stout = big.S > 0.17 * (big.H - big.b)
    m = {}

    def native(code, chars):
        for char in pick(chars):
            found = _above(source, char, H)
            if found is not None:
                m[code] = move(_centred(found), 0, lift - H)
                return True
        return False

    def add(code, path):
        if code not in m:
            m[code] = _centred(path)

    # Accents the font already carries, taken from its own composites
    for code, chars in ((GRAVE, "ÀÈ"), (ACUTE, "ÁÉ"), (CIRCUMFLEX, "ÂÊ"), (TILDE, "ÃÑ"), (DIERESIS, "ÄË"), (RING, "Å")):
        native(code, chars)
    if ACUTE not in m and GRAVE in m:
        m[ACUTE] = mirror(m[GRAVE])
    if GRAVE not in m and ACUTE in m:
        m[GRAVE] = mirror(m[ACUTE])

    known = [m[c].bounds for c in (GRAVE, ACUTE, CIRCUMFLEX) if c in m]
    gap = known[0][1] if known else 0.13 * span
    high = known[0][3] - known[0][1] if known else 0.32 * span
    gap = max(gap, 0.07 * span)
    # weights: a mark is drawn lighter than a stem
    heavy = {"serif": 0.62, "wedge": 0.62, "sans": 0.86, "ink": 0.75, "ornate": 0.6}[style] * S
    light = min(T, heavy) if style != "ornate" else max(T, 0.28 * S)
    nib = Nib(heavy, light, cap)
    even = Nib((heavy + light) / 2, (heavy + light) / 2, cap)
    top = gap + high

    def line(spec, pen=nib, profile=None, w=1.0, h=1.0, **kw):
        """Stroke in a box of u wide, `high` tall, sitting on `gap`."""
        segs = [tuple((x * u * w, gap + y * high * h) for x, y in seg) for seg in parse(spec)]
        return stroke(segs, pen, profile=profile, **kw)

    if ink:
        add(ACUTE, line("M -.12 .1 C -.05 .4 .05 .7 .13 .95", even, [0.75, 1.15]))
        add(CIRCUMFLEX, union(line("M -.26 .1 C -.15 .4 -.08 .7 0 .92", even), line("M 0 .92 C .07 .7 .14 .4 .25 .12", even, [1, 0.85])))
    elif style == "ornate":
        add(ACUTE, polygon([(-0.13 * u, gap), (0.05 * u, top), (0.2 * u, top - 0.12 * high), (-0.1 * u, gap)]))
        add(CIRCUMFLEX, polygon([(-0.27 * u, gap), (-0.02 * u, top), (0.03 * u, top), (0.27 * u, gap), (0.22 * u, gap - 0.02 * high), (0.0, top - 0.42 * high), (-0.24 * u, gap)]))
    else:
        a = min(0.17 * u, heavy * 1.05)
        add(ACUTE, polygon([(-0.13 * u, gap), (0.14 * u - a, top), (0.16 * u, top), (-0.13 * u + max(light, 0.35 * a), gap)]))
        w, k = 0.27 * u, max(light, 0.6 * heavy)
        add(CIRCUMFLEX, polygon([(-w, gap), (-0.42 * k, top), (0.42 * k, top), (w, gap), (w - k * 0.85, gap), (0, top - 0.45 * high), (-w + k * 0.85, gap)]))
    add(GRAVE, mirror(m[ACUTE]))
    add(CARON, flip(m[CIRCUMFLEX]))
    if TILDE not in m:
        spec = "M -.31 .3 C -.27 .62 -.2 .78 -.11 .78 C -.02 .78 .03 .42 .12 .42 C .2 .42 .27 .55 .31 .9"
        m[TILDE] = _centred(line(spec, Nib(light, heavy * (0.95 if style == "wedge" else 0.8), cap), [0.55, 1, 1, 0.55], h=0.92))

    # Dots: the font's own dieresis, dotted i or full stop
    radius = None
    if DIERESIS in m:
        dot = _centred(contours(m[DIERESIS])[0])
        radius = (dot.bounds[2] - dot.bounds[0]) / 2
    else:
        donor = None
        if case.kind == "lc":
            donor = _single(source.path("i"), lambda b: b[1] > 0.96 * H)
        elif source.has("."):
            donor = source.path(".")
        size = min(0.22 * u, 1.05 * S if style != "ink" else S)
        if donor is not None:
            x0, y0, x1, y1 = donor.bounds
            donor = scale(donor, size / (y1 - y0))
        else:
            donor = polygon([(0, -size * 0.62), (size * 0.5, 0), (0, size * 0.62), (-size * 0.5, 0)])
        dot = _centred(donor)
        dot = move(dot, 0, gap - dot.bounds[1] + 0.12 * high)
        radius = size / 2
        spread = max(0.17 * u, 1.5 * radius)
        m[DIERESIS] = combine(move(dot, -spread), move(dot, spread))
    m[DOT] = dot
    dot0 = move(dot, 0, -center(dot)[1])  # centred on the origin
    dh = dot0.bounds[3]

    # The heavier strokes of a drawn Bold eat the white between a round mark and its
    # letter, so there the breve is slimmer and both sit a little higher
    drawn = bool(source.config.bold)
    if RING not in m:
        r, t = max(0.17 * u, 0.5 * high), max(light, 0.42 * heavy if style != "wedge" else 0.6 * heavy)
        if ink or style == "wedge":
            t = min(t, 0.13 * u)
            r = max(r, 2.0 * t)
        if heavyset:  # or the hole would fill up
            r = max(r, 0.2 * u)
            t = min(t, 0.48 * r)
        cy = gap * 0.6 + r
        ring = ellipse(0, cy, r)
        hole = ellipse(0, cy, r - t)
        hole.reverse()
        m[RING] = combine(ring, hole)
    if drawn:
        m[RING] = move(m[RING], 0, 0.022 * H)

    # Level marks
    tw = {"serif": 0.75, "wedge": 0.75, "sans": 0.85, "ink": 0.8, "ornate": 0.55}[style] * heavy
    tw = max(tw, light * 0.9)
    mw = 0.29 * u
    my = gap + 0.42 * high

    def dash(y, half=mw, t=tw):
        if ink:
            return stroke(parse(f"M {-half} {y - t * 0.1} C {-half / 3} {y + t * 0.15} {half / 3} {y - t * 0.12} {half} {y + t * 0.1}"), Nib(t, t, "round"))
        return rect(-half, y - t / 2, half, y + t / 2)

    m[MACRON] = dash(my)
    m[OVERLINE] = dash(my, 0.42 * u)
    m[BREVE] = _centred(line("M -.27 1 C -.25 .3 -.12 .12 0 .12 C .12 .12 .25 .3 .27 1", Nib(light * 1.1, heavy * (0.68 if heavyset else 0.85), cap), [0.7, 1.1, 0.7], h=0.9))
    if drawn:
        m[BREVE] = move(m[BREVE], 0, 0.016 * H)
    m[BREVE] = move(m[BREVE], 0, max(0, 0.03 * source.upm - m[BREVE].bounds[1]))
    m[0x311] = flip(m[BREVE])  # inverted breve
    m[0x30D] = _centred(line("M 0 .05 L 0 1", even))
    m[0x30E] = combine(move(m[0x30D], -0.11 * u - even.thick * 0.3), move(m[0x30D], 0.11 * u + even.thick * 0.3))
    width = m[ACUTE].bounds[2] - m[ACUTE].bounds[0]
    step = max(0.72 * width, 0.62 * heavy + 0.09 * u)
    slim = scale(m[ACUTE], 0.86, 1, origin=(0, 0))
    # as wide as it is at mid-height, plus some white
    left, right = spans(slim, center(slim)[1])[0]
    step = max(step, right - left + 0.06 * u)
    m[DOUBLE_ACUTE] = _centred(combine(move(slim, -step / 2 - 0.02 * u), move(slim, step / 2 + 0.02 * u)))
    m[0x30F] = mirror(m[DOUBLE_ACUTE])  # double grave
    # in a heavy font the hook is heavier too, and wider, so that it stays open
    weight = min(heavy * 0.85, (0.44 if ink else 0.36) * high)
    wider = 1 + max(0, weight - 0.27 * high) / (0.34 * u)
    m[HOOK] = _centred(line("M -.17 .8 C -.13 1.02 .17 1.06 .17 .76 C .17 .52 -.02 .52 -.02 .1", Nib(weight, min(max(light, 0.55 * weight), (0.92 if ink else 0.8) * weight), cap), [0.9, 1, 1], w=wider, h=1.12))
    m[0x310] = combine(move(m[BREVE], 0), move(dot0, 0, gap + 1.05 * high + dh))

    # The little signs of phonetic script: thin enough to stay open in a Bold
    t = min(even.thick, (0.36 if ink else 0.26) * high)
    fine = Nib(t, t, cap)

    def bars(*boxes):
        """Level and upright strokes with square corners, from the middle of one end to that of the other."""
        if ink:
            return union(*(line(f"M {x0} {y0} L {x1} {y1}", fine) for x0, y0, x1, y1 in boxes))
        return union(*(rect(x0 * u - t / 2, gap + y0 * high - t / 2, x1 * u + t / 2, gap + y1 * high + t / 2) for x0, y0, x1, y1 in boxes))

    m[0x33D] = _centred(union(line("M -.17 .02 L .17 .98", fine), line("M -.17 .98 L .17 .02", fine)))
    m[0x346] = _centred(bars((-0.23, 0.75, 0.23, 0.75), (-0.23, 0.15, -0.23, 0.75), (0.23, 0.15, 0.23, 0.75)))

    # The comma family: the font's own comma, else a drawn teardrop
    if source.has(",") and style != "ornate":
        comma = source.path(",")
    else:
        d = 1.05 * S
        comma = union(ellipse(0, 0, d / 2), stroke(parse(f"M {d * 0.28} 0 C {d * 0.3} {-d * 0.5} {d * 0.1} {-d * 0.85} {-d * 0.35} {-d * 1.1}"), Nib(0.42 * d, 0.42 * d, "butt"), profile=[1, 0.35]))
    comma = scale(comma, 0.86 if style != "wedge" else 0.72)
    ch = comma.bounds[3] - comma.bounds[1]
    if ch > 0.62 * u:
        comma = scale(comma, 0.62 * u / ch)
    comma = _centred(comma)
    raised = move(comma, 0, gap * 0.9 - comma.bounds[1])
    m[0x313] = raised
    m[0x312] = turn(raised)
    m[0x314] = mirror(raised)
    m[0x315] = move(raised, 0.5 * case.w("o") + 0.3 * (comma.bounds[2] - comma.bounds[0]))  # beside the letter

    # Below
    drop = -max(gap, 0.1 * span)
    under = lambda path, extra=0: move(path, 0, drop + extra - path.bounds[3])
    m[DOT_BELOW] = under(dot0)
    m[0x324] = under(m[DIERESIS])
    m[0x325] = under(m[RING])
    m[COMMA_BELOW] = under(comma, 0.02 * span)
    m[0x331] = under(m[MACRON], -0.02 * span)
    m[0x332] = under(m[OVERLINE], -0.02 * span)
    m[0x333] = under(combine(m[OVERLINE], move(m[OVERLINE], 0, 1.9 * tw)), -0.02 * span)
    m[0x32C] = under(m[CARON])
    m[0x32D] = under(m[CIRCUMFLEX])
    m[0x32E] = under(m[BREVE])
    m[0x32F] = under(m[0x311])
    m[0x330] = under(m[TILDE])
    m[0x329] = under(m[0x30D])
    m[0x316] = under(m[GRAVE])
    m[0x317] = under(m[ACUTE])
    m[0x32A] = under(m[0x346])
    m[0x33A] = under(flip(m[0x346]))
    box = 0.18
    m[0x33B] = under(bars((-box, 0.1, box, 0.1), (-box, 0.9, box, 0.9), (-box, 0.1, -box, 0.9), (box, 0.1, box, 0.9)))
    post, beam = (0, 0.05, 0, 0.95), (-0.18, 0.5, 0.18, 0.5)
    m[0x31F] = under(_centred(bars(post, beam)))
    m[0x320] = under(_centred(bars(beam)))
    m[0x31D] = under(_centred(bars(post, (-0.2, 0.05, 0.2, 0.05))))
    m[0x31E] = under(_centred(bars(post, (-0.2, 0.95, 0.2, 0.95))))
    m[0x318] = under(_centred(bars(beam, (0.18, 0.05, 0.18, 0.95))))
    m[0x319] = under(_centred(bars(beam, (-0.18, 0.05, -0.18, 0.95))))
    half_ring = line("M .12 1 C -.12 1 -.12 0 .12 0", fine)
    m[0x31C] = under(_centred(half_ring))
    m[0x339] = under(_centred(mirror(half_ring)))
    m[0x348] = under(m[0x30E])

    # Cedilla: detached upstream shape if there is one, else drawn onto the letter
    native_cedilla = None
    if source.cedilla:
        donor = source.cedilla.small if lower else source.cedilla.cap
        native_cedilla = scale(build_marks(source.cedilla, donor)[CEDILLA], source.upm / source.cedilla.upm)
    pairs = [("Ç", "C", source.cap), ("ç", "c", source.small)]
    for char, plain, owner in pairs[::-1] if lower else pairs:
        if native_cedilla is None and (source.has(char) or char in source.donors):
            native_cedilla = _single(source.path(char), lambda b: b[3] < 0.12 * H) or _cut_cedilla(source.path(char), owner.g(plain), H)
    if native_cedilla is not None and source.config.bold:
        native_cedilla = _longer_neck(native_cedilla, H)
    if native_cedilla is not None:
        m[CEDILLA] = _centred(native_cedilla)
    else:
        q = (0.36 if stout else 0.34 if ink else 0.30) * span
        weight = min(0.85 * heavy, (0.36 if ink else 0.34 if stout else 0.3) * q)
        neck = 0.75 * weight / q
        pen = Nib(weight, min(max(light, 0.6 * weight), (0.9 if ink else 0.75) * weight), cap)
        if cap == "round":
            hook = parse("M .07 .13 L -.03 -.3 C .2 -.3 .42 -.36 .42 -.58 C .42 -.84 .08 -.96 -.3 -.82")
        else:  # neck and hook share the corner at the left
            hook = parse(f"M .07 .13 L -.03 -.3 M {-0.03 - neck / 2} -.3 L -.03 -.3 C .2 -.3 .42 -.36 .42 -.58 C .42 -.84 .08 -.96 -.3 -.82")
        segs = [tuple((x * q, y * q) for x, y in seg) for seg in hook]
        m[CEDILLA] = union(stroke(segs[:1], Nib(neck * q, neck * q, "butt")), stroke(segs[1:], pen, [1, 1.1, 0.8] if cap == "round" else [1, 1, 1.1, 0.8]))

    q = (0.42 if stout else 0.36) * span
    weight = min(0.95 * heavy, (0.38 if stout or ink else 0.33) * q)
    segs = [tuple((x * q, y * q) for x, y in seg) for seg in parse("M .1 .12 C -.12 -.06 -.34 -.3 -.34 -.5 C -.34 -.78 .02 -.84 .3 -.66")]
    m[OGONEK] = stroke(segs, Nib(weight, min(max(light, 0.35 * heavy), 0.8 * weight), cap), [0.55, 1.05, 0.7])
    q = 0.40 * span
    segs = [tuple((x * q, y * q) for x, y in seg) for seg in parse("M -.3 -.02 C .2 -.02 .42 .12 .4 .52")]
    m[HORN] = stroke(segs, Nib(heavy, max(light, 0.5 * heavy), cap), [0.6, 0.9, 1.15], ball_end=0 if style in ("sans", "wedge", "ink") else heavy * 1.05)

    # Overlays, centred on the origin
    m[0x334] = move(m[TILDE], 0, -center(m[TILDE])[1])
    m[0x335] = dash(0, 0.2 * u)
    m[0x336] = dash(0, 0.5 * u)
    m[0x337] = _centred(stroke(parse(f"M {-0.16 * u} {-0.2 * span} L {0.16 * u} {0.2 * span}"), even))
    m[0x338] = _centred(stroke(parse(f"M {-0.36 * u} {-0.62 * span} L {0.36 * u} {0.62 * span}"), even))

    # Contour tones
    low, hi = 0.25, 0.85
    tone = lambda spec: _centred(line(spec, Nib(tw, tw, cap)))
    m[0x1DC4] = tone(f"M -.3 {low} C -.2 {low} -.1 {low} 0 {low} C .1 {low} .2 .6 .3 {hi}")
    m[0x1DC5] = tone(f"M -.3 {hi} C -.2 .6 -.1 {low} 0 {low} C .1 {low} .2 {low} .3 {low}")
    m[0x1DC6] = tone(f"M -.3 {hi} C -.2 {hi} -.1 {hi} 0 {hi} C .1 {hi} .2 .5 .3 {low}")
    m[0x1DC7] = tone(f"M -.3 {low} C -.2 .5 -.1 {hi} 0 {hi} C .1 {hi} .2 {hi} .3 {hi}")

    # Ties span two letters: centred on the join
    wide = Nib(light, heavy * 0.9, cap)
    half = max(0.42 * case.w("o"), 0.3 * span)  # from the middle of one letter to that of the next
    span_two = lambda path: affine(path, a=2 * half / (path.bounds[2] - path.bounds[0]))
    m[0x361] = span_two(line("M -.62 .1 C -.4 1.1 .4 1.1 .62 .1", wide, [0.6, 1, 0.6]))
    m[0x35C] = under(flip(m[0x361]))
    m[0x35F] = under(dash(0, half), -0.05 * span)
    m[0x35E] = dash(my, half)
    m[0x360] = span_two(m[TILDE])
    m[0x35D] = span_two(m[BREVE])

    # Aliases with their own code points
    m[0x340], m[0x341] = m[GRAVE], m[ACUTE]
    m["dot"], m["comma"], m["gap"], m["high"] = dot0, comma, gap, high
    m["even"], m["span"], m["u"] = even, span, u
    return m
