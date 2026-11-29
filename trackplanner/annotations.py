"""Connector-relative annotations and a portable, calibrated tracing raster."""
import base64
from dataclasses import dataclass
import math
import struct
import zlib

from . import elevation
from .model import Point
from .units import length_text

MAX_IMAGE_BYTES = 4 * 1024 * 1024
MAX_PIXELS = 4_000_000


@dataclass(frozen=True)
class Label:
    anchor: tuple[int, int]
    text: str


@dataclass(frozen=True)
class Pin:
    kind: str
    legs: tuple[tuple[int, int, int], ...]


@dataclass(frozen=True)
class Marking:
    """Current world geometry and display text derived from stable track IDs."""
    text: str
    points: tuple[Point, ...]
    kind: str
    anchor: Point
    meters: float | None = None


def referenced_parts(plan):
    """Return the section identities a deletion would detach from a label or pin."""
    return {label.anchor[0] for label in plan.labels} | {
        leg[0] for pin in plan.pins for leg in pin.legs}


def validate(plan):
    """Reject missing anchors and routes that no longer follow the chosen joined exits."""
    if not (plan.labels or plan.pins):
        return
    parts = {p.id: p for p in plan.parts}
    for label in plan.labels:
        part, index = label.anchor
        if (type(part) is not int or part not in parts or type(index) is not int
                or not 0 <= index < len(parts[part].connectors)):
            raise ValueError("Track label needs an existing connector.")
        if not isinstance(label.text, str) or not label.text.strip() or len(label.text) > 120:
            raise ValueError("Enter a track label of 1 to 120 characters.")
    if not plan.pins:
        return
    paths, joints = elevation.directed_paths(plan), elevation.joint_map(plan)
    for pin in plan.pins:
        if pin.kind not in ("along", "direct") or not pin.legs:
            raise ValueError("A pinned measurement needs a mode and a nonempty route.")
        visited, previous = set(), None
        for leg in pin.legs:
            if len(leg) != 3 or any(type(i) is not int for i in leg) or leg not in paths:
                raise ValueError("The pinned measurement references an unknown track path.")
            key, entry, exit_index = leg
            edge = (key, min(entry, exit_index), max(entry, exit_index))
            start = (key, parts[key].connectors[entry])
            if edge in visited or (previous is not None and joints.get(previous) != start):
                raise ValueError("Remove the pinned measurement before changing its route joints.")
            visited.add(edge)
            previous = (key, parts[key].connectors[exit_index])


def markings(plan, unit):
    """Resolve label anchors, selected turnout exits and distances against the current poses."""
    parts = {p.id: p for p in plan.parts}
    result = []
    for label in plan.labels:
        anchor = parts[label.anchor[0]].connectors[label.anchor[1]]
        result.append(Marking(label.text, (anchor,), "label", anchor))
    paths = elevation.directed_paths(plan) if plan.pins else {}
    for pin in plan.pins:
        along, direct = elevation.route_distances(plan, pin.legs, paths)
        if pin.kind == "along":
            title, meters = "Along track", along
            stations = elevation.stations(pin.legs, paths)
            points = tuple(pt for _, pt in stations)
            anchor, _ = elevation.at(stations, along / 2)
        else:
            title, meters = "Straight-line", direct
            first, last = pin.legs[0], pin.legs[-1]
            points = (parts[first[0]].connectors[first[1]], parts[last[0]].connectors[last[2]])
            anchor = tuple((a + b) / 2 for a, b in zip(*points))
        result.append(Marking(f"{title} · {length_text(meters, unit)} {unit}", points, pin.kind, anchor, meters))
    return result


def png_size(png):
    """Validate the bounded, noninterlaced RGBA PNG produced by the tracing importer.

    Check chunk CRCs and inflate at most the declared number of scanline bytes.
    Native file validation works independently of a GUI or local image plugins.
    """
    if (len(png) > MAX_IMAGE_BYTES or not png.startswith(b"\x89PNG\r\n\x1a\n")
            or len(png) < 33 or png[8:16] != b"\x00\x00\x00\rIHDR"):
        raise ValueError("Invalid or oversized tracing image.")
    width, height = struct.unpack(">II", png[16:24])
    if not width or not height or width * height > MAX_PIXELS or png[24:29] != bytes((8, 6, 0, 0, 0)):
        raise ValueError("Invalid tracing dimensions or pixel format.")
    stream = bytearray()
    pos = 8
    while pos + 12 <= len(png):
        size = int.from_bytes(png[pos:pos + 4], "big")
        tag = png[pos + 4:pos + 8]
        end = pos + 8 + size
        if end + 4 > len(png) or zlib.crc32(png[pos + 4:end]) != int.from_bytes(png[end:end + 4], "big"):
            raise ValueError("Damaged tracing image chunk.")
        if tag == b"IDAT":
            stream.extend(png[pos + 8:end])
        pos = end + 4
        if tag == b"IEND" and size == 0 and pos == len(png):
            break
    else:
        raise ValueError("Incomplete tracing image.")
    stride = 1 + 4 * width
    inflater = zlib.decompressobj()
    try:
        data = inflater.decompress(stream, stride * height + 1)
    except zlib.error as exc:
        raise ValueError("Damaged tracing pixels.") from exc
    if (len(data) != stride * height or not inflater.eof or inflater.unused_data
            or any(mode > 4 for mode in data[::stride])):
        raise ValueError("Invalid tracing pixels.")
    return width, height


def _finite_point(point):
    return len(point) == 2 and all(type(v) in (int, float) and abs(v) <= 1e9 for v in point)


@dataclass(frozen=True)
class Tracing:
    """One embedded raster. Image X increases rightward and image Y downward from the origin."""
    name: str
    png: bytes
    origin: Point
    degrees: float
    first: Point
    second: Point
    distance: float

    def __post_init__(self):
        """Validate uploaded pixels and the calibration before they can enter a snapshot."""
        width, height = png_size(self.png)
        if (not isinstance(self.name, str) or not self.name.strip() or len(self.name) > 255
                or any(ch in self.name for ch in "/\\") or not _finite_point(self.origin)
                or type(self.degrees) not in (float, int) or abs(self.degrees) > 360):
            raise ValueError("Invalid tracing name, board position or angle.")
        for point in (self.first, self.second):
            if not _finite_point(point) or not (0 <= point[0] <= width and 0 <= point[1] <= height):
                raise ValueError("Choose two calibration points on the image.")
        if (self.first == self.second or type(self.distance) not in (int, float)
                or not 0 < self.distance <= 1e9):
            raise ValueError("Choose two distinct points and enter a positive known distance.")
        if any(not _finite_point(point) for point in self.corners()):
            raise ValueError("The calibrated image exceeds the board coordinate range.")

    def corners(self):
        """Return the four board-space corners of the normalized PNG for camera framing."""
        width, height = struct.unpack(">II", self.png[16:24])
        return tuple(self.world_point(pt) for pt in ((0, 0), (0, height), (width, 0), (width, height)))

    @property
    def meters_per_pixel(self):
        return self.distance / math.dist(self.first, self.second)

    def world_point(self, point):
        """Map source pixels to board meters about the upper-left corner."""
        angle, scale = math.radians(self.degrees), self.meters_per_pixel
        x, y = point
        return (self.origin[0] + scale * (math.cos(angle) * x + math.sin(angle) * y),
                self.origin[1] + scale * (math.sin(angle) * x - math.cos(angle) * y))

    def encode(self):
        """Include the normalized raster and calibration; only the source basename travels."""
        return dict(name=self.name, png=base64.b64encode(self.png).decode("ascii"),
                    origin=self.origin, degrees=self.degrees, first=self.first, second=self.second,
                    distance=self.distance)

    @classmethod
    def decode(cls, record):
        """Reconstruct a self-contained raster without resolving any filesystem path."""
        if not isinstance(record, dict) or not isinstance(record.get("png"), str):
            raise ValueError("Invalid tracing record.")
        return cls(record["name"], base64.b64decode(record["png"], validate=True),
                   tuple(record["origin"]), record["degrees"], tuple(record["first"]),
                   tuple(record["second"]), record["distance"])
