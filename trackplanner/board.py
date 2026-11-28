"""Simple board contours and strictly enclosed cutouts, in Cartesian metres."""

from itertools import pairwise
from math import isfinite


def edges(ring):
    return pairwise((*ring, ring[0]))


def turn(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def intersects(a, b, c, d):
    """Include contact at vertices and along coincident edges."""
    for axis in (0, 1):
        if max(min(a[axis], b[axis]), min(c[axis], d[axis])) > min(
            max(a[axis], b[axis]), max(c[axis], d[axis])
        ):
            return False
    return turn(a, b, c) * turn(a, b, d) <= 0 and turn(c, d, a) * turn(c, d, b) <= 0


def inside(point, ring):
    """Test parity of rightward crossings. Callers check boundary contact separately."""
    x, y = point
    return (
        sum(
            (a[1] > y) != (b[1] > y) and x < a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
            for a, b in edges(ring)
        )
        % 2
        == 1
    )


def validate(outer, openings):
    """Reject degenerate contours, touching edges, exterior, intersecting or nested cutouts."""
    previous = []
    for ring in (outer, *openings):
        if len(ring) < 3 or len(set(ring)) != len(ring):
            raise ValueError("Enter at least three vertices without repeating a corner.")
        if any(
            len(p) != 2
            or any(type(v) not in (int, float) or not isfinite(v) or abs(v) > 1e9 for v in p)
            for p in ring
        ):
            raise ValueError("Enter finite board coordinates in the supported range.")
        sides = list(edges(ring))
        if not sum(turn(ring[0], a, b) for a, b in sides):
            raise ValueError("The boundary must enclose an area.")
        # Sweep in X so sampled curves need few segment intersection checks.
        active = []
        for i, (a, b) in sorted(enumerate(sides), key=lambda edge: min(p[0] for p in edge[1])):
            active = [(j, c, d) for j, c, d in active if max(c[0], d[0]) >= min(a[0], b[0])]
            for j, c, d in active:
                if (i - j) % len(ring) not in (1, len(ring) - 1) and intersects(a, b, c, d):
                    raise ValueError(
                        "Boundary edges cross or touch. Enter corners in perimeter order."
                    )
            active.append((i, a, b))
        if previous:
            if not inside(ring[0], outer) or any(
                intersects(a, b, c, d)
                for a, b in sides
                for other in previous
                for c, d in edges(other)
            ):
                raise ValueError(
                    "Keep each opening strictly inside the board and clear of other edges."
                )
            if any(inside(ring[0], other) or inside(other[0], ring) for other in previous[1:]):
                raise ValueError("Board openings must be separate.")
        previous.append(ring)
