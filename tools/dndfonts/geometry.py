"""Outline geometry: thin helpers over skia-pathops plus a broad-nib stroke pen.

Everything here works on upright outlines in font units. A `Shape` is just a
`pathops.Path`; functions return new paths and never modify their arguments.
"""

import math
import re

import pathops
from pathops import FillType, Path, PathOp, PathVerb

KAPPA = 0.5522847498


def glyph_path(glyph_set, name):
    path = Path()
    glyph_set[name].draw(path.getPen(glyphSet=glyph_set))
    path.fillType = FillType.WINDING
    return path


def affine(path, a=1, b=0, c=0, d=1, e=0, f=0):
    """x' = a*x + c*y + e, y' = b*x + d*y + f. Keeps the winding when it mirrors."""
    out = path.transform(a, b, c, d, e, f)
    if a * d - b * c < 0:
        out.reverse()
    return out


def move(path, dx=0, dy=0):
    return affine(path, e=dx, f=dy)


def scale(path, sx, sy=None, origin=(0, 0)):
    sy = sx if sy is None else sy
    ox, oy = origin
    return affine(path, a=sx, d=sy, e=ox - sx * ox, f=oy - sy * oy)


def skew(path, tangent):
    return affine(path, c=tangent)


def center(path):
    x0, y0, x1, y1 = path.bounds
    return (x0 + x1) / 2, (y0 + y1) / 2


def turn(path):
    """Rotate by 180 degrees in place, keeping the bounding box."""
    cx, cy = center(path)
    return affine(path, a=-1, d=-1, e=2 * cx, f=2 * cy)


def mirror(path):
    cx, _ = center(path)
    return affine(path, a=-1, e=2 * cx)


def flip(path):
    _, cy = center(path)
    return affine(path, d=-1, f=2 * cy)


def fit(path, x0, y0, x1, y1):
    a0, b0, a1, b1 = path.bounds
    sx, sy = (x1 - x0) / (a1 - a0), (y1 - y0) / (b1 - b0)
    return affine(path, a=sx, d=sy, e=x0 - a0 * sx, f=y0 - b0 * sy)


def union(*paths):
    paths = [p for p in paths if p is not None and len(list(p.segments))]
    if not paths:
        return Path()
    # Pairwise on purpose: OpBuilder's all-union shortcut mishandles mixed windings
    out = pathops.simplify(paths[0], fix_winding=True, keep_starting_points=False)
    for path in paths[1:]:
        out = _join(out, path)
    return out


def _size(path):
    """The area of a path without overlaps, as the boolean operations return them."""
    return abs(sum(c.area for c in path.contours))


def _join(one, two):
    """The union of two paths. The boolean operation can lose a corner without a word, so its area is checked."""
    first = best = None
    for nudge in (0, 0.07, -0.07, 0.19, -0.19, 0.41, -0.41):
        other = move(two, nudge, nudge / 2) if nudge else two
        out = pathops.op(one, other, PathOp.UNION, fix_winding=True, keep_starting_points=False)
        whole = _size(one) + _size(pathops.simplify(other, fix_winding=True, keep_starting_points=False))
        off = abs(_size(out) + _size(intersect(one, other)) - whole)
        if off < 1e-3 * whole:
            return out
        if best is None or off < best:
            first, best = out, off
    return first


def subtract(path, *others):
    for other in others:
        path = pathops.op(path, other, PathOp.DIFFERENCE, fix_winding=True, keep_starting_points=False)
    return path


def intersect(path, other):
    return pathops.op(path, other, PathOp.INTERSECTION, fix_winding=True, keep_starting_points=False)


def combine(*paths):
    """Put contours side by side without boolean work: for parts that never touch."""
    out = Path()
    pen = out.getPen()
    for path in paths:
        if path is not None:
            path.draw(pen)
    out.fillType = FillType.WINDING
    return out


def heavier(path, extra):
    """Add `extra` to the weight of every stroke."""
    if extra <= 0:
        return path
    # the boolean step can fail on some outlines; a hair more or less weight gets past it
    for nudge in (0, 0.013, -0.013, 0.031, -0.031):
        edge = move(path)
        edge.stroke(extra * (1 + nudge), pathops.LineCap.ROUND_CAP, pathops.LineJoin.ROUND_JOIN, 4)
        edge.convertConicsToQuads()
        try:
            return union(path, edge)
        except pathops.PathOpsError:
            continue
    raise pathops.PathOpsError("no weight worked")


def polygon(points):
    path = Path()
    pen = path.getPen()
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return path


def outline(segments):
    """The closed shape within cubic segments, as `parse` returns them."""
    path = Path()
    pen = path.getPen()
    pen.moveTo(segments[0][0])
    for _, a, b, q in segments:
        pen.curveTo(a, b, q)
    pen.closePath()
    return path


def rect(x0, y0, x1, y1):
    return polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])


def ellipse(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    kx, ky = rx * KAPPA, ry * KAPPA
    path = Path()
    pen = path.getPen()
    pen.moveTo((cx + rx, cy))
    pen.curveTo((cx + rx, cy + ky), (cx + kx, cy + ry), (cx, cy + ry))
    pen.curveTo((cx - kx, cy + ry), (cx - rx, cy + ky), (cx - rx, cy))
    pen.curveTo((cx - rx, cy - ky), (cx - kx, cy - ry), (cx, cy - ry))
    pen.curveTo((cx + kx, cy - ry), (cx + rx, cy - ky), (cx + rx, cy))
    pen.closePath()
    return path


def clip(path, x0=-1e4, y0=-1e4, x1=1e4, y1=1e4):
    return intersect(path, rect(x0, y0, x1, y1))


def contours(path):
    return list(path.contours)


# --- measuring ---------------------------------------------------------------


def _bezier(points, t):
    while len(points) > 1:
        points = [(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(points, points[1:])]
    return points[0]


def flatten(path, steps=12):
    polys, current, last = [], [], (0, 0)
    for verb, pts in path:
        if verb == PathVerb.MOVE:
            if current:
                polys.append(current)
            current = [pts[0]]
        elif verb == PathVerb.LINE:
            current.append(pts[0])
        elif verb in (PathVerb.QUAD, PathVerb.CUBIC):
            control = [last, *pts]
            current.extend(_bezier(control, i / steps) for i in range(1, steps + 1))
        if pts:
            last = pts[-1]
    if current:
        polys.append(current)
    return polys


def spans(path, y, axis=1):
    """Ink intervals along the line y=const (axis=1) or x=const (axis=0)."""
    crossings = []
    for poly in flatten(path):
        for p, q in zip(poly, poly[1:] + poly[:1]):
            a, b = p[axis], q[axis]
            if (a <= y < b) or (b <= y < a):
                t = (y - a) / (b - a)
                crossings.append((p[1 - axis] + t * (q[1 - axis] - p[1 - axis]), 1 if b > a else -1))
    crossings.sort()
    out, winding, start = [], 0, None
    for value, direction in crossings:
        before, winding = winding, winding + direction
        if before == 0:
            start = value
        elif winding == 0 and value - start > 0.5:
            out.append((start, value))
    return out


def ink_band(path, y0, y1):
    """Horizontal extent of the ink between two heights, or None."""
    lo, hi = [], []
    for i in range(7):
        found = spans(path, y0 + (y1 - y0) * (i + 0.5) / 7)
        if found:
            lo.append(found[0][0])
            hi.append(found[-1][1])
    return (min(lo), max(hi)) if lo else None


# --- the pen -----------------------------------------------------------------

_TOKEN = re.compile(r"[MLC]|-?\d*\.?\d+(?:e-?\d+)?")


def parse(spec):
    """Tiny absolute-only SVG path subset (M, L, C) to a list of cubic segments."""
    tokens, i, last, out = _TOKEN.findall(spec), 0, None, []
    command = None

    def point():
        nonlocal i
        p = (float(tokens[i]), float(tokens[i + 1]))
        i += 2
        return p

    while i < len(tokens):
        if tokens[i] in "MLC":
            command = tokens[i]
            i += 1
        if command == "M":
            last = point()
            command = "L"
        elif command == "L":
            q = point()
            third = lambda t: (last[0] + (q[0] - last[0]) * t, last[1] + (q[1] - last[1]) * t)
            out.append((last, third(1 / 3), third(2 / 3), q))
            last = q
        else:
            a, b, q = point(), point(), point()
            out.append((last, a, b, q))
            last = q
    return out


class Nib:
    """Stroke weight by direction: `thick` on verticals, `thin` on horizontals."""

    def __init__(self, thick, thin, cap="butt", ball=0):
        self.thick, self.thin, self.cap, self.ball = thick, thin, cap, ball

    def width(self, dx, dy):
        length = math.hypot(dx, dy) or 1
        return math.hypot(self.thick * dy / length, self.thin * dx / length)


def _wobbles(points, turn):
    """Whether an edge folds back or bends the wrong way anywhere, for a line that turns to one side."""
    heading, total, wrong = None, 0.0, 0.0
    for p, q in zip(points, points[1:]):
        d = q[0] - p[0], q[1] - p[1]
        if math.hypot(*d) < 1e-6:
            continue
        if heading:
            angle = math.atan2(heading[0] * d[1] - heading[1] * d[0], heading[0] * d[0] + heading[1] * d[1])
            total += angle * turn
            wrong += max(0.0, -angle * turn)
        heading = d
    return wrong > 0.03


def _part(segment, t0, t1):
    """The piece of a cubic between two parameters."""
    def split(points, t):
        rows = [points]
        while len(rows[-1]) > 1:
            rows.append([(p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t) for p, q in zip(rows[-1], rows[-1][1:])])
        return [r[0] for r in rows], [r[-1] for r in reversed(rows)]

    rest = split(list(segment), t0)[1]
    return tuple(split(rest, (t1 - t0) / (1 - t0))[0])


def _bend(segment, p, d, q, e):
    """The curve from p, heading along d, to q, arriving along e, with the tension of the segment beside it."""
    def meet(p, q):
        """How far along d and back along e the two directions meet."""
        x, y = q[0] - p[0], q[1] - p[1]
        return (x * e[1] - y * e[0]) / cross, (d[0] * y - d[1] * x) / cross

    cross = d[0] * e[1] - d[1] * e[0]
    p0, p1, p2, p3 = segment
    chord = math.dist(p, q)
    size = chord / (math.dist(p0, p3) or 1)
    a, b = math.dist(p0, p1) * size, math.dist(p2, p3) * size
    if abs(cross) > 0.3:
        (m, n), (u, v) = meet(p0, p3), meet(p, q)
        if min(m, n) > 0:
            tight = lambda handle, whole, new: min(handle / whole, 0.9) * max(new, 0.0)
            a, b = tight(math.dist(p0, p1), m, u), tight(math.dist(p2, p3), n, v)
    return p, (p[0] + d[0] * a, p[1] + d[1] * a), (q[0] - e[0] * b, q[1] - e[1] * b), q


def stroke(segments, nib, profile=None, caps=None, ball_end=0, pieces=4):
    """Expand a centre line into an outline.

    `profile` scales the nib along the stroke: a list of factors spread evenly
    from start to end, or a function of the position 0-1. `caps` is a (start, end) pair of "butt" or "round".
    `ball_end` puts a round terminal of that diameter on the end of the stroke: the stroke
    narrows towards it, and the ball hangs on the inside of the bend.
    """
    profile = profile or [1, 1]
    total = len(segments)

    def factor(u):
        if callable(profile):
            return profile(min(max(u, 0), 1))
        x = min(max(u, 0), 1) * (len(profile) - 1)
        i = min(int(x), len(profile) - 2)
        t = x - i
        t = t * t * (3 - 2 * t)
        return profile[i] + (profile[i + 1] - profile[i]) * t

    def half_width(index, t, dx, dy):
        half = nib.width(dx, dy) * factor((index + t) / total) / 2
        if ball_end and index == total - 1:
            half += (min(half, 0.3 * ball_end) - half) * t * t * (3 - 2 * t)
        return half

    def at(index, t):
        p0, p1, p2, p3 = segments[index]
        m = 1 - t
        x = m**3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t**3 * p3[0]
        y = m**3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t**3 * p3[1]
        dx = 3 * (m * m * (p1[0] - p0[0]) + 2 * m * t * (p2[0] - p1[0]) + t * t * (p3[0] - p2[0]))
        dy = 3 * (m * m * (p1[1] - p0[1]) + 2 * m * t * (p2[1] - p1[1]) + t * t * (p3[1] - p2[1]))
        length = math.hypot(dx, dy) or 1
        dx, dy = dx / length, dy / length
        half = half_width(index, t, dx, dy)
        return (x - dy * half, y + dx * half), (x + dy * half, y - dx * half), (x, y), (dx, dy), half

    eps = 1e-3

    def edge(side, a, b):
        """One edge of the stroke between two positions, counted in segments."""
        out = []
        stops = [a] + [i / pieces for i in range(total * pieces + 1) if a + 1e-6 < i / pieces < b - 1e-6] + [b]
        for u0, u1 in zip(stops, stops[1:]):
            index = min(int((u0 + u1) / 2), total - 1)
            t0, t1 = u0 - index, u1 - index
            p, q = at(index, t0)[side], at(index, t1)[side]
            p2, q2 = at(index, t0 + eps)[side], at(index, t1 - eps)[side]
            k = (t1 - t0) / eps / 3
            out.append(
                (p, (p[0] + (p2[0] - p[0]) * k, p[1] + (p2[1] - p[1]) * k),
                 (q[0] + (q2[0] - q[0]) * k, q[1] + (q2[1] - q[1]) * k), q)
            )
        return out

    left, right = [], []
    for index, segment in enumerate(segments):
        rounds = [at(index, i / 48) for i in range(49)]
        turns = [a[3][0] * b[3][1] - a[3][1] * b[3][0] for a, b in zip(rounds, rounds[1:])]
        # an S goes in two parts
        swaps = [i for i in range(1, 48) if turns[i - 1] * turns[i] < 0 and min(sum(map(abs, turns[:i])), sum(map(abs, turns[i:]))) > 0.2]
        stops = [0, *swaps[:1], 48]
        for i, j in zip(stops, stops[1:]):
            turn = 1 if sum(turns[i:j]) > 0 else -1
            steady = sum(abs(x) for x in turns[i:j] if x * turn < 0) < 0.02 and abs(sum(turns[i:j])) > 0.25
            for side, sink in ((0, left), (1, right)):
                inner = side == (0 if turn > 0 else 1)
                if steady and inner and _wobbles([r[side] for r in rounds[i:j + 1:3]], turn):
                    start, end = rounds[i], rounds[j]
                    sink.append(_bend(_part(segment, i / 48, j / 48), start[side], start[3], end[side], end[3]))
                else:
                    sink += edge(side, index + i / 48, index + j / 48)
    path = Path()
    pen = path.getPen()
    pen.moveTo(left[0][0])
    for _, c1, c2, q in left:
        pen.curveTo(c1, c2, q)
    pen.lineTo(right[-1][3])
    for p, c1, c2, _ in reversed(right):
        pen.curveTo(c2, c1, p)
    pen.closePath()

    parts = [path]
    caps = caps or (nib.cap, nib.cap)
    for (_, _, p, _, half), cap in ((at(0, 0), caps[0]), (at(total - 1, 1), caps[1])):
        if cap == "round" and half > 0.5:
            parts.append(ellipse(p[0], p[1], half))
    if ball_end:
        _, _, p, d, half = at(total - 1, 1)
        before = at(total - 1, 0.5)[3]
        bend = before[0] * d[1] - before[1] * d[0]
        inside = (ball_end / 2 - half) * max(-1, min(1, 4 * bend))
        parts.append(ellipse(p[0] - d[1] * inside, p[1] + d[0] * inside, ball_end / 2))
    out = union(*parts)
    # where a tight bend folds the inner edge over itself, a pinhole can be left
    found = contours(out)
    pinhole = 0.03 * nib.thick * nib.thick
    if len(found) > 1 and any(abs(c.area) < pinhole for c in found):
        out = combine(*(c for c in found if abs(c.area) >= pinhole))
    return out
