"""Draw the weight halfway between two that were drawn.

The points of the two outlines rarely correspond, so their edges are matched first:
corners with corners, then what lies between them by place and direction. Every point
of the new outline is the middle of two that match.
"""

import math

from fontTools.otlLib.builder import buildPairPosClassesSubtable
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib.tables.otBase import ValueRecord

from .bold import add, at, curves, dot, draw_loop, fit_best, runs, slope, sub, tidy, unit
from .geometry import Path, glyph_path

STEP = 5  # units between samples
LONG = 30  # a line this long stays a line
SKIP = 90  # what it costs to leave a corner without a partner, in units of distance
TURN = 60  # weight of direction against distance


def halfway(p, q):
    return (p[0] + q[0]) / 2, (p[1] + q[1]) / 2


def area(contour):
    points = [at(curve, i / 8) for curve, _ in contour for i in range(8)]
    return sum(p[0] * q[1] - q[0] * p[1] for p, q in zip(points, points[1:] + points[:1])) / 2


def box(contour):
    xs, ys = zip(*(at(curve, i / 8) for curve, _ in contour for i in range(8)))
    return min(xs), min(ys), max(xs), max(ys)


def turned(contour):
    """The same contour, travelled the other way."""
    return [(curve[::-1], straight) for curve, straight in reversed(contour)]


def partners(ones, others):
    """Pair the contours of two glyphs that lie in the same place and are both ink, or both holes."""
    frame = lambda cs: [f(v) for f, v in zip((min, min, max, max), zip(*map(box, cs)))]
    a, b = frame(ones), frame(others)

    def place(contour, f):
        x0, y0, x1, y1 = box(contour)
        w, h = max(f[2] - f[0], 1), max(f[3] - f[1], 1)
        return (x0 - f[0]) / w, (y0 - f[1]) / h, (x1 - f[0]) / w, (y1 - f[1]) / h

    left, out = list(others), []
    for one in ones:
        best = min(left, key=lambda c: math.dist(place(one, a), place(c, b)))
        left.remove(best)
        out.append((one, best if area(one) * area(best) > 0 else turned(best)))
    return out


def matched(ones, others, fit):
    """Pairs of corners, as indices into the runs of both contours, in order around the first."""
    corner = lambda rs, i: (rs[i][0][0][0], slope(rs[i - 1][-1][0], 1), slope(rs[i][0][0], 0))
    a, b = ([corner(rs, i) for i in range(len(rs))] for rs in (ones, others))
    price = lambda p, q: math.dist(p[0], fit(q[0])) + TURN * (2 - dot(p[1], q[1]) - dot(p[2], q[2]))
    n, m, best = len(a), len(b), None
    for shift in range(m):
        cost = [[(i + j) * SKIP for j in range(m + 1)] for i in range(n + 1)]
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                both = cost[i - 1][j - 1] + price(a[i - 1], b[(j - 1 + shift) % m])
                cost[i][j] = min(both, cost[i - 1][j] + SKIP, cost[i][j - 1] + SKIP)
        if best is None or cost[n][m] < best[0]:
            best = cost[n][m], shift, cost
    _, shift, cost = best
    i, j, pairs = n, m, []
    while i and j:
        if cost[i][j] == cost[i - 1][j] + SKIP:
            i -= 1
        elif cost[i][j] == cost[i][j - 1] + SKIP:
            j -= 1
        else:
            i, j = i - 1, j - 1
            pairs.append((i, (j + shift) % m))
    return pairs[::-1]


def sampled(segments):
    """[(point, direction, a joint between two segments that has to be kept)]"""
    out = []
    for n, (curve, straight) in enumerate(segments):
        length = sum(math.dist(at(curve, i / 8), at(curve, (i + 1) / 8)) for i in range(8))
        count = max(2, round(length / STEP))
        line = straight and length >= LONG
        if out and (line or keep or dot(out[-1][1], slope(curve, 0)) < 0.97):
            out[-1] = (*out[-1][:2], True)
        out += [(at(curve, i / count), slope(curve, i / count), False) for i in range(0 if not out else 1, count + 1)]
        keep = line
    return out


def walk(ones, others):
    """Go along two rows of samples together, and yield the index in each at every step."""
    n, m = len(ones), len(others)
    head, tail = sub(ones[0][0], others[0][0]), sub(ones[-1][0], others[-1][0])
    place = [add(add(p, head, 1 - j / (m - 1)), tail, j / (m - 1)) for j, (p, _, _) in enumerate(others)]
    price = lambda i, j: math.dist(ones[i][0], place[j]) + TURN * (1 - dot(ones[i][1], others[j][1]))
    cost = [[math.inf] * m for _ in range(n)]
    for i in range(n):
        for j in range(m):
            before = min(
                cost[i - 1][j - 1] if i and j else math.inf, 1 + cost[i - 1][j] if i else math.inf, 1 + cost[i][j - 1] if j else math.inf
            )
            cost[i][j] = price(i, j) + (before if i or j else 0)
    i, j, out = n - 1, m - 1, [(n - 1, m - 1)]
    while i or j:
        steps = [(cost[i - 1][j - 1], i - 1, j - 1)] if i and j else []
        steps += [(1 + cost[i - 1][j], i - 1, j)] if i else []
        steps += [(1 + cost[i][j - 1], i, j - 1)] if j else []
        _, i, j = min(steps)
        out.append((i, j))
    return out[::-1]


def straight(samples):
    a, b = samples[0], samples[-1]
    n = unit(sub(b, a))
    return math.dist(a, b) > 1 and all(abs(n[0] * (p[1] - a[1]) - n[1] * (p[0] - a[0])) < 0.8 for p in samples)


def draw_between(pen, ones, others):
    """The run between two corners."""
    ones, others = sampled(ones), sampled(others)
    steps = walk(ones, others)
    cuts = [0]
    for k, (i, j) in enumerate(steps[1:-1], 1):
        if (ones[i][2] or others[j][2]) and k - cuts[-1] > 1 and math.dist(halfway(ones[i][0], others[j][0]), middle(ones, others, steps[cuts[-1]])) > 6:
            cuts.append(k)
    cuts.append(len(steps) - 1)
    for a, b in zip(cuts, cuts[1:]):
        part = steps[a : b + 1]
        points = [middle(ones, others, s) for s in part]
        if straight([ones[i][0] for i, _ in part]) and straight([others[j][0] for _, j in part]):
            pen.lineTo(points[-1])
            continue
        along = [unit(add(ones[i][1], others[j][1])) for i, j in part]
        # at a joint the direction before it and after it may differ
        start = unit(add(leaving(ones, part[0][0]), leaving(others, part[0][1])))
        fit_best(pen, tidy(points), start, along[-1], along)


def leaving(samples, i):
    return unit(sub(samples[i + 1][0], samples[i][0])) if samples[i][2] and i + 1 < len(samples) else samples[i][1]


def middle(ones, others, step):
    return halfway(ones[step[0]][0], others[step[1]][0])


def alike(one, other):
    """Do these contours have the same segments, each going the same way?"""
    return len(one) == len(other) and all(
        s == t and all(dot(slope(p, k), slope(q, k)) > 0.6 for k in (0, 1)) for (p, s), (q, t) in zip(one, other)
    )


def blended(one, other):
    """The outline halfway between two."""
    ones, others = curves(one), curves(other)
    assert len(ones) == len(others)
    out = Path()
    pen = out.getPen()
    for a, b in partners(ones, others):
        turns = [b[i:] + b[:i] for i in range(len(b))] if len(a) == len(b) else []
        same = [t for t in turns if alike(a, t)]
        if same:
            b = min(same, key=lambda t: sum(math.dist(p[0], q[0]) for (p, _), (q, _) in zip(a, t)))
            pen.moveTo(halfway(a[0][0][0], b[0][0][0]))
            for (p, line), (q, _) in zip(a, b):
                points = [halfway(u, v) for u, v in zip(p, q)]
                pen.lineTo(points[3]) if line else pen.curveTo(*points[1:])
            pen.closePath()
            continue
        ra, rb = runs(a), runs(b)
        (x0, y0, x1, y1), (u0, v0, u1, v1) = box(a), box(b)
        fit = lambda p: (x0 + (p[0] - u0) * (x1 - x0) / max(u1 - u0, 1), y0 + (p[1] - v0) * (y1 - y0) / max(v1 - v0, 1))
        pairs = matched(ra[0], rb[0], fit) if ra[1] and rb[1] else []
        if not pairs:
            rows = []
            for contour in (a, b):
                top = max(range(len(contour)), key=lambda i: contour[i][0][0][1])
                rows.append(sampled(contour[top:] + contour[:top]))
            points = [middle(*rows, s) for s in walk(*rows)]
            draw_loop(pen, tidy(points)[:-1])
            continue
        pen.moveTo(halfway(ra[0][pairs[0][0]][0][0][0], rb[0][pairs[0][1]][0][0][0]))
        for (i, j), (k, l) in zip(pairs, pairs[1:] + pairs[:1]):
            between = lambda rs, s, e: [seg for n in range((e - s - 1) % len(rs) + 1) for seg in rs[(s + n) % len(rs)]]
            draw_between(pen, between(ra[0], i, k), between(rb[0], j, l))
        pen.closePath()
    return out


def kerning(font, first, second):
    """What the font adds between two glyphs. The first table that knows the first glyph decides."""
    for lookup in font["GPOS"].table.LookupList.Lookup:
        for table in lookup.SubTable if lookup.LookupType == 2 else ():
            if first not in table.Coverage.glyphs:
                continue
            if table.Format == 1:
                for record in table.PairSet[table.Coverage.glyphs.index(first)].PairValueRecord:
                    if record.SecondGlyph == second:
                        return record.Value1.XAdvance if record.Value1 else 0
                continue
            record = table.Class1Record[table.ClassDef1.classDefs.get(first, 0)].Class2Record[table.ClassDef2.classDefs.get(second, 0)]
            return getattr(record.Value1, "XAdvance", 0) if record.Value1 else 0
    return 0


def blend_kerning(font, other, partner):
    """Kern every pair halfway between the two fonts. `partner`: {glyph: glyph in the other}.

    The two sort their letters into different classes, so the pairs are worked out one by
    one, and letters that turn out to kern alike then share a class.
    """
    glyphs = sorted(partner, key=font.getGlyphID)
    value = lambda a, b: round((kerning(font, a, b) + kerning(other, partner[a], partner[b])) / 2)
    rows = {a: tuple(value(a, b) for b in glyphs) for a in glyphs}
    columns = dict(zip(glyphs, zip(*rows.values())))

    def classes(lines):
        out = {}
        for glyph, line in lines.items():
            if any(line):
                out.setdefault(line, []).append(glyph)
        return [tuple(names) for names in out.values()]

    index = {glyph: i for i, glyph in enumerate(glyphs)}
    pairs = {}
    for ones in classes(rows):
        for twos in classes(columns):
            record = ValueRecord()
            record.XAdvance = rows[ones[0]][index[twos[0]]]
            pairs[ones, twos] = record, None
    table = buildPairPosClassesSubtable(pairs, font.getReverseGlyphMap(), valueFormat1=4, valueFormat2=0)
    lookups = [lookup for lookup in font["GPOS"].table.LookupList.Lookup if lookup.LookupType == 2]
    assert len(lookups) == 1
    lookups[0].SubTable, lookups[0].SubTableCount = [table], 1


def draw_blend(font, other):
    """Turn a CFF font into the one halfway to `other`."""
    top = font["CFF "].cff.topDictIndex[0]
    here, there = font.getBestCmap(), other.getBestCmap()
    partner = {name: there[code] for code, name in here.items() if code in there}
    glyphs, theirs, metrics = font.getGlyphSet(), other.getGlyphSet(), font["hmtx"].metrics
    drawn = {}
    for name, twin in partner.items():
        one, two = glyph_path(glyphs, name), glyph_path(theirs, twin)
        path = blended(one, two) if len(list(one.segments)) else one
        drawn[name] = path, round((metrics[name][0] + other["hmtx"][twin][0]) / 2)
    for name, (path, advance) in drawn.items():
        pen = T2CharStringPen(advance - top.Private.nominalWidthX, None, roundTolerance=0.5)
        path.draw(pen)
        top.CharStrings[name] = pen.getCharString(private=top.Private, globalSubrs=font["CFF "].cff.GlobalSubrs)
        metrics[name] = advance, round(path.bounds[0]) if len(list(path.segments)) else 0
    blend_kerning(font, other, partner)


def name_semibold(font):
    """A family of its own in Word and the like, which know four styles; the Semibold of the regular's family elsewhere."""
    names = font["name"]
    family = names.getDebugName(16)
    postscript, revision = family.replace(" ", "") + "Semibold", names.getDebugName(3).partition(";")[0]
    for record in list(names.names):
        text = {1: f"{family} Semibold", 2: "Regular", 3: f"{revision};{postscript}", 4: f"{family} Semibold", 6: postscript, 17: "Semibold"}.get(record.nameID)
        if text:
            names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
    cff = font["CFF "].cff
    cff.fontNames = [postscript]
    cff.topDictIndex[0].FullName, cff.topDictIndex[0].Weight = f"{family} Semibold", "Semibold"
    font["OS/2"].usWeightClass = 600
