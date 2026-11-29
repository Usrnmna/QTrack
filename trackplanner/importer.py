"""Bounded, read-only version 3 import. No desktop dependencies."""
from dataclasses import replace
import json
import math
from pathlib import Path

from .trains import decode_roster
from . import annotations, board, elevation, references
from .catalog import load_catalog
from .flex import Flex
from .model import Endpoint, Joint, Layout, Part

MAX_BYTES = 8 * 1024 * 1024
MAX_METERS = 1_000_000_000  # Keep world extents in a usable double-precision range.


class ImportFailure(ValueError):
    """A file, field or catalog reference the viewer cannot open."""


def _invalid_constant(token):
    """Reject the non-JSON NaN and infinity tokens that Python accepts by default."""
    raise ValueError(f"{token} is not a JSON number.")


def _array(value, field, length=None):
    if not isinstance(value, list) or (length is not None and len(value) != length):
        size = "" if length is None else f" of length {length}"
        raise ImportFailure(f"{field}: expected an array{size}.")
    return value


def _number(value, field, limit=None):
    """Check type and range before conversion, including large JSON integers."""
    if type(value) not in (int, float):
        raise ImportFailure(f"{field}: expected a finite number.")
    try:
        number = float(value)
    except OverflowError as exc:
        raise ImportFailure(f"{field}: number is too large.") from exc
    if not math.isfinite(number):
        raise ImportFailure(f"{field}: expected a finite number.")
    if limit is not None and abs(number) > limit:
        raise ImportFailure(f"{field}: coordinate exceeds {limit:,} meters.")
    return number


def _point(value, field):
    x, y = _array(value, field, 2)
    return _number(x, field, MAX_METERS), _number(y, field, MAX_METERS)


def _joints(records, parts, definitions):
    """Resolve both ends after placing every part. Each connector can occur once."""
    used = set()

    def endpoint(part_id, index, field):
        if type(part_id) is not int or part_id not in parts:
            raise ImportFailure(f"{field}: unknown part {part_id!r}.")
        points = parts[part_id].connectors
        if type(index) is not int or not 0 <= index < len(points):
            raise ImportFailure(f"{field}: part {part_id} has no connector {index!r}.")
        node = (part_id, points[index])
        if node in used:
            raise ImportFailure(f"{field}: part {part_id} connector {index} already joined.")
        used.add(node)
        return Endpoint(part_id, index, points[index])

    result = []
    for i, record in enumerate(records):
        field = f"connections[{i}]"
        a, ai, b, bi = _array(record, field, 4)
        joint = Joint(endpoint(a, ai, field), endpoint(b, bi, field))
        if not definitions[parts[a].definition_id].system.compatible(definitions[parts[b].definition_id].system):
            raise ImportFailure(f"{field}: incompatible track scale, gauge, rail count, power system or connector profile.")
        result.append(joint)
    return tuple(result)


def open_plan(path: Path) -> Layout:
    """Read a local export without modifying it and return a fully resolved layout.

    Raise ImportFailure before exposing any partial model. Read at most one byte
    past the limit so growing files cannot bypass the size check.
    """
    return parse_plan(read_export(path))


def read_export(path: Path) -> bytes:
    """Read one bounded snapshot for validation and, on import, storage."""
    try:
        with path.open("rb") as source:
            return source.read(MAX_BYTES + 1)
    except OSError as exc:
        raise ImportFailure(f"Cannot read {path.name}: {exc.strerror}.") from exc


def parse_plan(raw: bytes) -> Layout:
    """Resolve one UTF-8 snapshot completely before it can be displayed or stored."""
    if len(raw) > MAX_BYTES:
        raise ImportFailure("Plan exceeds the 8 MiB file size limit.")
    try:
        data = json.loads(raw.decode("utf-8"), parse_constant=_invalid_constant)
    except UnicodeDecodeError as exc:
        raise ImportFailure(f"Invalid UTF-8 at byte {exc.start}.") from exc
    except (ValueError, RecursionError) as exc:
        raise ImportFailure(f"Invalid JSON: {exc}") from exc

    if not isinstance(data, dict):
        raise ImportFailure("Expected a JSON object containing a version 3 plan.")
    native = "nativeVersion" in data
    openings = ()
    shapes = {}
    reference_data = None
    extended = None
    if native:
        if (type(data["nativeVersion"]) is not int or data["nativeVersion"] not in (1, 2, 3, 4, 5)
                or not isinstance(data.get("layout"), dict) or "profiles" not in data):
            raise ImportFailure("Unsupported or incomplete native elevation plan.")
        if data["nativeVersion"] >= 4:
            extended = data
        if data["nativeVersion"] == 3 or (extended and "references" in data):
            reference_data = data.get("references")
            if not isinstance(reference_data, dict):
                raise ImportFailure("Missing native reference collection.")
        if data["nativeVersion"] >= 2:
            for row in _array(data.get("flex"), "flex"):
                key, kind, values = _array(row, "flex section", 3)
                if type(key) is not int or key in shapes or not isinstance(kind, str):
                    raise ImportFailure("Invalid or duplicate flex identity.")
                try:
                    shapes[key] = Flex(kind, tuple(_array(values, "flex dimensions")))
                except (TypeError, ValueError, OverflowError) as exc:
                    raise ImportFailure(str(exc)) from exc
            openings = tuple(tuple(_point(pt, "opening") for pt in _array(ring, "opening"))
                             for ring in _array(data.get("openings"), "openings"))
        records = data["profiles"]
        data = data["layout"]
    version = data.get("version")
    if type(version) is not int or version != 3:
        raise ImportFailure(f"Unsupported version {version!r}. Open a version 3 export.")

    boundary = tuple(_point(pt, f"boundary[{i}]") for i, pt in
                     enumerate(_array(data.get("boundary"), "boundary")))
    if len(set(boundary)) < 3:
        raise ImportFailure("boundary: expected at least three distinct vertices.")

    try:
        catalog = load_catalog()
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise ImportFailure(f"Cannot load the packaged catalog: {exc}") from exc
    definitions = {}
    for library in _array(data.get("libraries"), "libraries"):
        if not isinstance(library, str) or library not in catalog:
            raise ImportFailure(f"No local catalog for library {library!r}.")
        definitions.update(catalog[library])

    parts = {}
    for i, record in enumerate(_array(data.get("parts"), "parts")):
        field = f"parts[{i}]"
        key, definition, x, y, angle = _array(record, field, 5)
        if type(key) is not int:
            raise ImportFailure(f"{field}: expected an integer part ID.")
        if key in parts:
            raise ImportFailure(f"{field}: duplicate part ID {key}.")
        if not isinstance(definition, str) or definition not in definitions:
            raise ImportFailure(f"{field}: no definition {definition!r} in declared local libraries.")
        try:
            parts[key] = Part.place(key, definition, _point([x, y], field),
                                    _number(angle, field), definitions[definition], shapes.pop(key, None))
        except (ValueError, OverflowError) as exc:
            raise ImportFailure(f"{field}: {exc}") from exc
    if shapes:
        raise ImportFailure("A flex section references a missing part.")
    joints = _joints(_array(data.get("connections"), "connections"), parts, definitions)
    plan = Layout(boundary, tuple(parts.values()), joints, tuple(data["libraries"]))
    if native:
        try:
            if openings:
                board.validate(boundary, openings)
            plan = replace(plan, profiles=elevation.decode(records), openings=openings)
            if reference_data is not None:
                plan = replace(plan, references=references.decode(reference_data, plan, definitions))
            if extended is not None:
                if extended["nativeVersion"] == 5:
                    plan = replace(plan, trains=decode_roster(extended["trains"]))
                locks = _array(extended.get("locked", []), "locked")
                if any(type(key) is not int or key not in parts for key in locks) or len(set(locks)) != len(locks):
                    raise ValueError("Invalid or duplicate locked section ID.")
                labels = []
                for row in _array(extended.get("labels", []), "labels"):
                    key, index, text = _array(row, "label", 3)
                    labels.append(annotations.Label((key, index), text))
                pins = []
                for row in _array(extended.get("pins", []), "pins"):
                    kind, legs = _array(row, "pin", 2)
                    pins.append(annotations.Pin(kind, tuple(tuple(_array(leg, "leg", 3))
                                                            for leg in _array(legs, "route"))))
                trace = extended.get("tracing")
                plan = replace(plan, labels=tuple(labels), pins=tuple(pins), locked=frozenset(locks),
                               tracing=annotations.Tracing.decode(trace) if trace is not None else None)
                annotations.validate(plan)
            elevation.validate(plan)
        except (TypeError, KeyError, ValueError, OverflowError) as exc:
            raise ImportFailure(f"Invalid native plan: {exc}") from exc
    return plan
