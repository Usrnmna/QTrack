"""Optional plan-space checks for changes of hand, flex radius and fixed accessories."""
from collections import defaultdict
from dataclasses import dataclass
from itertools import combinations, groupby
from math import cos, dist, hypot, radians, sin, ulp

from . import board
from .flex import flex_world, tightest_on_plan
from .model import Point
from .geometry_findings import Finding, Measurement, _location, _polygon


@dataclass(frozen=True)
class Footprint:
    """A named planar reservation. Size is length or outer diameter, depth is panel thickness."""
    kind: str
    name: str
    center: Point
    size: float | None
    depth: float | None = None
    degrees: float = 0
    clearance: float | None = None


@dataclass(frozen=True)
class PrecisionOptions:
    """Layout-session inspection inputs in metres. A blank radius disables that comparison."""
    minimum_radius: float | None = None
    footprints: tuple[Footprint, ...] = ()


def _turn_sign(first, second, precision):
    """Return the sign of the directed bend, discounting roundoff from board coordinates."""
    a, b = first
    c, d = second
    cross = a*d - b*c
    error = precision * (hypot(a, b) + hypot(c, d))
    return (cross > error) - (cross < -error)


def _end_bend(part, index, near, precision):
    """Find the sign of endpoint curvature in the direction travelling into this section.

    The chord from an arc end turns away from its exact tangent. A tangent straight
    lead stays collinear even when the rest of its turnout route subsequently curves.
    """
    at = part.connectors[index]
    angle = radians(part.headings[index] + 180)
    chord = near[0]-at[0], near[1]-at[1]
    length = hypot(*chord)
    return _turn_sign((length*cos(angle), length*sin(angle)), chord, precision)


def _section_bends(part, route):
    """Return inward signs at both ends and the approximate internal reversal locations.

    Catalog centerlines are piecewise sampled physical paths. The cross product of
    consecutive chords has the sign of their signed three-point curvature. A collinear
    segment breaks the sequence. Native cubic inflections use the analytic sign instead.
    """
    points = [pt for _, pt in route.samples]
    if part.flex:
        if part.flex.kind == "freehand":
            start, end, inflections = part.flex.cubic_bends()
            inward = (start, -end) if route.start == 0 else (-end, start)
            return *inward, [flex_world(part, p) for p in inflections]
        if part.flex.kind == "arc":
            sign = 1 if part.flex.values[1] > 0 else -1
            return (sign, -sign, []) if route.start == 0 else (-sign, sign, [])
        return 0, 0, []
    precision = 16 * ulp(max(1., *(abs(x) for p in points for x in p)))
    start = _end_bend(part, route.start, points[1], precision)
    end = _end_bend(part, route.end, points[-2], precision)
    inflections = []
    # Catalog station increments store true arc lengths. Straight entry/exit
    # leads (including short joins between separately rounded design points)
    # cannot acquire curvature from a change in the adjacent chord heading.
    arc_chords = [s1 - s0 > dist(a,b) + precision
                  for (s0,a), (s1,b) in zip(route.samples, route.samples[1:])]
    if any(arc_chords):
        runs = []
        for curved, group in groupby(enumerate(arc_chords), key=lambda item: item[1]):
            if curved:
                indices = [i for i, _ in group]
                runs.append(points[indices[0]:indices[-1]+2])
        if not arc_chords[0]:
            start = 0
        if not arc_chords[-1]:
            end = 0
    else:
        # A measured polyline has no certified curvature between its stations.
        # Digitization jitter in a nominally straight turnout exit can change sign.
        runs = []
    for run in runs:
        previous = 0
        for a, b, c in zip(run, run[1:], run[2:]):
            sign = _turn_sign((b[0]-a[0], b[1]-a[1]), (c[0]-b[0], c[1]-b[1]), precision)
            if sign * previous < 0:
                inflections.append(((a[0]+b[0])/2, (a[1]+b[1])/2))
            previous = sign
    return start, end, inflections


def _curve_findings(plan, minimum_radius):
    """Visit actual rail paths and saved physical joints; group both travel directions once."""
    signs = defaultdict(set)
    for part in plan.parts:
        for path in part.paths:
            start, end, inflections = _section_bends(part, path)
            for index, sign in ((path.start, start), (path.end, end)):
                if sign:
                    signs[part.id, part.connectors[index]].add(sign)
            for point in inflections:
                yield Finding("s-curve", "Opposite curvature on one continuous rail path",
                              (part.id,), point, cause=(min(path.start,path.end), max(path.start,path.end)))
        if part.flex and minimum_radius is not None:
            radius, point = tightest_on_plan(part)
            if radius < minimum_radius:
                yield Finding("flex-radius", "Flex below the specified minimum radius", (part.id,), point,
                              measurements=(Measurement("Radius", radius, minimum_radius),),
                              cause=(minimum_radius,))
    for joint in plan.joints:
        a, b = joint.a, joint.b
        # Reverse travel negates curvature. Equal inward signs imply opposite signs
        # on a through journey (one inward path reversed, the other forward).
        if signs[a.part_id, a.point] & signs[b.part_id, b.point]:
            ends = tuple(sorted(((a.part_id, a.index), (b.part_id, b.index))))
            point = ((a.point[0]+b.point[0])/2, (a.point[1]+b.point[1])/2)
            yield Finding("s-curve", "Opposite curvature meets at this joint",
                          tuple(part for part, _ in ends), point, ends)


def _corners(panel):
    """Return the four board-space corners of the rotated rectangular backdrop."""
    angle = radians(panel.degrees)
    c, s = cos(angle), sin(angle)
    return tuple((panel.center[0] + x*c - y*s, panel.center[1] + x*s + y*c)
                 for x, y in ((-panel.size/2, -panel.depth/2), (panel.size/2, -panel.depth/2),
                              (panel.size/2, panel.depth/2), (-panel.size/2, panel.depth/2)))


def _nearest(point, ring):
    """Return Euclidean edge distance and the nearest point on a closed polygon boundary."""
    best = (float("inf"), point)
    for a, b in board.edges(ring):
        dx, dy = b[0]-a[0], b[1]-a[1]
        norm = dx*dx + dy*dy
        if not norm:
            continue
        t = max(0., min(1., ((point[0]-a[0])*dx + (point[1]-a[1])*dy) / norm))
        hit = a[0]+t*dx, a[1]+t*dy
        best = min(best, (dist(point, hit), hit))
    return best


def _obstacle_gap(asset, rect, ring):
    """Measure shortest surface-to-surface distance and locate it on the obstacle.

    Overlap is distinct from tangency so a specified zero gap permits contact only.
    A circular envelope uses the true radius at every angle.
    """
    if rect is None:
        distance, hit = _nearest(asset.center, ring)
        overlap = board.inside(asset.center, ring) or distance < asset.size/2
        return overlap, max(0., distance - asset.size/2), hit
    hit = _location(_polygon(rect).intersected(_polygon(ring)))
    if hit is not None:
        return True, 0., hit
    # The closest disjoint segment pair has a vertex on at least one polygon.
    distance, hit = min((*(_nearest(pt, ring) for pt in rect),
                         *((_nearest(pt, rect)[0], pt) for pt in ring)))
    return False, distance, hit


def _missing_dimensions(asset):
    """List absent fixed-footprint dimensions using the terminology for the selected kind."""
    missing = []
    if asset.size is None:
        missing.append("length" if asset.kind == "Backdrop" else "outer diameter")
    if asset.kind == "Backdrop" and asset.depth is None:
        missing.append("panel thickness")
    return missing


def _placement_findings(plan, asset, rect):
    """Report a footprint outside the board, inside an opening or too close to a trackbed."""
    if rect is None:
        edge_distance, marker = _nearest(asset.center, plan.boundary)
        outside = not board.inside(asset.center, plan.boundary) or edge_distance < asset.size/2
    else:
        marker = _location(_polygon(rect).subtracted(_polygon(plan.boundary)))
        outside = marker is not None
    if outside:
        yield Finding("footprint-edge", "Fixed footprint extends beyond the board", (), marker,
                      feature=asset.name, cause=(asset, plan.boundary))
    for i, opening in enumerate(plan.openings, 1):
        overlap, _, marker = _obstacle_gap(asset, rect, opening)
        if overlap:
            yield Finding("footprint-opening", f"Fixed footprint enters opening {i}", (), marker,
                          feature=asset.name, cause=(asset, opening))
    for part in plan.parts:
        if not part.beds:
            continue
        # A turnout's separate bed polygons can belong to the same obstruction.
        readings = (_obstacle_gap(asset, rect, ring) for ring in part.beds)
        overlap, gap, marker = min(readings, key=lambda item: (not item[0], item[1]))
        if overlap or (asset.clearance is not None and gap < asset.clearance):
            measured = () if asset.clearance is None else (
                Measurement("Trackbed gap", gap, asset.clearance),)
            kind, message = (("footprint-overlap", "Trackbed overlaps fixed footprint") if overlap
                             else ("footprint-clearance", "Trackbed clearance below specified minimum"))
            yield Finding(kind, message, (part.id,), marker, measurements=measured,
                          feature=asset.name, cause=(asset,))


def _footprint_findings(plan, footprints):
    """Check known geometry independently of missing clearance and identify each missing input."""
    known = []
    for asset in footprints:
        dimensions = _missing_dimensions(asset)
        missing = [*dimensions]
        if asset.clearance is None:
            missing.append("required track clearance")
        if missing:
            yield Finding("footprint-unknown", "Unknown: " + ", ".join(missing), (), asset.center,
                          feature=asset.name, cause=(asset,))
        if not dimensions:
            rect = _corners(asset) if asset.kind == "Backdrop" else None
            yield from _placement_findings(plan, asset, rect)
            known.append((asset, rect))
    for (a, rect_a), (b, rect_b) in combinations(known, 2):
        if rect_b is not None:
            overlap, _, point = _obstacle_gap(a, rect_a, rect_b)
        elif rect_a is not None:
            overlap, _, point = _obstacle_gap(b, rect_b, rect_a)
        else:
            distance = dist(a.center, b.center)
            overlap = distance < (a.size + b.size)/2
            fraction = a.size / (a.size + b.size)
            point = tuple(x+(y-x)*fraction for x,y in zip(a.center,b.center))
        if overlap:
            yield Finding("footprint-overlap", "Fixed accessory footprints overlap", (), point,
                          feature=f"{a.name} / {b.name}", cause=(a,b))


def precision_findings(plan, options=None, unit="mm"):
    """Yield unrounded geometry readings; the shared findings panel formats the selected unit."""
    options = options or PrecisionOptions()
    yield from _curve_findings(plan, options.minimum_radius)
    yield from _footprint_findings(plan, options.footprints)
