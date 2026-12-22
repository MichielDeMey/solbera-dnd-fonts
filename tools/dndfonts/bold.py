"""Draw a Bold from a regular, point by point.

Widening a finished outline evenly (what programs do for a missing Bold) thickens
hairlines and serifs as much as stems and makes every letter taller. Here every edge
moves by what its own stroke needs: stems take most of the weight, hairlines little,
heights stay. Between its corners every curve is then drawn anew through the moved
edge, so it runs as smoothly as in the regular, or smoother.
"""

import math
from bisect import bisect
from dataclasses import dataclass, field, replace

from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen

from .geometry import Path, glyph_path, union

WEIGHT_BOLD = 700
MAC_BOLD = 1 << 0
SELECTION_BOLD, SELECTION_REGULAR = 1 << 5, 1 << 6


@dataclass(frozen=True)
class Weight:
    """How much a stroke gains, by its thickness in the regular: [(thickness, gain), ...]"""

    gains: tuple
    # beyond this it is no stroke but the length of one
    widest: float = 170
    # gain where a stroke ends
    ends: float = 8
    # round dots look heavier than strokes, so they get only this part of the gain
    dots: float = 0.72
    # what the ink of a letter gains in width, and with it the advance
    wider: float = 32
    # {letter: parts redrawn by hand}, see redrawn.py
    redrawn: dict = field(default_factory=dict)

    def gain(self, thickness):
        points = self.gains
        if thickness <= points[0][0]:
            return points[0][1]
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if thickness <= x1:
                return y0 + (y1 - y0) * (thickness - x0) / (x1 - x0)
        return points[-1][1]


def add(p, q, k=1.0):
    return p[0] + k * q[0], p[1] + k * q[1]


def sub(p, q):
    return p[0] - q[0], p[1] - q[1]


def dot(p, q):
    return p[0] * q[0] + p[1] * q[1]


def unit(p):
    length = math.hypot(*p)
    return (p[0] / length, p[1] / length) if length > 1e-9 else (0.0, 0.0)


def left(p):
    return -p[1], p[0]


def at(curve, t):
    a, b, c, d = curve
    u = 1 - t
    k = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
    return tuple(sum(w * p[i] for w, p in zip(k, curve)) for i in (0, 1))


def slope(curve, t):
    a, b, c, d = curve
    u = 1 - t
    k = 3 * u * u, 6 * u * t, 3 * t * t
    v = tuple(sum(w * (q[i] - p[i]) for w, p, q in zip(k, curve, curve[1:])) for i in (0, 1))
    return unit(v) if math.hypot(*v) > 1e-6 else unit(sub(d, a))


def curves(path):
    """Contours as lists of cubic segments; lines become cubics with handles on them."""
    pen = RecordingPen()
    path.draw(pen)
    out, now, start = [], None, None
    line = lambda p, q: (p, add(p, sub(q, p), 1 / 3), add(p, sub(q, p), 2 / 3), q)
    for op, points in pen.value:
        if op == "moveTo":
            start = now = points[0]
            out.append([])
        elif op == "lineTo":
            if math.dist(now, points[0]) > 0.5:
                out[-1].append((line(now, points[0]), True))
                now = points[0]
        elif op == "curveTo":
            out[-1].append(((now, *points), False))
            now = points[-1]
        elif op == "qCurveTo":
            # what the boolean operations return
            *offs, last = points
            for i, off in enumerate(offs):
                to = last if i == len(offs) - 1 else add(off, sub(offs[i + 1], off), 0.5)
                curve = now, add(now, sub(off, now), 2 / 3), add(to, sub(off, to), 2 / 3), to
                if math.dist(now, to) > 0.5:
                    out[-1].append((curve, False))
                    now = to
        elif now and math.dist(now, start) > 0.5:
            out[-1].append((line(now, start), True))
        elif now and out[-1]:
            segment, straight = out[-1][-1]
            out[-1][-1] = ((*segment[:3], start), straight)
    return [c for c in out if len(c) > 1]


def crossings(edges, origin, direction):
    """(distance, direction of the edge) for all edges met from `origin` along `direction`."""
    n = left(direction)
    out = []
    for p, q in edges:
        a, b = dot(sub(p, origin), n), dot(sub(q, origin), n)
        if (a > 0) != (b > 0):
            distance = dot(sub(add(p, sub(q, p), a / (a - b)), origin), direction)
            if distance > 0:
                out.append((distance, unit(sub(q, p))))
    return out


def outward(contour, edges):
    """+1 if the left of the direction of travel is outside the ink, else -1."""
    votes = 0
    for curve, _ in contour:
        probe = add(at(curve, 0.5), left(slope(curve, 0.5)), 0.7)
        votes += -1 if len(crossings(edges, probe, (0.8, 0.6))) % 2 else 1
    return 1 if votes > 0 else -1


STEP = 4  # units between samples
LONG = 30  # a line at least this long stays a line
CORNER = math.cos(math.radians(24))
NEAR = 40  # units from a corner that its move can reach
BLEND = 14  # units over which a change of weight is spread
HOLLOW = 30  # how far a hollow looks for the strokes it joins
STEEPEST = 0.12  # the most an edge moves out more per unit along it


@dataclass
class Sample:
    point: tuple
    along: tuple
    where: float  # distance along the run
    line: int  # which line it is on; -1 on a curve
    move: tuple = (0.0, 0.0)
    hollow: bool = False


def runs(contour):
    """A contour cut at its corners. Each run is a list of segments."""
    corners = [i for i, (curve, _) in enumerate(contour) if dot(slope(contour[i - 1][0], 1), slope(curve, 0)) < CORNER]
    if not corners:
        return [contour], False
    ends = corners[1:] + [corners[0] + len(contour)]
    return [[contour[i % len(contour)] for i in range(a, b)] for a, b in zip(corners, ends)], True


def sampled(run):
    out, where = [], 0.0
    for index, (curve, straight) in enumerate(run):
        points = [at(curve, i / 16) for i in range(17)]
        length = sum(math.dist(p, q) for p, q in zip(points, points[1:]))
        count = max(2, round(length / STEP))
        line = index if straight and length >= LONG else -1
        for i in range(count):
            t = (i + 0.5) / count
            out.append(Sample(at(curve, t), slope(curve, t), where + t * length, line))
        where += length
    return out, where


def weigh(samples, normal, edges, weight, closed):
    """Decide how the edge moves at every sample.

    A sample on a stroke moves out by half of what the stroke gains, straight away from
    it, and so do round ends. In the hollow where a stem runs into its serif the edge has
    to satisfy both: sideways it follows the stem, up or down the serif, so the hollow
    keeps its shape.
    """
    wishes, hollow = [], set()
    for i, s in enumerate(samples):
        n = normal(s.along)
        hits = crossings(edges, add(s.point, n, -0.3), (-n[0], -n[1]))
        distance, across = min(hits, default=(1e4, (0, 0)))
        # only where the far side runs along does the distance mean a stroke's thickness
        if distance < weight.widest and dot(across, s.along) < -0.8:
            wishes.append([s.where, n, weight.gain(distance) / 2, s.line])
        else:
            before, after = samples[max(i - 2, 0)].along, samples[min(i + 2, len(samples) - 1)].along
            if (before[0] * after[1] - before[1] * after[0]) * dot(n, left(s.along)) >= 0:
                hollow.add(i)
    if not wishes:
        wishes = [[s.where, normal(s.along), weight.ends / 2, s.line] for s in samples]
    total = samples[-1].where
    apart = lambda a, b: min(abs(a - b), total - abs(a - b)) if closed else abs(a - b)
    for line in {w[3] for w in wishes} - {-1}:
        part = [w for w in wishes if w[3] == line]
        middle = sorted(w[2] for w in part)[len(part) // 2]
        for w in part:
            w[2] = middle
    # weight builds up gradually along an edge that keeps its direction
    calm = [min(o[2] + STEEPEST * apart(w[0], o[0]) for o in wishes if dot(w[1], o[1]) > 0.75) for w in wishes]
    for w, move in zip(wishes, calm):
        if w[3] < 0:
            w[2] = move
    for i, s in enumerate(samples):
        n = normal(s.along)
        if s.line >= 0:
            found = [w for w in wishes if w[3] == s.line]
            amount = found[0][2] if found else min(wishes, key=lambda w: apart(w[0], s.where))[2]
            s.move = tuple(amount * v for v in n)
            continue
        s.hollow = i in hollow
        if not s.hollow:
            near = [(max(dot(n, w[1]), 0.05) ** 2 / (1 + (apart(w[0], s.where) / BLEND) ** 2) ** 2, w[2]) for w in wishes]
            amount = sum(k * v for k, v in near) / sum(k for k, _ in near)
            s.move = tuple(amount * v for v in n)
            continue
        a = b = c = u = v = 0.0
        for where, m, amount, _ in wishes:
            k = 1 / (1 + (apart(where, s.where) / HOLLOW) ** 2) ** 2
            a, b, c = a + k * m[0] * m[0], b + k * m[0] * m[1], c + k * m[1] * m[1]
            u, v = u + k * m[0] * amount, v + k * m[1] * amount
        rest = 0.004 * (a + c)
        a, c = a + rest, c + rest
        det = a * c - b * b
        s.move = (u * c - v * b) / det, (v * a - u * b) / det
    # curves take over the move of the lines they join
    start = 0
    while start < len(samples):
        stop = start
        while stop < len(samples) and samples[stop].line == samples[start].line:
            stop += 1
        if samples[start].line < 0:
            part = samples[start:stop]
            head = sub(samples[start - 1].move, part[0].move) if start else (0, 0)
            tail = sub(samples[stop].move, part[-1].move) if stop < len(samples) else (0, 0)
            for i, s in enumerate(part):
                k = (i + 0.5) / len(part)
                s.move = add(add(s.move, head, (1 - k) ** 2), tail, k**2)
        start = stop


def meet(p, da, na, db, nb, convex):
    """The corner where two moved edges meet."""
    turn = na[0] * nb[1] - na[1] * nb[0]
    if abs(turn) < 0.05:
        return add(p, na, da)
    x, y = (da * nb[1] - db * na[1]) / turn, (na[0] * db - nb[0] * da) / turn
    # points stay blunt, but a wedge of white between two strokes really moves this far
    reach, limit = math.hypot(x, y), (2.5 if convex else 9) * max(da, db)
    k = limit / reach if reach > limit else 1
    return add(p, (x, y), k)


def is_dot(contour):
    points = [at(curve, t) for curve, _ in contour for t in (0, 0.25, 0.5, 0.75)]
    (x0, x1), (y0, y1) = ((min(v), max(v)) for v in zip(*points))
    w, h = x1 - x0, y1 - y0
    area = abs(sum(p[0] * q[1] - p[1] * q[0] for p, q in zip(points, points[1:] + points[:1]))) / 2
    return max(w, h) < 170 and 0.8 < w / h < 1.25 and 0.7 < area / (w * h) < 0.82


def redraw(path, parts):
    """Replace stretches of the outline: "x,y C x,y x,y x,y L x,y ..."."""
    pen = RecordingPen()
    path.draw(pen)
    contours = []
    for op, points in pen.value:
        if op == "moveTo":
            contours.append([])
            now = points[0]
        elif op in ("lineTo", "curveTo"):
            contours[-1].append((now, op, points))
            now = points[-1]
        elif op == "closePath" and math.dist(now, contours[-1][0][0]) > 0.01:
            contours[-1].append((now, "lineTo", (contours[-1][0][0],)))
    for part in parts:
        words = [tuple(map(float, w.split(","))) if "," in w else w for w in part.split()]
        now, new = words[0], []
        i = 1
        while i < len(words):
            count = {"C": 3, "L": 1}[words[i]]
            points = tuple(words[i + 1 : i + 1 + count])
            new.append((now, "curveTo" if count == 3 else "lineTo", points))
            now, i = points[-1], i + 1 + count
        index, a, b = find_ends(contours, words[0], now, part)
        old = contours[index]
        # the stretch meant is the one that runs near the new drawing
        drawn = [p for start, _, points in new for p in [start, *points]]
        nodes = lambda i, j: [old[(i + n) % len(old)][0] for n in range(1, (j - i) % len(old))]
        off = lambda i, j: max((min(math.dist(p, q) for q in drawn) for p in nodes(i, j)), default=0)
        if off(a, b) > off(b, a):
            # written against the direction of the outline
            a, b = b, a
            new = [(points[-1], op, (*points[-2::-1], start)) for start, op, points in reversed(new)]
        kept = [old[(b + i) % len(old)] for i in range((a - b) % len(old))]
        # the ends stay exactly where they were
        new[0] = (old[a][0], *new[0][1:])
        new[-1] = (*new[-1][:2], (*new[-1][2][:-1], old[b][0]))
        contours[index] = new + kept
    out = Path()
    pen = out.getPen()
    for contour in contours:
        pen.moveTo(contour[0][0])
        for _, op, points in contour:
            getattr(pen, op)(*points)
        pen.closePath()
    return out


def find_ends(contours, start, end, part):
    for index, contour in enumerate(contours):
        a, b = (min(range(len(contour)), key=lambda i: math.dist(contour[i][0], p)) for p in (start, end))
        if a != b and math.dist(contour[a][0], start) < 2.5 and math.dist(contour[b][0], end) < 2.5:
            return index, a, b
    raise ValueError(f"no outline between the ends of {part!r}")


def bolder(path, weight):
    """The outline with every edge moved out by half of what its stroke gains."""
    whole = union(path)
    if abs(abs(whole.area) - abs(path.area)) > 1:
        path = whole  # it was drawn in overlapping parts
    contours = curves(path)
    edges = []
    for contour in contours:
        for curve, straight in contour:
            steps = 1 if straight else 12
            points = [at(curve, i / steps) for i in range(steps + 1)]
            edges += zip(points, points[1:])
    out = Path()
    pen = out.getPen()
    for contour in contours:
        side = outward(contour, edges)
        pieces, cornered = runs(contour)
        normal = lambda along: tuple(side * v for v in left(along))
        mine = replace(weight, gains=tuple((t, g * weight.dots) for t, g in weight.gains)) if is_dot(contour) else weight
        rows = []
        for piece in pieces:
            samples, _ = sampled(piece)
            weigh(samples, normal, edges, mine, not cornered)
            rows.append(samples)
        if not cornered:
            points = [add(s.point, s.move) for s in rows[0]]
            draw_loop(pen, points)
            continue
        joints = []
        for i, piece in enumerate(pieces):
            a, b = slope(pieces[i - 1][-1][0], 1), slope(piece[0][0], 0)
            na, nb = normal(a), normal(b)
            da, db = dot(rows[i - 1][-1].move, na), dot(rows[i][0].move, nb)
            joints.append(meet(piece[0][0][0], da, na, db, nb, side * (a[0] * b[1] - a[1] * b[0]) < 0))
        pen.moveTo(joints[0])
        for i, (piece, samples) in enumerate(zip(pieces, rows)):
            draw_run(pen, piece, samples, joints[i], joints[(i + 1) % len(joints)])
        pen.closePath()
    return out


def draw_run(pen, piece, samples, start, end):
    """Lines stay lines; what lies between them is fitted with curves."""
    first, last = slope(piece[0][0], 0), slope(piece[-1][0], 1)
    moved = lambda s: add(s.point, s.move)
    # moving in at a corner may overtake the first or last few samples
    kept = list(samples)
    while kept and kept[0].where < NEAR and dot(sub(moved(kept[0]), start), first) < 0.5:
        kept.pop(0)
    while kept and samples[-1].where - kept[-1].where < NEAR and dot(sub(end, moved(kept[-1])), last) < 0.5:
        kept.pop()
    kept = yielding(kept, moved)
    groups = []
    for s in kept:
        if groups and groups[-1][0].line == s.line:
            groups[-1].append(s)
        else:
            groups.append([s])
    now, heading = start, first
    if not groups:
        pen.lineTo(end)
        return
    for g, group in enumerate(groups):
        final = g == len(groups) - 1
        if group[0].line >= 0:
            if final:
                pen.lineTo(end)
            else:
                # stop where the line itself stopped
                corner = piece[group[0].line][0][3]
                now, heading = add(corner, group[0].move), group[0].along
                pen.lineTo(now)
            continue
        if final:
            target, arrive = end, last
        else:
            following = groups[g + 1][0]
            target = add(piece[following.line][0][0], following.move)
            arrive = following.along
        points = [now, *(moved(s) for s in group), target]
        fit_best(pen, tidy(points), heading, arrive, [heading, *(s.along for s in group), arrive])
        now, heading = target, arrive


def yielding(samples, moved):
    """Hollows keep their shape; edges beside them give up what a hollow moved over."""
    out = []
    for s in samples:
        if s.hollow:
            while out and not out[-1].hollow and out[-1].line < 0 and dot(sub(moved(s), moved(out[-1])), s.along) < 0.5:
                out.pop()
        elif out and out[-1].hollow and s.line < 0 and dot(sub(moved(s), moved(out[-1])), out[-1].along) < 0.5:
            continue
        out.append(s)
    return out


def tidy(points):
    """Without points that double back or sit on top of each other."""
    out = [points[0]]
    for p in points[1:-1]:
        if math.dist(p, out[-1]) > 0.5 and math.dist(p, points[-1]) > 0.5:
            if len(out) < 2 or dot(sub(p, out[-1]), sub(out[-1], out[-2])) > 0:
                out.append(p)
    return [*out, points[-1]]


TOLERANCE = 1.3


def heading_at(points, i, reach=3):
    a, b = points[max(0, i - reach)], points[min(len(points) - 1, i + reach)]
    return unit(sub(b, a))


def square(along):
    """Snap a nearly level or upright direction, so extremes are true extremes."""
    if abs(along[1]) < 0.12:
        return (math.copysign(1, along[0]), 0.0)
    if abs(along[0]) < 0.12:
        return (0.0, math.copysign(1, along[1]))
    return along


def extremes(points):
    """Indices where the curve turns back horizontally or vertically."""
    out = []
    for axis in (0, 1):
        for i in range(4, len(points) - 4):
            before, after = points[i][axis] - points[i - 4][axis], points[i + 4][axis] - points[i][axis]
            if before * after <= 0 and abs(before) + abs(after) > 0:
                window = range(i - 3, i + 4)
                values = [points[j][axis] for j in window]
                if points[i][axis] in (max(values), min(values)) and all(abs(i - j) > 4 for j in out):
                    out.append(i)
    return sorted(out)


def wobble(directions):
    """Degrees of turning back in a row of directions that should bend one way."""
    turns = [math.degrees(math.atan2(a[0] * b[1] - a[1] * b[0], dot(a, b))) for a, b in zip(directions, directions[1:])]
    return min(sum(t for t in turns if t > 0), -sum(t for t in turns if t < 0))


def fit_best(pen, points, start, end, drawn):
    """As close as possible, but where the regular bends one way the bold does too."""
    # a few degrees are only sloppy drawing in the regular; more is meant
    limit = wobble(drawn) + 3 if wobble(drawn) > 12 else 2.5
    best = None
    for tolerance in (TOLERANCE, 2, 3, 4.5, 6.5, 9):
        trial = RecordingPen()
        fit_through(trial, points, start, end, tolerance)
        now, directions = points[0], [start]
        for _, (b, c, d) in trial.value:
            directions += [slope((now, b, c, d), i / 10) for i in range(11)]
            now = d
        extra = wobble([*directions, end])
        if best is None or extra < best[0] - 1:
            best = extra, trial
        if extra <= limit:
            break
    best[1].replay(pen)


def fit_through(pen, points, start, end, tolerance):
    cuts = [0, *extremes(points), len(points) - 1]
    for a, b in zip(cuts, cuts[1:]):
        first = start if a == 0 else square(heading_at(points, a))
        last = end if b == len(points) - 1 else square(heading_at(points, b))
        fit(pen, points[a : b + 1], first, last, tolerance)


def draw_loop(pen, points):
    """A closed curve without corners, starting at an extreme."""
    top = max(range(len(points)), key=lambda i: points[i][1])
    points = points[top:] + points[:top]
    points = [points[0], *(p for p in points[1:])]
    along = square(unit(sub(points[1], points[-1])))
    pen.moveTo(points[0])
    fit_through(pen, [*points, points[0]], along, along, TOLERANCE)
    pen.closePath()


def fit(pen, points, start, end, tolerance, depth=0):
    """Cubic curves through a row of points, split only where one is not enough."""
    p0, p3 = points[0], points[-1]
    chord = math.dist(p0, p3)
    if len(points) < 3 or chord < 3:
        third = chord / 3
        pen.curveTo(add(p0, start, third), add(p3, end, -third), p3)
        return
    lengths = [0.0]
    for p, q in zip(points, points[1:]):
        lengths.append(lengths[-1] + math.dist(p, q))
    ts = [v / lengths[-1] for v in lengths]
    back = (-end[0], -end[1])
    curve = None
    for _ in range(6):
        h1, h2 = handle_lengths(points, ts, start, back, lengths[-1])
        curve = p0, add(p0, start, h1), add(p3, back, h2), p3
        ts = [reproject(curve, p, t) for p, t in zip(points, ts)]
    errors = [math.dist(at(curve, t), p) for p, t in zip(points, ts)]
    worst = max(range(len(points)), key=errors.__getitem__)
    if errors[worst] <= tolerance or depth > 4 or len(points) < 8:
        pen.curveTo(*curve[1:])
        return
    worst = min(max(worst, 3), len(points) - 4)
    along = heading_at(points, worst)
    fit(pen, points[: worst + 1], start, along, tolerance, depth + 1)
    fit(pen, points[worst:], along, end, tolerance, depth + 1)


def reproject(curve, p, t):
    """One Newton step towards the parameter of the curve nearest to p."""
    a, b, c, d = curve
    u = 1 - t
    gap = sub(at(curve, t), p)
    first = tuple(3 * (u * u * (b[i] - a[i]) + 2 * u * t * (c[i] - b[i]) + t * t * (d[i] - c[i])) for i in (0, 1))
    second = tuple(6 * (u * (c[i] - 2 * b[i] + a[i]) + t * (d[i] - 2 * c[i] + b[i])) for i in (0, 1))
    slope_ = dot(first, first) + dot(gap, second)
    return min(1.0, max(0.0, t - dot(gap, first) / slope_)) if abs(slope_) > 1e-9 else t


def handle_lengths(points, ts, start, back, length):
    p0, p3 = points[0], points[-1]
    m11 = m12 = m22 = r1 = r2 = 0.0
    for t, point in zip(ts, points):
        u = 1 - t
        w0, w1, w2, w3 = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        rest = sub(sub(point, (p0[0] * (w0 + w1), p0[1] * (w0 + w1))), (p3[0] * (w2 + w3), p3[1] * (w2 + w3)))
        v1, v2 = (start[0] * w1, start[1] * w1), (back[0] * w2, back[1] * w2)
        m11, m12, m22 = m11 + dot(v1, v1), m12 + dot(v1, v2), m22 + dot(v2, v2)
        r1, r2 = r1 + dot(v1, rest), r2 + dot(v2, rest)
    # a slight pull to even handles keeps short pieces from kinking
    pull = 0.01 * (m11 + m22) + 1e-9
    m11, m22, r1, r2 = m11 + pull, m22 + pull, r1 + pull * length / 3, r2 + pull * length / 3
    det = m11 * m22 - m12 * m12
    h1, h2 = (r1 * m22 - r2 * m12) / det, (r2 * m11 - r1 * m12) / det
    return tuple(min(max(h, 0.08 * length), 0.9 * length) for h in (h1, h2))


def fitted(bold, regular, wider, low):
    """Back to the regular's heights, and `wider` than its ink from the same left edge.

    Signs smaller than `low` (dots, quotes, dashes) just grow, from the baseline if they
    stand on it, else from their middle.
    """
    x0, y0, x1, y1 = bold.bounds
    a0, b0, a1, b1 = regular.bounds
    if b1 - b0 < low:
        dy = b0 - y0 if abs(b0) < 0.05 * low else (b0 + b1 - y0 - y1) / 2
        return bold.transform(1, 0, 0, 1, (a0 + a1 + wider - x0 - x1) / 2, dy)
    sx, sy = (a1 - a0 + wider) / (x1 - x0), (b1 - b0) / (y1 - y0) if y1 - y0 else 1
    return bold.transform(sx, 0, 0, sy, a0 - x0 * sx, b0 - y0 * sy)


def draw_bold(font, weight):
    """Replace every glyph of a CFF font by its bold."""
    top = font["CFF "].cff.topDictIndex[0]
    glyphs, metrics = font.getGlyphSet(), font["hmtx"].metrics
    capital = glyph_path(glyphs, font.getBestCmap()[ord("H")]).bounds
    paths = {name: glyph_path(glyphs, name) for name in font.getGlyphOrder()}
    redrawn = {font.getBestCmap()[ord(letter)]: parts for letter, parts in weight.redrawn.items()}
    for name, path in paths.items():
        advance, side = metrics[name][0], 0
        advance += weight.wider if advance else 0
        if len(list(path.segments)):
            path = fitted(bolder(path, weight), path, weight.wider, 0.5 * (capital[3] - capital[1]))
            path = redraw(path, redrawn.get(name, ()))
            side = round(path.bounds[0])
        pen = T2CharStringPen(advance - top.Private.nominalWidthX, None, roundTolerance=0.5)
        path.draw(pen)
        top.CharStrings[name] = pen.getCharString(private=top.Private, globalSubrs=font["CFF "].cff.GlobalSubrs)
        metrics[name] = (advance, side)


def name_bold(font):
    """Sold as the Bold of the regular, so the B button in Word and the like finds it."""
    names = font["name"]
    family = names.getDebugName(16)
    postscript = names.getDebugName(6).removesuffix(names.getDebugName(17)) + "Bold"
    revision = names.getDebugName(3).partition(";")[0]
    for record in list(names.names):
        text = {2: "Bold", 3: f"{revision};{postscript}", 4: f"{family} Bold", 6: postscript, 17: "Bold"}.get(record.nameID)
        if text:
            names.setName(text, record.nameID, record.platformID, record.platEncID, record.langID)
    cff = font["CFF "].cff
    cff.fontNames = [postscript]
    cff.topDictIndex[0].FullName, cff.topDictIndex[0].Weight = f"{family} Bold", "Bold"
    font["head"].macStyle |= MAC_BOLD
    font["OS/2"].usWeightClass = WEIGHT_BOLD
    font["OS/2"].fsSelection = font["OS/2"].fsSelection & ~SELECTION_REGULAR | SELECTION_BOLD
