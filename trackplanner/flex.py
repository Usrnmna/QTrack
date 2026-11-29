"""Native per-instance flex centerlines. Dimensions and local Bézier handles use metres."""

from dataclasses import dataclass, replace
from math import atan2, ceil, cos, degrees, inf, isfinite, radians, sin, ulp

from . import elevation
from .model import RailPath


def _derivative(p):
    return [i * c for i, c in enumerate(p) if i]


def _product(p, q):
    result = [0.0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            result[i + j] += a * b
    return result


def _value(p, t):
    result = 0
    for coefficient in reversed(p):
        result = result * t + coefficient
    return result


def _roots(p):
    """Isolate roots on [0,1] by splitting at derivative roots (degree at most five)."""
    while p and p[-1] == 0:
        p = p[:-1]
    if len(p) < 2:
        return []
    if len(p) == 2:
        t = -p[0] / p[1]
        return [t] if 0 < t < 1 else []
    critical = _roots(_derivative(p))
    result = list(critical)  # extra evaluation points are harmless for global extrema
    for a, b in zip([0, *critical], [*critical, 1]):
        sign = _value(p, a)
        if sign * _value(p, b) >= 0:
            continue
        for _ in range(54):
            t = (a + b) / 2
            if _value(p, t) * sign > 0:
                a = t
            else:
                b = t
        result.append((a + b) / 2)
    return sorted(result)


@dataclass(frozen=True)
class Flex:
    """Straight length, signed circular sweep, or two cubic controls and end relative to start."""

    kind: str
    values: tuple[float, ...]

    def __post_init__(self):
        sizes = {"straight": 1, "arc": 2, "freehand": 6}
        if len(self.values) != sizes.get(self.kind) or any(
            type(v) not in (int, float) or abs(v) > 1e9 or not isfinite(v) for v in self.values
        ):
            raise ValueError("Invalid flex shape or dimensions.")
        if self.kind != "freehand" and self.values[0] <= 1e-8:
            raise ValueError("Enter a positive length or radius.")
        if self.kind == "arc" and not 0 < abs(self.values[1]) < 360:
            raise ValueError("Choose a nonzero sweep shorter than one revolution.")
        if self.kind == "freehand" and abs(complex(*self.values[-2:])) < 1e-8:
            raise ValueError("Choose distinct flex endpoints.")

    def _cubic(self):
        """Return cubic position coefficients and first derivative in complex XY coordinates."""
        a, b, c = (complex(*self.values[i : i + 2]) for i in (0, 2, 4))
        position = (0, 3 * a, 3 * (b - 2 * a), c - 3 * b + 3 * a)
        return position, _derivative(position)

    def cubic_bends(self):
        """Return endpoint curvature signs and local inflections of a regular freehand cubic.

        The numerator of signed curvature, cross(v, a), is quadratic. Test each
        interval between its candidate roots so repeated roots do not report a reversal.
        """
        controls = [complex(*self.values[i:i+2]) for i in (0, 2, 4)]
        chord = controls[-1]
        # Collinear controls entered separately can round in different directions.
        error = 16 * ulp(max(map(abs, controls))) * abs(chord)
        if all(abs((chord.conjugate()*p).imag) <= error for p in controls[:2]):
            return 0, 0, []
        position, velocity = self._cubic()
        acceleration = _derivative(velocity)
        cross = [z.imag for z in _product([z.conjugate() for z in velocity], acceleration)]
        # The cubic coefficient is cross(v2, 2*v2), identically zero.
        roots = sorted(set(_roots(cross[:3])))
        bounds = [0, *roots, 1]
        signs = []
        for start, end in zip(bounds, bounds[1:]):
            value = _value(cross[:3], (start + end) / 2)
            signs.append((value > 0) - (value < 0))
        inflections = []
        for i, t in enumerate(roots):
            if signs[i] * signs[i + 1] < 0:
                point = _value(position, t)
                inflections.append((point.real, point.imag))
        return signs[0], signs[-1], inflections

    def minimum_radius(self):
        """Find maximum curvature over the full cubic, including endpoints and interior extrema."""
        return self.tightest_bend()[0]

    def tightest_bend(self):
        """Return minimum radius and its exact local cubic location; constant radii hold throughout."""
        if self.kind != "freehand":
            return (inf if self.kind == "straight" else self.values[0]), None
        position, v = self._cubic()
        a = _derivative(v)
        speed2 = [x.real for x in _product([z.conjugate() for z in v], v)]
        cross = [x.imag for x in _product([z.conjugate() for z in v], a)]
        if min(abs(_value(v, t)) for t in [0, 1, *_roots(_derivative(speed2))]) < 1e-10:
            raise ValueError("A freehand handle folds back through a cusp. Adjust its tangent.")
        # k = cross(v,a)/|v|³. Its stationary points satisfy 2 cross' speed² - 3 cross (speed²)' = 0.
        equation = [
            2 * x - 3 * y
            for x, y in zip(
                _product(_derivative(cross), speed2), _product(cross, _derivative(speed2))
            )
        ]
        def curvature(t):
            return abs(_value(cross,t)) / abs(_value(v,t))**3
        t = max((0, 1, *_roots(equation)), key=curvature)
        k = curvature(t)
        point = _value(position,t)
        return (1/k if k else inf), (point.real,point.imag)

    def geometry(self, base):
        """Build the bed, rails, tangents and station table from one local centerline."""
        radius = self.minimum_radius()
        if radius <= max(base.system.width_m, base.system.gauge_m) / 2:
            raise ValueError("The bend is too tight for the trackbed width.")
        if self.kind == "straight":
            (length,) = self.values
            line = [(0, 0j, 1 + 0j), (length, complex(length, 0), 1 + 0j)]
        elif self.kind == "arc":
            r, angle = self.values
            steps = ceil(abs(angle))
            sign = 1 if angle > 0 else -1
            line = []
            for i in range(steps + 1):
                theta = radians(angle * i / steps)
                line.append(
                    (
                        r * abs(theta),
                        sign * r * complex(sin(theta), 1 - cos(theta)),
                        complex(cos(theta), sin(theta)),
                    )
                )
        else:
            position, v = self._cubic()
            line = []
            station = 0.0
            # Gauss-Legendre quadrature integrates speed, independently of display chord lengths.
            steps = 256
            for i in range(steps + 1):
                t = i / steps
                if i:
                    mid, half = t - 0.5 / steps, 0.5 / steps
                    station += half * sum(
                        w * abs(_value(v, mid + half * x))
                        for x, w in (
                            (0, 8 / 9),
                            (-0.7745966692414834, 5 / 9),
                            (0.7745966692414834, 5 / 9),
                        )
                    )
                velocity = _value(v, t)
                line.append((station, _value(position, t), velocity / abs(velocity)))

        def offset(distance):
            points = [p + 1j * t * distance for _, p, t in line]
            return tuple((p.real, p.imag) for p in points)

        path = RailPath(0, 1, tuple((s, (p.real, p.imag)) for s, p, _ in line))
        heads = tuple(
            (degrees(atan2(t.imag, t.real)) + d) % 360
            for (_, _, t), d in ((line[0], 180), (line[-1], 0))
        )
        width, gauge = base.system.width_m / 2, base.system.gauge_m / 2
        return replace(
            base,
            name="Flex track",
            connectors=(path.samples[0][1], path.samples[-1][1]),
            headings=heads,
            beds=(offset(width) + offset(-width)[::-1],),
            rails=tuple(
                offset(d)
                for d in ((-gauge, 0, gauge) if base.system.rail_count == 3 else (-gauge, gauge))
            ),
            paths=(path,),
            size_m=line[-1][0],
            dimension_format="{size} {unit}",
            shape="flex",
        )


def flex_world(part, local):
    """Rotate a local Bézier point about its placed origin, then translate to board metres."""
    angle = radians(part.degrees % 360)
    x, y = local
    return (part.center[0] + x * cos(angle) - y * sin(angle),
            part.center[1] + x * sin(angle) + y * cos(angle))


def tightest_on_plan(part):
    """Return the native minimum radius and its board location; a constant arc uses midspan."""
    radius, local = part.flex.tightest_bend()
    if local is not None:
        return radius, flex_world(part, local)
    line = part.paths[0].samples
    return radius, elevation.at(line, line[-1][0] / 2)[0]
