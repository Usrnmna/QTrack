"""Immutable geometry in Cartesian meters. The desktop owns screen coordinates."""
from dataclasses import dataclass
from math import cos, radians, sin
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .trains import Train
    from .annotations import Label, Pin, Tracing
    from .elevation import Profile
    from .flex import Flex
    from .references import ReferenceNotes

Point = tuple[float, float]


@dataclass(frozen=True)
class RailPath:
    """One traversable route in meters. Stations measure the true horizontal centerline run."""
    start: int
    end: int
    samples: tuple[tuple[float, Point], ...]  # (station, (x, y)); exact arc distances, sampled plan coordinates


@dataclass(frozen=True)
class Part:
    """World-space geometry for one placed track, including its saved transform."""
    id: int
    definition_id: str
    center: Point
    degrees: float
    connectors: tuple[Point, ...]
    beds: tuple[tuple[Point, ...], ...]
    rails: tuple[tuple[Point, ...], ...]

    headings: tuple[float, ...]
    paths: tuple[RailPath, ...]

    flex: "Flex | None" = None

    @classmethod
    def place(cls, part_id, definition_id, center, degrees, definition, flex=None):
        """Rotate catalog meters counterclockwise about the center, then translate."""
        if flex is not None:
            if definition.interfaces:
                raise ValueError("Choose a uniform track interface for shaped flex.")
            definition = flex.geometry(definition)
        theta = radians(degrees % 360)
        c, s = cos(theta), sin(theta)

        def world(x, y):
            return (center[0] + c * x - s * y, center[1] + s * x + c * y)

        def transform(points):
            return tuple(world(*point) for point in points)

        return cls(part_id, definition_id, center, degrees, transform(definition.connectors),
                   tuple(transform(bed) for bed in definition.beds),
                   tuple(transform(rail) for rail in definition.rails),
                   tuple((degrees % 360 + h) % 360 for h in definition.headings),
                   tuple(RailPath(r.start, r.end, tuple((s, world(*pt)) for s, pt in r.samples))
                         for r in definition.paths), flex)


@dataclass(frozen=True)
class Endpoint:
    """A saved connector identity and its resolved position in world meters."""
    part_id: int
    index: int
    point: Point


@dataclass(frozen=True)
class Joint:
    """Retain both saved endpoints, including any separation in the original file."""
    a: Endpoint
    b: Endpoint


@dataclass(frozen=True)
class Layout:
    """Complete validated view. Bounds include parts placed outside the boundary."""
    boundary: tuple[Point, ...]
    parts: tuple[Part, ...]
    joints: tuple[Joint, ...]

    libraries: tuple[str, ...] = ()
    profiles: tuple["Profile", ...] = ()

    openings: tuple[tuple[Point, ...], ...] = ()
    references: "ReferenceNotes | None" = None
    labels: tuple["Label", ...] = ()
    pins: tuple["Pin", ...] = ()
    tracing: "Tracing | None" = None
    locked: frozenset[int] = frozenset()

    trains: tuple["Train", ...] = ()

    def bounds(self):
        """Return the left, bottom, right and top extent for fitting the canvas."""
        points = (*self.boundary, *(pt for part in self.parts for bed in part.beds for pt in bed))
        if self.tracing:
            points += self.tracing.corners()
        if self.profiles:
            from .elevation import directed_paths, stations, footprint
            paths = directed_paths(self)
            for profile in self.profiles:
                line = stations(profile.legs, paths)
                points += tuple(pt for asset in profile.structures for pt in footprint(line, asset))
        xs, ys = zip(*points)
        return min(xs), min(ys), max(xs), max(ys)
