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
        out = pathops.op(out, path, PathOp.UNION, fix_winding=True, keep_starting_points=False)
    return out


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


def polygon(points):
    path = Path()
    pen = path.getPen()
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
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


def stroke(segments, nib, profile=None, caps=None, ball_end=0, pieces=4):
    """Expand a centre line into an outline.

    `profile` scales the nib along the stroke: a list of factors spread evenly
    from start to end, or a function of the position 0-1. `caps` is a (start, end) pair of "butt" or "round".
    `ball_end` puts a round terminal of that diameter on the end of the stroke.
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

    def at(index, t):
        p0, p1, p2, p3 = segments[index]
        m = 1 - t
        x = m**3 * p0[0] + 3 * m * m * t * p1[0] + 3 * m * t * t * p2[0] + t**3 * p3[0]
        y = m**3 * p0[1] + 3 * m * m * t * p1[1] + 3 * m * t * t * p2[1] + t**3 * p3[1]
        dx = 3 * (m * m * (p1[0] - p0[0]) + 2 * m * t * (p2[0] - p1[0]) + t * t * (p3[0] - p2[0]))
        dy = 3 * (m * m * (p1[1] - p0[1]) + 2 * m * t * (p2[1] - p1[1]) + t * t * (p3[1] - p2[1]))
        length = math.hypot(dx, dy) or 1
        dx, dy = dx / length, dy / length
        half = nib.width(dx, dy) * factor((index + t) / total) / 2
        return (x - dy * half, y + dx * half), (x + dy * half, y - dx * half), (x, y), (dx, dy), half

    eps = 1e-3
    left, right = [], []
    for index in range(total):
        for piece in range(pieces):
            t0, t1 = piece / pieces, (piece + 1) / pieces
            for side, sink in ((0, left), (1, right)):
                a, b = at(index, t0)[side], at(index, t1)[side]
                a2, b2 = at(index, t0 + eps)[side], at(index, t1 - eps)[side]
                k = (t1 - t0) / eps / 3
                sink.append(
                    (a, (a[0] + (a2[0] - a[0]) * k, a[1] + (a2[1] - a[1]) * k),
                     (b[0] + (b2[0] - b[0]) * k, b[1] + (b2[1] - b[1]) * k), b)
                )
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
        parts.append(ellipse(p[0], p[1], ball_end / 2))
    return union(*parts)
