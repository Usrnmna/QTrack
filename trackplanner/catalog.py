"""Construct original trackbed and rail geometry from packaged sectional dimensions."""
from dataclasses import dataclass, replace
from functools import lru_cache
from itertools import pairwise
import os
from pathlib import Path
import sqlite3

from . import catalog_db
import json
from math import atan2, ceil, cos, degrees, hypot, isfinite, radians, sin

from .model import Point, RailPath
from .units import length_text


@dataclass(frozen=True)
class TrackSystem:
    """Shared series metadata. Planning connections match scale, running gauge and rail count."""
    scale: str
    series: str
    gauge_m: float
    rail_count: int
    width_m: float
    power_system: str
    connector_profile: str | None = None

    brand_id: str = ""
    brand: str = ""

    def __post_init__(self):
        """Reject unclassified rails or power before a system can supply any joint targets."""
        if (self.rail_count, self.power_system) == (0, "Unpowered"):
            return
        if self.rail_count not in (2, 3) or self.power_system not in ("AC", "DC"):
            raise ValueError(f"Unqualified rail or power system for {self.series}")

    @property
    def electrical_group(self):
        """Identify a conventional planning circuit independently of its mechanical joiner."""
        return f"{self.rail_count}-rail {self.power_system}" if self.rail_count else "Unpowered"

    def compatible(self, other):
        """Require the same planning interface, including any explicitly qualified joiner."""
        return (self.scale, self.gauge_m, self.rail_count, self.power_system, self.connector_profile) == (
            other.scale, other.gauge_m, other.rail_count, other.power_system, other.connector_profile)


@dataclass(frozen=True)
class ConnectorInterface:
    """A physical end with an optional exact series match and mechanical mating type."""
    system: TrackSystem
    mating: str = "neutral"
    exact: bool = False

    def compatible(self, other):
        """Match qualified adapter interfaces strictly and retain legacy joints elsewhere."""
        if self.exact or other.exact:
            if self.system != other.system:
                return False
        elif not self.system.compatible(other.system):
            return False
        if self.mating == "pin":
            return other.mating == "socket"
        if self.mating == "socket":
            return other.mating == "pin"
        if self.mating == "receiver":
            return other.mating == "neutral"
        return other.mating in ("neutral", "receiver")


@dataclass(frozen=True)
class Definition:
    """Indexed connector centers, filled trackbed polygons and rail polylines, in meters."""
    connectors: tuple[Point, ...]
    headings: tuple[float, ...]
    beds: tuple[tuple[Point, ...], ...]
    rails: tuple[tuple[Point, ...], ...]
    system: TrackSystem
    name: str
    category: str
    family: str
    size_m: float
    dimension_format: str
    number: str
    secondary_size_m: float | None = None
    designation: str = ""
    paths: tuple[RailPath, ...] = ()
    shape: str = ""
    mirror: tuple[str, tuple[int, ...]] | None = None

    interfaces: tuple[ConnectorInterface, ...] = ()

    def interface(self, index):
        """Return the indexed physical interface, using the series default for older records."""
        return self.interfaces[index] if self.interfaces else ConnectorInterface(self.system)

    def mates(self, index, other, other_index):
        """Decide whether two indexed interfaces admit a planning joint in either direction."""
        if not self.interfaces and not other.interfaces:
            return self.system.compatible(other.system)
        return self.interface(index).compatible(other.interface(other_index))

    def dimensions(self, unit):
        """Format the measured length in the selected unit; branch and sweep angles remain degrees."""
        secondary = length_text(self.secondary_size_m, unit) if self.secondary_size_m is not None else ""
        return self.dimension_format.format(size=length_text(self.size_m, unit), secondary=secondary, unit=unit)

    def label(self, unit):
        return f"{self.name} · {self.dimensions(unit)}"


def _line(a, b):
    """Return center and unit normal at each end for symmetric gauge offsets."""
    dx, dy = b[0]-a[0], b[1]-a[1]
    length = hypot(dx, dy)
    return [(point, (-dy/length, dx/length)) for point in (a, b)]


def _arc(cx, cy, radius, start, sweep):
    """Sample both ends and at most one degree per chord, with exact radial normals."""
    steps = ceil(abs(sweep))
    angles = (radians(start + sweep*i/steps) for i in range(steps+1))
    return [((cx+radius*cos(a), cy+radius*sin(a)), (cos(a), sin(a))) for a in angles]


def _turnout_branch(throat, radius, sweep, entry_lead=0, exit_lead=0):
    """Return shared approach and diverging sections, in meters from a +x entry tangent."""
    side = 1 if sweep > 0 else -1
    start = (throat[0] + entry_lead, throat[1])
    arc = _arc(start[0], start[1] + side*radius, radius, -side*90, sweep)
    branch = [arc]
    if exit_lead:
        x, y = arc[-1][0]
        angle = radians(sweep)
        branch.append(_line((x, y), (x + exit_lead*cos(angle), y + exit_lead*sin(angle))))
    approach = [_line(throat, start)] if entry_lead else []
    return approach, branch


def _traced_branch(stations, side):
    """Build a mirrored template polyline in meters and bisect its corners for continuous rail outlines."""
    if (len(stations) < 3 or tuple(stations[0]) != (0, 0) or stations[1][1] != 0
            or not all(isfinite(x) and isfinite(y) and y >= 0 for x, y in stations)
            or not all(a[0] < b[0] for a, b in pairwise(stations))):
        raise ValueError("A traced branch needs increasing forward stations from a common entry tangent")
    points = [(x, side*y) for x, y in stations]
    segments = [_line(a, b) for a, b in pairwise(points)]
    outline = [segments[0][0]]
    for before, after in pairwise(segments):
        point, (ax, ay) = before[-1]
        bx, by = after[0][1]
        nx, ny = ax + bx, ay + by
        length = hypot(nx, ny)
        outline.append((point, (nx/length, ny/length)))
    outline.append(segments[-1][-1])
    return segments, outline


def _rail_path(start, end, sections):
    """Join line and arc samples, converting each angular chord to its true centerline length."""
    distance = 0.
    samples = []
    for section in sections:
        previous_normal = None
        for point, normal in section:
            if samples:
                delta = hypot(point[0]-samples[-1][1][0], point[1]-samples[-1][1][1])
                if previous_normal is not None:
                    x, y = previous_normal
                    angle = abs(atan2(x*normal[1]-y*normal[0], x*normal[0]+y*normal[1]))
                    if angle:
                        delta *= angle / (2*sin(angle/2))
                distance += delta
            if not samples or distance > samples[-1][0]:
                samples.append((distance, point))
            previous_normal = normal
    return RailPath(start, end, tuple(samples))


def _definition(item, system, systems):
    """Generate routes in the hosted placement frame. Endpoint order is file-format data."""
    width, gauge = item.get("deck_width", system.width_m), system.gauge_m
    secondary = None
    sections = None
    shape = item["shape"]
    if shape == "straight":
        size, pattern = item["length"], "{size} {unit}"
        half = item["length"]/2
        ends = ((half, 0), (-half, 0))
        headings = (0, 180)
        routes = [_line(*ends)]
        if "deck_width" in item:
            secondary, pattern = width, "{size} {unit} · deck ≈ {secondary} {unit} wide"
    elif shape == "curve":
        size, pattern = item["radius"], "R {size} {unit}"
        if system.scale == "O":
            pattern = item["family"] + " · center radius {size} {unit}"
        radius, sweep = item["radius"], item["sweep"]
        arc = _arc(radius, 0, radius, 180+sweep/2, -sweep)
        ends = (arc[0][0], arc[-1][0])
        headings = (270+sweep/2, 90-sweep/2)
        routes = [arc]
    elif shape == "sectional_turnout":
        # Native order: one physical throat, through exit, diverging exit. Both
        # routes start on the same tangent. Positive y is left when facing +x.
        size, secondary = item["length"], item["radius"]
        side = {"left": 1, "right": -1}[item["hand"]]
        sweep = side * item["sweep"]
        throat = (-size/2, 0)
        entry, branch = _turnout_branch(throat, secondary, sweep,
                                        item.get("entry_lead", 0), item.get("exit_lead", 0))
        ends = (throat, (size/2, 0), branch[-1][-1][0])
        headings = (180, 0, sweep)
        routes = [_line(*ends[:2]), *branch]
        # Render the shared entry rail once. Both traversals include its length.
        sections = [(0, 1, routes[:1]), (0, 2, entry + branch)]
        pattern = "{size} {unit} · R {secondary} {unit} · " + f'{abs(sweep):g}°'
    elif shape == "traced_turnout":
        size = item["length"]
        side = {"left": 1, "right": -1}[item["hand"]]
        branch, outline = _traced_branch(item["branch_stations"], side)
        start, end = branch[-1][0][0], branch[-1][-1][0]
        sweep = degrees(atan2(end[1]-start[1], end[0]-start[0]))
        ends = ((0, 0), (size, 0), end)
        headings = (180, 0, sweep)
        routes = [_line(*ends[:2]), outline[1:]]
        sections = [(0, 1, routes[:1]), (0, 2, branch)]
        pattern = "{size} {unit} · " + f"{abs(sweep):.2f}°"
    elif shape == "staggered_three_way":
        # Native connectors follow the branching order: throat, through, first road, second road.
        size, secondary = item["radius"], item["second_radius"]
        sweep = {"left": 1, "right": -1}[item["hand"]] * item["sweep"]
        throat, through = (0, 0), (item["length"], 0)
        _, first = _turnout_branch(throat, size, sweep)
        entry, second = _turnout_branch(throat, secondary, -sweep, item["entry_lead"], item.get("exit_lead", 0))
        ends = (throat, through, first[-1][-1][0], second[-1][-1][0])
        headings = (180, 0, sweep, -sweep)
        routes = [_line(throat, through), *first, *second]
        sections = [(0, 1, routes[:1]), (0, 2, first), (0, 3, entry + second)]
        pattern = "R {size} / {secondary} {unit} · " + f'{abs(sweep):g}°'
    elif shape == "two_radius_turnout":
        # Both routes share one throat and tangent. Index 1 always follows the
        # outside road, index 2 the inside road, for either hand.
        size, secondary = item["outer_radius"], item["inner_radius"]
        outer, inner = item["outer_sweep"], item["inner_sweep"]
        side = {"left": 1, "right": -1}[item["hand"]]
        lead = item.get("outer_lead", 0)
        outer_path = [_arc(lead, side*size, size, -side*90, side*outer)]
        if lead:
            outer_path.insert(0, _line((0, 0), (lead, 0)))
        inner_arc = _arc(0, side*secondary, secondary, -side*90, side*inner)
        routes = [*outer_path, inner_arc]
        ends = ((0, 0), outer_path[-1][-1][0], inner_arc[-1][0])
        sections = [(0, 1, outer_path), (0, 2, [inner_arc])]
        headings = (180, side*outer, side*inner)
        pattern = ("Outer R {size} {unit} " + f"{outer:g}°" +
                   " · Inner R {secondary} {unit} " + f"{inner:g}°")
    elif shape in ("wye_turnout", "three_way_turnout"):
        size, sweep = item["radius"], item["sweep"]
        branches = [_turnout_branch((0, 0), size, side*sweep,
                                    item.get("entry_lead", 0), item.get("exit_lead", 0))
                    for side in (1, -1)]
        approach = branches[0][0]
        # Both itineraries include the common lead. Draw that length once.
        routes = list(approach)
        paths_from_throat = []
        exits = []
        for entry, branch in branches:
            routes.extend(branch)
            exits.append(branch[-1][-1][0])
            paths_from_throat.append(entry + branch)
        exit_angles = [sweep, -sweep]
        pattern = "R {size} {unit} · " + f"±{sweep:g}°"
        if shape == "three_way_turnout":
            secondary = item["length"]
            through = _line((0, 0), (secondary, 0))
            routes.insert(0, through)
            exits.insert(0, (secondary, 0))
            exit_angles.insert(0, 0)
            paths_from_throat.insert(0, [through])
            pattern += " · through {secondary} {unit}"
        sections = [(0, index, path) for index, path in enumerate(paths_from_throat, 1)]
        ends = ((0, 0), *exits)
        headings = (180, *exit_angles)
    elif shape == "double_slip":
        # Equal intersecting straights with two circular slip roads. The drawn
        # through length and crossing angle fix the radius at the four rail ends.
        size, angle = item["length"], item["angle"]
        half_angle = radians(angle/2)
        x, y = size/2*cos(half_angle), size/2*sin(half_angle)
        secondary = x / sin(half_angle)
        ends = ((-x, -y), (x, y), (-x, y), (x, -y))
        headings = (180+angle/2, angle/2, 180-angle/2, -angle/2)
        routes = [_line(*ends[:2]), _line(*ends[2:]),
                  _arc(0, -y-secondary*cos(half_angle), secondary, 90+angle/2, -angle),
                  _arc(0, y+secondary*cos(half_angle), secondary, -90-angle/2, angle)]
        sections = [(a, b, [route]) for (a, b), route in zip(
            ((0, 1), (2, 3), (0, 3), (2, 1)), routes, strict=True)]
        pattern = "{size} {unit} · " + f"{angle:g}° double slip"
    elif shape == "angled_crossing":
        # The two through tracks share a geometric intersection without sharing a route.
        size = item["length"]
        half = size / 2
        angle = item["angle"]
        other_length = item.get("other_length", size)
        before = item.get("other_start_to_intersection", other_length / 2)
        if not 0 < before < other_length:
            raise ValueError("The crossing intersection must lie between the rail ends")
        after = other_length - before
        dx, dy = cos(radians(angle)), sin(radians(angle))
        ends = ((-half, 0), (half, 0), (-before*dx, -before*dy), (after*dx, after*dy))
        headings = (180, 0, 180+angle, angle)
        routes = [_line(*ends[:2]), _line(*ends[2:])]
        pattern = "{size} {unit} each"
        if "other_length" in item:
            secondary, pattern = item["other_length"], "{size} / {secondary} {unit}"
    elif shape == "left_turnout":
        size, pattern = item["length"], "{size} {unit} · " + f'{item["sweep"]:g}° branch'
        half, start, radius = item["length"]/2, item["branch_start"], item["radius"]
        ends = ((-half, 0), (half, 0), tuple(item["branch_exit"]))
        ex, ey = item["exit_start"]
        headings = (180, 0, degrees(atan2(ends[2][1]-ey, ends[2][0]-ex)))
        routes = [_line(*ends[:2]), _arc(start, radius, radius, -90, item["sweep"]),
                  _line(tuple(item["exit_start"]), ends[2])]
    elif shape == "curved_turnout":
        # The two diverging paths share a physical throat. V3 numbers both route starts.
        radius, lead = item["radius"], item["lead"]
        closed, thrown = item["closed_sweep"], item["thrown_sweep"]
        left = item["hand"] == "left"
        direction = 1 if left else -1
        start = 0 if left else 180
        main = _arc(-direction*radius, lead, radius, start, direction*closed)
        branch = _arc(-direction*radius, 0, radius, start, direction*thrown)
        ends = ((0, 0), main[-1][0], (0, 0), branch[-1][0])
        headings = (270, 90+direction*closed, 270, 90+direction*thrown)
        routes = [_line((0, 0), (0, lead)), main, branch]
        size, pattern = radius, "R {size} {unit} · " + f"{closed:g}° / {thrown:g}°"
    elif shape == "diamond":
        h = item["half_span_xy"]
        size, pattern = 2*h, "{size} × {size} {unit}"
        ends = ((-h, h), (h, -h), (-h, -h), (h, h))
        headings = (135, -45, -135, 45)
        routes = [_line(*ends[:2]), _line(*ends[2:])]
    else:
        raise ValueError(f"Unknown catalog shape {shape!r}")

    if shape == "left_turnout":
        sections = [(0, 1, routes[:1]), (0, 2, [_line(ends[0], (start, 0)), *routes[1:]])]
    elif shape == "curved_turnout":
        sections = [(0, 1, routes[:2]), (2, 3, routes[2:])]
    elif sections is None:
        if len(routes) == 2:
            sections = [(0, 1, routes[:1]), (2, 3, routes[1:]) if len(ends) == 4 else (0, 2, routes[1:])]
        else:
            sections = [(0, 1, routes)]

    def offset(route, distance):
        return tuple((x + nx*distance, y + ny*distance) for (x, y), (nx, ny) in route)

    beds = tuple(offset(route, width/2) + offset(route, -width/2)[::-1] for route in routes)
    offsets = (-1, 0, 1) if system.rail_count == 3 else (-1, 1)
    rails = tuple(offset(route, side*gauge/2) for route in routes for side in offsets)
    interfaces = []
    if "interfaces" in item:
        if len(item["interfaces"]) != len(ends):
            raise ValueError("Expected one interface per indexed connector")
        for record in item["interfaces"]:
            target = systems[record["system"]]
            mating = record.get("mating", "neutral")
            if mating not in ("neutral", "receiver", "pin", "socket"):
                raise ValueError(f"Unknown connector mating type {mating!r}")
            if (target.scale, target.gauge_m, target.electrical_group) != (
                    system.scale, system.gauge_m, system.electrical_group):
                raise ValueError("Straight interfaces require a shared scale, gauge and circuit")
            interfaces.append(ConnectorInterface(target, mating, True))
    return Definition(ends, headings, beds, rails, system, item["name"], item["category"],
                      item.get("family", ""), size, pattern, item["number"], secondary,
                      item.get("designation", ""), tuple(_rail_path(*s) for s in sections), shape,
                      interfaces=tuple(interfaces))


@dataclass(frozen=True)
class Catalog:
    """Geometry and origin of the catalog snapshot shared by import and editing."""
    libraries: dict
    backend: str
    path: Path
    diagnostic: str


def _link_mirrors(library, records, definitions):
    """Bind both directions of authored pairs while preserving indexed route identities."""
    for key, record in records.items():
        if "mirror" not in record:
            continue
        source = f"{library}.{key}"
        pair = record["mirror"]
        target = f"{library}.{pair['article']}"
        first, second = definitions[source], definitions[target]
        indices = tuple(pair["connectors"])
        if (source == target or first.mirror or second.mirror
                or len(indices) != len(first.connectors) or any(type(i) is not int for i in indices)
                or sorted(indices) != list(range(len(second.connectors)))):
            raise ValueError(f"Invalid mirror pair or connector map for {source} / {target}")
        if {(indices[r.start], indices[r.end]) for r in first.paths} != {(r.start, r.end) for r in second.paths}:
            raise ValueError(f"Mirror map changes the indexed routes for {source} / {target}")
        reverse = tuple(indices.index(i) for i in range(len(indices)))
        definitions[source] = replace(first, mirror=(target, indices))
        definitions[target] = replace(second, mirror=(source, reverse))


def resolve_catalog(directory, disable=False):
    """Load the indexed definitions once or reconstruct all geometry from the independent file."""
    source = directory / "catalog.json"
    database = directory / "catalog.sqlite3"
    failures = (OSError, sqlite3.Error, ValueError, TypeError, KeyError, IndexError, ArithmeticError)
    def geometry(data):
        libraries = {}
        systems = {lib: TrackSystem(spec["scale"], spec["series"], spec["gauge_m"],
                                 spec["rail_count"], spec["width_m"], spec["power_system"], spec.get("connector_profile"),
                                 spec["brand_id"], spec["brand"])
                   for lib, spec in data["libraries"].items()}
        for lib, spec in data["libraries"].items():
            libraries[lib] = {f"{lib}.{key}": _definition(item, systems[lib], systems)
                              for key, item in spec["parts"].items()}
            _link_mirrors(lib, spec["parts"], libraries[lib])
        return libraries

    reason = "SQLite disabled by TRACKPLANNER_CATALOG=file"
    if not disable:
        try:
            manifest = json.loads((directory / "catalog-manifest.json").read_bytes())
            if source.is_file() and catalog_db.digest(source) != manifest["source_sha256"]:
                raise ValueError("stale database for the packaged catalog source")
            data = catalog_db.read_database(database, manifest)
            return Catalog(geometry(data), "sqlite", database, data["revision"])
        except failures as exc:
            reason = f"SQLite unavailable at {database}: {exc}"
    try:
        data = json.loads(source.read_bytes())
        return Catalog(geometry(data), "file", source, reason)
    except failures as exc:
        raise ValueError(f"{reason}. Cannot use {source}: {exc}. Reinstall the catalog bundle.") from exc


@lru_cache(maxsize=2)
def _snapshot(disable):
    """Pin geometry and reported origin together for this process and selected mode."""
    return resolve_catalog(Path(__file__).resolve().parent, disable)


def active_catalog():
    """Return the catalog actually used by the import, library and editor entry points."""
    return _snapshot(os.environ.get("TRACKPLANNER_CATALOG") == "file")


def load_catalog():
    """Index the active geometry by library and full definition ID."""
    return active_catalog().libraries
