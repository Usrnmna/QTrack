"""Directed rail profiles and user-dimensioned structures, in Cartesian meters."""

from bisect import bisect_right
from dataclasses import asdict, dataclass
from math import atan2, degrees, dist, hypot, isfinite, remainder

KINDS = ("Riser", "Pier", "Elevated platform", "Station platform", "Bridge", "Bridge with rail")
SUPPORTS = KINDS[:2]
BRIDGES = KINDS[4:]
EPS = 1e-8


@dataclass(frozen=True)
class Structure:
    """A route-relative support or deck. Optional dimensions represent unknown measurements."""

    kind: str
    station: float
    span: float = 0
    width: float = 0.06
    offset: float = 0
    base: float = 0  # support base or station-platform top, relative to board datum
    bed: float = 0  # railhead down to support contact / deck top
    minimum: float = 0
    maximum: float | None = None
    thickness: float | None = None
    envelope: float | None = None


@dataclass(frozen=True)
class Profile:
    """Named gradient anchored to actual directed (part ID, start, end) rail paths."""

    name: str
    legs: tuple[tuple[int, int, int], ...]
    start_z: float
    end_z: float
    structures: tuple[Structure, ...] = ()

    def height(self, station, run):
        """Interpolate a railhead elevation at horizontal distance along this profile."""
        return self.start_z + (self.end_z - self.start_z) * (station / run)

    def grade(self, run):
        """Return signed rise per hundred units of horizontal centerline run."""
        return 100 * (self.end_z - self.start_z) / run


def directed_paths(plan):
    """Index both traversal directions; a diamond contributes only its two through routes."""
    paths = {}
    for part in plan.parts:
        for route in part.paths:
            length = route.samples[-1][0]
            paths[part.id, route.start, route.end] = route.samples
            paths[part.id, route.end, route.start] = tuple(
                (length - s, pt) for s, pt in reversed(route.samples)
            )
    return paths


def joint_map(plan):
    """Resolve aliases at a single throat by part and physical connector coordinates."""
    result = {}
    for joint in plan.joints:
        a, b = joint.a, joint.b
        first, second = (a.part_id, a.point), (b.part_id, b.point)
        result[first], result[second] = second, first
    return result


def continuations(plan, legs, paths):
    """Offer only unused rail paths entered through the saved joint at the current exit."""
    used = {(p, min(a, b), max(a, b)) for p, a, b in legs}
    if not legs:
        return list(paths)
    parts = {p.id: p for p in plan.parts}
    key, _, index = legs[-1]
    target = joint_map(plan).get((key, parts[key].connectors[index]))
    return [
        leg
        for leg in paths
        if (leg[0], parts[leg[0]].connectors[leg[1]]) == target
        and (leg[0], min(leg[1:]), max(leg[1:])) not in used
    ]


def route_distances(plan, legs, paths):
    """Measure a nonempty connected draft in meters, using its indexed world connectors."""
    if not legs:
        raise ValueError("Choose a first section to measure.")
    parts = {part.id: part for part in plan.parts}
    first, entry, _ = legs[0]
    last, _, exit_index = legs[-1]
    along = sum(paths[leg][-1][0] for leg in legs)
    return along, dist(parts[first].connectors[entry], parts[last].connectors[exit_index])


def stations(legs, paths):
    """Concatenate directed samples into a side-profile distance axis."""
    points = []
    offset = 0.0
    for leg in legs:
        line = paths[leg]
        points.extend((offset + s, pt) for s, pt in (line[1:] if points else line))
        offset += line[-1][0]
    return points


def _number(value):
    return type(value) in (float, int) and abs(value) <= 1e9 and isfinite(value)


def validate(plan):
    """Reject broken routes, conflicting heights, out-of-span structures and malformed records."""
    if not plan.profiles:
        return
    parts = {p.id: p for p in plan.parts}
    paths, joints = directed_paths(plan), joint_map(plan)
    names, occupied, heights = set(), set(), {}
    routes_z = {}
    for profile in plan.profiles:
        if (
            not isinstance(profile.name, str)
            or not profile.name.strip()
            or profile.name in names
            or not profile.legs
            or not all(map(_number, (profile.start_z, profile.end_z)))
        ):
            raise ValueError("Enter a unique profile name, a route and finite endpoint elevations.")
        names.add(profile.name)
        for leg in profile.legs:
            if len(leg) != 3 or any(type(i) is not int for i in leg) or leg not in paths:
                raise ValueError("Profile references an unknown rail route.")
        run = sum(paths[leg][-1][0] for leg in profile.legs)
        if run <= EPS:
            raise ValueError("Grade requires a positive horizontal run.")
        previous = None
        station = 0.0
        for leg in profile.legs:
            key, a, b = leg
            edge = (key, min(a, b), max(a, b))
            if edge in occupied:
                raise ValueError(f"Part {key} already has a profile on this route.")
            occupied.add(edge)
            start, end = (key, parts[key].connectors[a]), (key, parts[key].connectors[b])
            if previous and (joints.get(previous) != start or dist(previous[1], start[1]) > 1e-7):
                raise ValueError("The profile needs a saved joint between consecutive sections.")
            for node, s in ((start, station), (end, station + paths[leg][-1][0])):
                z = profile.height(s, run)
                canonical = min(node, joints.get(node, node))
                if abs(heights.setdefault(canonical, z) - z) > EPS:
                    raise ValueError(
                        f"Conflicting railhead elevations at part {key}. Match the joined ends."
                    )
            routes_z[edge] = (profile, run, station, leg)
            station += paths[leg][-1][0]
            previous = end
        for asset in profile.structures:
            values = (
                asset.station,
                asset.span,
                asset.width,
                asset.base,
                asset.bed,
                asset.offset,
                asset.minimum,
            )
            optional = (asset.maximum, asset.thickness, asset.envelope)
            if (
                asset.kind not in KINDS
                or not all(map(_number, values))
                or any(v is not None and not _number(v) for v in optional)
            ):
                raise ValueError("Structure has an unknown type or invalid dimension.")
            if (
                asset.station < 0
                or asset.span < 0
                or asset.station + asset.span > run + EPS
                or asset.width <= 0
                or asset.bed < 0
                or asset.minimum < 0
                or any(v is not None and v < 0 for v in optional)
                or (asset.maximum is not None and asset.minimum > asset.maximum)
            ):
                raise ValueError(
                    "Check the structure station, span, width, thickness and height range."
                )
            if (asset.kind in SUPPORTS) != (asset.span == 0):
                raise ValueError("Give decks a positive span and supports a single station.")

            if asset.kind == "Bridge with rail":
                positions = [0.0]
                for leg in profile.legs:
                    positions.append(positions[-1] + paths[leg][-1][0])
                if not any(
                    abs(a - asset.station) <= EPS and abs(b - a - asset.span) <= EPS
                    for a, b in zip(positions, positions[1:])
                ):
                    raise ValueError("An integral bridge must span one whole placed rail section.")
    # A manufactured diamond is a single at-grade crossing even though routes have no joint.
    for part in parts.values():
        if len(part.connectors) != 4 or len(set(part.connectors)) != 4 or len(part.paths) != 2:
            continue
        routes = [routes_z.get((part.id, r.start, r.end)) for r in part.paths]
        if all(routes):
            crossing_z = [p.height(s + paths[leg][-1][0] / 2, run) for p, run, s, leg in routes]
            if abs(crossing_z[0] - crossing_z[1]) > EPS:
                raise ValueError(f"Both routes on diamond {part.id} must meet at the same elevation.")


def decode(records):
    """Decode native JSON records into immutable values; validate geometry after loading the plan."""
    if not isinstance(records, list):
        raise ValueError("Expected an array of profiles.")
    return tuple(
        Profile(
            **{
                **r,
                "legs": tuple(tuple(x) for x in r["legs"]),
                "structures": tuple(Structure(**x) for x in r["structures"]),
            }
        )
        for r in records
    )


def encode(plan):
    """Preserve route IDs, endpoint heights and structure measurements in native library snapshots."""
    return [asdict(p) for p in plan.profiles]


def at(line, station):
    """Interpolate XY and a unit left normal on the catalog centerline at the given station."""
    i = min(len(line) - 1, max(1, bisect_right(line, station, key=lambda item: item[0])))
    a, (x, y) = line[i - 1]
    b, (u, v) = line[i]
    fraction = max(0.0, min(1.0, (station - a) / (b - a)))
    length = hypot(u - x, v - y)
    normal = ((y - v) / length, (u - x) / length) if length else (0.0, 1.0)
    return (x + (u - x) * fraction, y + (v - y) * fraction), normal


def footprint(line, asset):
    """Return a plan-view ribbon along the chosen route, or a square support footprint."""
    start, end = asset.station, asset.station + asset.span
    stops = [start, *(s for s, _ in line if start < s < end), end]
    sides = [[], []]
    for i, s in enumerate(stops):
        (x, y), (nx, ny) = at(line, s)
        if asset.kind in SUPPORTS:
            along = (-0.5 if i == 0 else 0.5) * asset.width
            x, y = x + ny * along, y - nx * along
        for side, sign in zip(sides, (-1, 1)):
            d = asset.offset + sign * asset.width / 2
            side.append((x + nx * d, y + ny * d))
    return tuple(sides[0] + sides[1][::-1])


def support_height(profile, run, asset):
    """Return railhead minus roadbed and base, and whether the specified support can reach it."""
    top = profile.height(asset.station, run) - asset.bed
    if asset.kind == "Pier":
        decks = [
            s
            for s in profile.structures
            if s.kind in (*BRIDGES, "Elevated platform")
            and s.station - EPS <= asset.station <= s.station + s.span + EPS
        ]
        if decks:
            if len(decks) != 1 or decks[0].thickness is None:
                return None, None
            top = profile.height(asset.station, run) - decks[0].bed - decks[0].thickness
    height = top - asset.base
    if height < asset.minimum - EPS:
        return height, False
    return height, None if asset.maximum is None else height <= asset.maximum + EPS


def _cross(a, b, c, d):
    """Return fractions at a transverse centerline crossing, including sampled curve vertices."""
    x, y = b[0] - a[0], b[1] - a[1]
    u, v = d[0] - c[0], d[1] - c[1]
    det = x * v - y * u
    if abs(det) <= 1e-12 * hypot(x, y) * hypot(u, v):
        return None
    h, k = c[0] - a[0], c[1] - a[1]
    t, f = (h * v - k * u) / det, (h * y - k * x) / det
    if -EPS <= t <= 1 + EPS and -EPS <= f <= 1 + EPS:
        return min(1, max(0, t)), min(1, max(0, f))


def _overlap(upper, lower, start, end):
    """Return clipped stations and lower-path fractions for coincident passes.

    Sample-for-sample curves may have opposite directions. Straight sections can
    overlap for only part of their length, including a bridge ending within that overlap.
    """
    aligned = lower if dist(upper[0][1], lower[0][1]) < EPS else lower[::-1]
    length = upper[-1][0]
    if len(aligned) == len(upper) and all(dist(a[1],b[1]) < EPS for a,b in zip(upper,aligned)):
        return [(s,s/length if aligned is lower else 1-s/length) for s in (start,end)]
    if len(upper) != 2 or len(lower) != 2:
        return ()
    x,y = upper[0][1]
    dx,dy = (upper[1][1][0]-x)/length,(upper[1][1][1]-y)/length
    projected = []
    for _,(u,v) in lower:
        if abs((u-x)*dy-(v-y)*dx) > EPS:
            return ()
        projected.append((u-x)*dx+(v-y)*dy)
    lo,hi = max(start,min(projected)),min(end,max(projected))
    if hi-lo <= EPS:
        return ()
    a,b = projected
    return [(s,(s-a)/(b-a)) for s in (lo,hi)]


def crossings(plan, profile, bridge, paths):
    """Report centerline overpasses under a bridge span, with unknowns for unresolved lower heights."""
    elevations = {}
    for other in plan.profiles:
        run = sum(paths[l][-1][0] for l in other.legs)
        s = 0.0
        for key, a, b in other.legs:
            z0 = other.height(s, run)
            s += paths[key, a, b][-1][0]
            z1 = other.height(s, run)
            elevations[key, a, b], elevations[key, b, a] = (z0, z1), (z1, z0)
    line = stations(profile.legs, paths)
    run = line[-1][0]
    # Discard rail paths whose plan bounding box misses the whole deck before comparing chords.
    ends = (bridge.station, bridge.station + bridge.span)
    span = [at(line, s)[0] for s in ends] + [pt for s, pt in line if ends[0] < s < ends[1]]

    def bounds(points):
        xs, ys = zip(*points)
        return min(xs), min(ys), max(xs), max(ys)

    left, bottom, right, top = bounds(span)
    candidates = {}
    for lower, samples in paths.items():
        if lower[1] < lower[2]:
            x0, y0, x1, y1 = bounds(pt for _, pt in samples)
            if x0 <= right + EPS and left - EPS <= x1 and y0 <= top + EPS and bottom - EPS <= y1:
                candidates[lower] = samples
    joints = joint_map(plan)
    by_id = {p.id:p for p in plan.parts}
    results = []
    offset = 0.0
    for leg in profile.legs:
        upper = paths[leg]
        for lower, samples in candidates.items():
            if lower[0] == leg[0]:
                continue
            # Coincident passes have distinct identities. For the same sampled centerline
            # the clearance is linear in station, so the minimum occurs at a clipped end.
            clipped = (max(0., bridge.station-offset),
                       min(upper[-1][0], bridge.station+bridge.span-offset))
            if clipped[1] <= clipped[0]+EPS:
                continue
            overlap = _overlap(upper,samples,*clipped)
            if overlap:
                readings = []
                for along,fraction in overlap:
                    station = offset+along
                    z = elevations.get(lower)
                    lower_z = None if z is None else z[0]+fraction*(z[1]-z[0])
                    railhead = profile.height(station,run)
                    if lower_z is not None and lower_z > railhead+EPS:
                        continue
                    gap = None if lower_z is None or bridge.thickness is None else (
                        railhead-bridge.bed-bridge.thickness-lower_z)
                    readings.append((station,lower,lower_z,gap))
                if readings:
                    results.append(min(readings,key=lambda row: row[3] if row[3] is not None else 0.))
                continue
            x0,y0,x1,y1 = bounds(pt for _,pt in samples)
            for (s, a), (t, b) in zip(upper, upper[1:]):
                if t < clipped[0]-EPS or s > clipped[1]+EPS:
                    continue
                if (max(a[0],b[0]) < x0-EPS or min(a[0],b[0]) > x1+EPS or
                        max(a[1],b[1]) < y0-EPS or min(a[1],b[1]) > y1+EPS):
                    continue
                for (u, c), (v, d) in zip(samples, samples[1:]):
                    hit = _cross(a, b, c, d)
                    if hit is None:
                        continue
                    along = s + hit[0] * (t - s)
                    station = offset + along
                    loc = u + hit[1] * (v - u)
                    # Coincident connector aliases at a turnout refer to the same physical throat.
                    upper_end = upper[0][1] if along < EPS else upper[-1][1]
                    lower_end = samples[0][1] if loc < EPS else samples[-1][1]
                    if (
                        min(along, upper[-1][0] - along) < EPS
                        and min(loc, samples[-1][0] - loc) < EPS
                        and joints.get((leg[0], upper_end)) == (lower[0], lower_end)
                    ):
                        continue
                    if (min(along, upper[-1][0] - along) < EPS and
                            min(loc, samples[-1][0] - loc) < EPS):
                        # Adjacent sampled arcs can touch at a tangent. Their chords meet
                        # at a small angle even though the physical tracks do not cross.
                        hi = leg[1] if along < EPS else leg[2]
                        lo = lower[1] if loc < EPS else lower[2]
                        if abs(remainder(by_id[leg[0]].headings[hi]-by_id[lower[0]].headings[lo],180)) < 1e-6:
                            continue
                    if not bridge.station - EPS <= station <= bridge.station + bridge.span + EPS:
                        continue
                    if any(r[1] == lower and abs(r[0] - station) < EPS for r in results):
                        continue
                    heights = elevations.get(lower)
                    lower_z = (
                        None
                        if heights is None
                        else heights[0] + (heights[1] - heights[0]) * loc / samples[-1][0]
                    )
                    underside = (
                        None
                        if bridge.thickness is None
                        else profile.height(station, run) - bridge.bed - bridge.thickness
                    )
                    gap = None if lower_z is None or underside is None else underside - lower_z
                    results.append((station, lower, lower_z, gap))
        offset += upper[-1][0]
    return results


def revolution(plan, profile, paths):
    """Identify a co-tangent turn whose directed travel heading winds once around the board."""
    parts = {p.id:p for p in plan.parts}
    first,entry,_ = profile.legs[0]
    last,_,exit_index = profile.legs[-1]
    start = parts[first].headings[entry]+180
    finish = parts[last].headings[exit_index]
    if (dist(parts[first].connectors[entry],parts[last].connectors[exit_index]) > EPS
            or abs(remainder(finish-start,360)) > 1e-6):
        return False
    previous = start
    winding = 0.
    for leg in profile.legs:
        samples = paths[leg]
        for (_,a),(_,b) in zip(samples,samples[1:]):
            if a != b:
                heading = degrees(atan2(b[1]-a[1],b[0]-a[0]))
                winding += remainder(heading-previous,360)
                previous = heading
    return abs(abs(winding+remainder(finish-previous,360))-360) <= 1e-6
