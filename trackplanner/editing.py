"""Portable commands for sectional track in Cartesian meters and counterclockwise degrees."""

from collections import Counter
from dataclasses import asdict, dataclass, replace
from decimal import Decimal
import json
import math
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from . import annotations, board, elevation, references
from .catalog import load_catalog
from .flex import Flex
from .importer import MAX_BYTES, MAX_METERS
from .model import Endpoint, Joint, Layout, Part


class EditFailure(ValueError):
    """An edit or export could not be applied. The current snapshot remains usable."""


GAP_LIMIT_M = 1e-7
HEADING_LIMIT_DEG = 1e-6


@dataclass(frozen=True)
class JointLimits:
    """Maximum discrepancies accepted at serialization. Editor snap precision is independent."""
    gap_m: float = GAP_LIMIT_M
    heading_deg: float = HEADING_LIMIT_DEG

    def __post_init__(self):
        if not math.isfinite(self.gap_m) or self.gap_m < 0 or not 0 <= self.heading_deg <= 180:
            raise ValueError("Choose a finite nonnegative gap and a heading between 0 and 180 degrees.")


class JointAlignmentError(EditFailure):
    """First recorded joint outside an alignment limit, with both unrounded measurements."""

    def __init__(self, joint: Joint, gap_m: float, heading_deg: float, limits=JointLimits()):
        self.joint = joint
        self.gap_m = gap_m
        self.heading_deg = heading_deg
        problems = []
        if gap_m > limits.gap_m:
            gap = self._above_limit(gap_m, limits.gap_m, scale=1000)
            problems.append(f"gap {gap} mm")
        if heading_deg > limits.heading_deg:
            angle = self._above_limit(heading_deg, limits.heading_deg)
            problems.append(f"heading error {angle}°")
        a, b = joint.a, joint.b
        super().__init__(f"Joint A {a.part_id}[{a.index}] ↔ B {b.part_id}[{b.index}]"
                         f" — {', '.join(problems)}. Disconnect and reconnect these ends.")

    @staticmethod
    def _above_limit(value, limit, scale=1):
        """Use compact readings unless rounding would conceal the failed comparison."""
        compact = f"{value * scale:.10g}"
        if Decimal(compact) > Decimal(str(limit)) * scale:
            return compact
        return str(Decimal(str(value)) * scale)


def empty_layout(library="n-atlas-c80"):
    """Start a one-meter board with a catalog identity for empty version 3 exchange."""
    return Layout(((-0.5, -0.3), (0.5, -0.3), (0.5, 0.3), (-0.5, 0.3)), (), (), (library,))


def quantities(plan):
    """Count placed tracks by full definition ID across the plan's libraries."""
    return Counter(p.definition_id for p in plan.parts if p.flex is None)


def _alignment_delta(parts, a, b):
    """Return the rigid rotation needed to oppose two catalog endpoint tangents."""
    return math.remainder(
        parts[b.part_id].headings[b.index] + 180 - parts[a.part_id].headings[a.index], 360
    )


def _validate_joints(plan, limits):
    """Inspect recorded joints in file order, immediately before encoding a snapshot."""
    parts = {p.id: p for p in plan.parts}
    for joint in plan.joints:
        a, b = joint.a, joint.b
        gap = math.dist(a.point, b.point)
        heading = abs(_alignment_delta(parts, a, b))
        if gap > limits.gap_m or heading > limits.heading_deg:
            raise JointAlignmentError(joint, gap, heading, limits)
        if a.part_id == b.part_id:
            raise EditFailure(f"Disconnect the joint between connectors on the same part {a.part_id}.")


def serialize(plan, *, flat=False, limits=JointLimits()):
    """Encode each stable part and joint once. Reject gaps before saving an editable plan."""
    _validate_joints(plan, limits)
    record = dict(
        version=3,
        boundary=plan.boundary,
        libraries=plan.libraries,
        parts=[[p.id, p.definition_id, *p.center, p.degrees] for p in plan.parts],
        connections=[[j.a.part_id, j.a.index, j.b.part_id, j.b.index] for j in plan.joints],
    )
    shapes = [[p.id, p.flex.kind, p.flex.values] for p in plan.parts if p.flex]
    extended = bool(plan.labels or plan.pins or plan.tracing or plan.locked)
    if plan.trains and flat:
        raise EditFailure("Train profiles require a native .trackplan file.")
    if extended and flat:
        raise EditFailure("Labels, pinned measurements, tracing images and track locks require a native .trackplan file.")
    if plan.references is not None and flat:
        raise EditFailure("Room and wiring references require a native .trackplan file.")
    if plan.trains or extended or plan.openings or shapes or plan.references is not None:
        if flat:
            raise EditFailure("Board openings and flex track require a native .trackplan file.")
        record = dict(nativeVersion=2, layout=record, profiles=elevation.encode(plan),
                      openings=plan.openings, flex=shapes)
        if plan.references is not None:
            record.update(nativeVersion=3, references=references.encode(plan.references))
        if extended:
            record.update(nativeVersion=4, labels=[[*label.anchor, label.text] for label in plan.labels],
                          pins=[[pin.kind, pin.legs] for pin in plan.pins],
                          tracing=plan.tracing.encode() if plan.tracing else None,
                          locked=sorted(plan.locked))
        if plan.trains:
            record.update(nativeVersion=5, trains=[asdict(train) for train in plan.trains])
    elif plan.profiles and not flat:
        record = dict(nativeVersion=1, layout=record, profiles=elevation.encode(plan))
    raw = (json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n").encode()
    if len(raw) > MAX_BYTES:
        raise EditFailure("The exported plan exceeds the 8 MiB import limit.")
    return raw


def write_atomic(path: Path, raw: bytes):
    """Flush a sibling temporary file, then replace the destination in one filesystem operation."""
    tmp = None
    try:
        with NamedTemporaryFile(dir=path.parent, suffix=".tmp", delete=False) as out:
            tmp = Path(out.name)
            out.write(raw)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def _point(pt):
    if len(pt) != 2 or any(not math.isfinite(v) or abs(v) > MAX_METERS for v in pt):
        raise EditFailure("Enter two finite coordinates within the supported meter range.")
    return tuple(pt)


def _rotate(pt, degrees):
    theta = math.radians(degrees % 360)
    c, s = math.cos(theta), math.sin(theta)
    x, y = pt
    return x * c - y * s, x * s + y * c


@dataclass(frozen=True)
class TrackGroup:
    """Detached selection retaining source poses and only self-contained references."""
    parts: tuple[Part, ...]
    joints: tuple[Joint, ...]
    profiles: tuple[elevation.Profile, ...]
    external_joints: tuple[Joint, ...]
    omitted_profiles: tuple[str, ...]


@dataclass(frozen=True)
class Selection:
    """Transient selection, with the primary track first and an optional explicit connector."""
    keys: tuple[int, ...] = ()
    connector: int | None = None
    filter_catalog: bool = False


class Editor:
    """Hold immutable snapshots. One completed command adds at most one undo step."""

    def __init__(self, plan, *, saved=True):
        self._history = [(plan, Selection())]
        self._inspection_selection = None
        self._index = 0
        self.saved = plan if saved else None
        self.pristine = None  # The untouched first-launch board has no library revision.
        self.definitions = {
            key: value for library in load_catalog().values() for key, value in library.items()
        }

    @property
    def plan(self):
        return self._history[self._index][0]

    @property
    def selection(self):
        return self._inspection_selection or self._history[self._index][1]

    def inspect_selection(self, keys, connector=None):
        """Locate an inspection result while retaining the selection saved in every undo step."""
        self._inspection_selection = Selection(tuple(keys), connector, True)

    def select(self, keys, connector=None, *, record=True, filter_catalog=True):
        """Record a deliberate selection, or fold an automatic selection into its edit."""
        keys = tuple(dict.fromkeys(keys))
        selection = Selection(keys, connector, filter_catalog) if keys else Selection()
        self._inspection_selection = None
        if selection == self.selection:
            return
        state = self.plan, selection
        if record:
            self._history[self._index + 1:] = [state]
            self._index += 1
        else:
            self._history[self._index] = state

    @property
    def dirty(self):
        return self.plan != self.saved and (self.saved is not None or self.plan is not self.pristine)

    @property
    def can_undo(self):
        return self._index > 0

    @property
    def can_redo(self):
        return self._index + 1 < len(self._history)

    def mark_saved(self):
        self.saved = self.plan

    def undo(self):
        if self.can_undo:
            self._inspection_selection = None
            self._index -= 1

    def redo(self):
        if self.can_redo:
            self._inspection_selection = None
            self._index += 1

    def _commit(self, plan):
        """Drop redo states only after a validated change succeeds."""
        if plan != self.plan:
            if self.plan.locked:
                installed = {p.id: p for p in plan.parts}
                if any(installed.get(p.id) != p for p in self.plan.parts if p.id in self.plan.locked):
                    raise EditFailure("Unlock the affected track before moving, reshaping or deleting it.")
            try:
                elevation.validate(plan)
                annotations.validate(plan)
            except ValueError as exc:
                raise EditFailure(str(exc)) from exc
            self._history[self._index + 1 :] = [(plan, self.selection)]
            self._inspection_selection = None
            self._index += 1

    def select_strand(self):
        """Follow joined through routes in both directions, stopping before each turnout.

        A diamond continues along the indexed rail path entered. A visited route
        closes a loop without crossing over to the other rails or walking forever.
        """
        if not self.selection.keys:
            raise EditFailure("Select a track section first.")
        first = self.part(self.selection.keys[0])
        entry = self.selection.connector
        start = next((r for r in first.paths if entry in (r.start, r.end)), first.paths[0])
        parts = {p.id: p for p in self.plan.parts}
        joints = elevation.joint_map(self.plan)
        pending = [(first.id, start)]
        visited, selected = set(), {first.id: None}
        while pending:
            key, route = pending.pop()
            part = parts[key]
            identity = (key, route.start, route.end)
            if identity in visited or self.definitions[part.definition_id].category == "Turnouts":
                continue
            visited.add(identity)
            selected[key] = None
            for index in (route.start, route.end):
                neighbor = joints.get((key, part.connectors[index]))
                if neighbor:
                    other = parts[neighbor[0]]
                    pending.extend((other.id, r) for r in other.paths
                                   if neighbor[1] in (other.connectors[r.start], other.connectors[r.end]))
        self.select(selected, entry, filter_catalog=self.selection.filter_catalog)

    def toggle_lock(self):
        """Unlock a fully locked selection, or protect all members of a mixed selection."""
        keys = set(self.selection.keys)
        locked = self.plan.locked
        self._commit(replace(self.plan, locked=locked - keys if keys <= locked else locked | keys))

    def delete_selection(self):
        """Remove selected pieces and incident joints together, protecting dependent records."""
        keys = set(self.selection.keys)
        if not keys:
            return
        if keys & annotations.referenced_parts(self.plan):
            raise EditFailure("Remove the label or pinned measurement on the selected track before deleting it.")
        if self.plan.references and keys.intersection(self.plan.references.sections):
            raise EditFailure("The selected track belongs to the wiring reference collection.")
        if any(k in keys for profile in self.plan.profiles for k, _, _ in profile.legs):
            raise EditFailure("Remove the elevation profile on the selected track before deleting it.")
        parts = tuple(p for p in self.plan.parts if p.id not in keys)
        joints = tuple(j for j in self.plan.joints if j.a.part_id not in keys and j.b.part_id not in keys)
        self._commit(replace(self.plan, parts=parts, joints=joints))
        self.select((), record=False)

    def set_annotations(self, labels, pins):
        """Commit the current draft of connector labels and route measurements as one edit."""
        self._commit(replace(self.plan, labels=tuple(labels), pins=tuple(pins)))

    def set_tracing(self, image):
        """Install or remove an already calibrated, embedded raster in one edit."""
        self._commit(replace(self.plan, tracing=image))

    def set_profiles(self, profiles):
        """Commit all route and support changes together after checking the joined elevations."""
        self._commit(replace(self.plan, profiles=tuple(profiles)))

    def part(self, key):
        for part in self.plan.parts:
            if part.id == key:
                return part
        raise EditFailure("Select an existing part.")

    def place(self, definition, center, angle=0):
        """Place a catalog part with an ID unique in the current plan and return its ID."""
        plan, part = self._with_part(definition, center, angle)
        self._commit(plan)
        return part.id

    def place_flex(self, definition, center, angle, flex):
        """Place a shaped section using the selected catalog system for gauge and compatibility."""
        plan, part = self._with_part(definition, center, angle, flex)
        self._commit(plan)
        return part.id

    def edit_flex(self, key, flex):
        """Reshape an instance, preserving indexed joints only if their connected ends stay put."""
        old = self.part(key)
        if old.flex is None:
            raise EditFailure("Select a flex section.")
        try:
            new = Part.place(key, old.definition_id, old.center, old.degrees,
                             self.definitions[old.definition_id], flex)
        except ValueError as exc:
            raise EditFailure(str(exc)) from exc
        for part_id,i in self.occupied():
            if key == part_id and (new.connectors[i] != old.connectors[i] or
                    abs(math.remainder(new.headings[i]-old.headings[i],360)) > HEADING_LIMIT_DEG):
                raise EditFailure("Disconnect the moving flex end before changing its shape.")
        self._commit(replace(self.plan, parts=tuple(new if p.id == key else p for p in self.plan.parts)))
        return key

    def _with_part(self, definition, center, angle, flex=None):
        """Build a placement snapshot so attachment can commit the part and joint together."""
        if definition not in self.definitions or not math.isfinite(angle):
            raise EditFailure("Choose a packaged definition and a finite rotation.")
        key = max((p.id for p in self.plan.parts), default=0) + 1
        try:
            part = Part.place(key, definition, _point(center), angle, self.definitions[definition], flex)
        except ValueError as exc:
            raise EditFailure(str(exc)) from exc
        # On a new, unsaved empty board the first placement determines the exchange scale.
        prior = self.plan.libraries if self.plan.parts or self.saved is not None else ()
        libraries = tuple(dict.fromkeys((*prior, definition.split(".")[0])))
        return replace(self.plan, parts=(*self.plan.parts, part), libraries=libraries), part

    def copy_group(self, keys):
        """Capture selected instances and count references that leave the selection."""
        keys = set(keys)
        parts = tuple(p for p in self.plan.parts if p.id in keys)
        if not parts or len(parts) != len(keys):
            raise EditFailure("Select one or more existing track sections.")
        joints = []
        external = []
        for joint in self.plan.joints:
            inside = (joint.a.part_id in keys, joint.b.part_id in keys)
            if all(inside):
                joints.append(joint)
            elif any(inside):
                external.append(joint)
        profiles, omitted = [], []
        for profile in self.plan.profiles:
            route = {leg[0] for leg in profile.legs}
            if route <= keys:
                profiles.append(profile)
            elif route & keys:
                omitted.append(profile.name)
        return TrackGroup(parts, tuple(joints), tuple(profiles), tuple(external), tuple(omitted))

    def paste_group(self, group, offset):
        """Translate a detached group, remap indexed references and commit one snapshot."""
        dx, dy = _point(offset)
        last = max(p.id for p in (*self.plan.parts, *group.parts))
        copies = {}
        for key, p in enumerate(group.parts, last + 1):
            center = _point((p.center[0] + dx, p.center[1] + dy))
            copies[p.id] = Part.place(key, p.definition_id, center, p.degrees,
                                      self.definitions[p.definition_id], p.flex)

        def end(ref):
            part = copies[ref.part_id]
            return Endpoint(part.id, ref.index, part.connectors[ref.index])

        joints = tuple(Joint(end(j.a), end(j.b)) for j in group.joints)
        profiles = list(self.plan.profiles)
        names = {p.name for p in profiles}
        for profile in group.profiles:
            name, suffix = profile.name, 2
            while name in names:
                name = f"{profile.name} ({suffix})"
                suffix += 1
            names.add(name)
            legs = tuple((copies[key].id, a, b) for key, a, b in profile.legs)
            profiles.append(replace(profile, name=name, legs=legs))
        prior = self.plan.libraries if self.plan.parts or self.saved is not None else ()
        libs = tuple(dict.fromkeys((*prior, *(p.definition_id.split(".")[0] for p in group.parts))))
        self._commit(replace(self.plan, parts=(*self.plan.parts, *copies.values()),
                             joints=(*self.plan.joints, *joints), libraries=libs, profiles=tuple(profiles)))
        return next(iter(copies.values())).id

    def drop_targets(self, definition, point, radius, index=0):
        """Rank compatible open connectors within the pointer's hit radius.

        Resolve equal distances by stable part ID and indexed connector, independent of draw order.
        """
        used = self.occupied()
        source = self.definitions[definition]
        matches = ((math.dist(point, pos), p.id, i) for p in self.plan.parts
                   for i, pos in enumerate(p.connectors) if (p.id, i) not in used
                   and source.mates(index, self.definitions[p.definition_id], i))
        return [(key,i) for distance,key,i in sorted(item for item in matches if item[0] <= radius)]

    def set_boundary(self, vertices):
        """Replace the board with an ordered simple polygon as a single undoable action."""
        self.set_board(vertices, self.plan.openings)

    def set_board(self, vertices, openings):
        """Commit the entire board only after validating every contour together."""
        outer = tuple(tuple(p) for p in vertices)
        holes = tuple(tuple(tuple(p) for p in ring) for ring in openings)
        try:
            board.validate(outer, holes)
        except ValueError as exc:
            raise EditFailure(str(exc)) from exc
        self._commit(replace(self.plan, boundary=outer, openings=holes))

    def draft(self):
        """Start an independent command history with the same first-placement library semantics."""
        return Editor(self.plan, saved=self.saved is not None)

    def apply_proposal(self, original, proposal):
        """Publish a validated preview only while the layout still matches its source snapshot."""
        if original is not self.plan:
            raise EditFailure("The layout changed. Create a new preview.")
        self._commit(proposal)

    def _component(self, key):
        """Follow saved endpoint identities to find the rigid group containing key."""
        neighbors = {}
        for joint in self.plan.joints:
            a, b = joint.a.part_id, joint.b.part_id
            neighbors.setdefault(a, []).append(b)
            neighbors.setdefault(b, []).append(a)
        group, todo = {key}, [key]
        while todo:
            for other in neighbors.get(todo.pop(), ()):
                if other not in group:
                    group.add(other)
                    todo.append(other)
        return group

    def _rigid(self, group, pivot, dest, delta):
        """Rotate about pivot, then move pivot to dest. Rebuild saved endpoints from new parts."""
        moved = {}
        for p in self.plan.parts:
            if p.id in group:
                dx, dy = _rotate((p.center[0] - pivot[0], p.center[1] - pivot[1]), delta)
                center = _point((dest[0] + dx, dest[1] + dy))
                angle = (p.degrees % 360 + delta) % 360 if delta else p.degrees
                p = Part.place(
                    p.id, p.definition_id, center, angle, self.definitions[p.definition_id], p.flex
                )
            moved[p.id] = p

        def endpoint(end):
            return replace(end, point=moved[end.part_id].connectors[end.index])

        joints = tuple(Joint(endpoint(j.a), endpoint(j.b)) for j in self.plan.joints)
        return replace(self.plan, parts=tuple(moved.values()), joints=joints)

    def transform(self, key, center, angle):
        """Set one part's absolute pose, applying the same rigid motion to its connected group."""
        p = self.part(key)
        center = _point(center)
        if not math.isfinite(angle):
            raise EditFailure("Enter a finite rotation in degrees.")
        if center != p.center or angle != p.degrees:
            self._commit(
                self._rigid(
                    self._component(key), p.center, center, (angle % 360) - (p.degrees % 360)
                )
            )

    def _end(self, ref):
        p = self.part(ref[0])
        i = ref[1]
        if type(i) is not int or not 0 <= i < len(p.connectors):
            raise EditFailure(f"Part {p.id} has no connector {i}.")
        return Endpoint(p.id, i, p.connectors[i])

    def occupied(self):
        """Return the stable (part ID, connector index) pairs used by saved joints."""
        used = {(end.part_id, end.point) for j in self.plan.joints for end in (j.a, j.b)}
        # A curved point has two v3 route-start indices at the same physical throat.
        return {(p.id, i) for p in self.plan.parts for i, point in enumerate(p.connectors)
                if (p.id, point) in used}

    def join_targets(self, moving):
        """List free, compatible placed endpoints; a rigid group can only close an aligned loop."""
        a = self._end(moving)
        used = self.occupied()
        if moving in used:
            return
        parts = {p.id: p for p in self.plan.parts}
        source = self.definitions[parts[a.part_id].definition_id]
        group = self._component(a.part_id)
        for part in parts.values():
            if part.id == a.part_id:
                continue
            for index, point in enumerate(part.connectors):
                b = Endpoint(part.id, index, point)
                if (part.id, index) in used or not source.mates(a.index, self.definitions[part.definition_id], index):
                    continue
                if part.id in group and (math.dist(a.point, point) > GAP_LIMIT_M or
                                         abs(_alignment_delta(parts, a, b)) > HEADING_LIMIT_DEG):
                    continue
                yield part, index

    def attachment_pose(self, definition, index, fixed):
        """Resolve the final snap pose without changing the plan or history."""
        target = self._end(fixed)
        base = self.part(target.part_id)
        track = self.definitions.get(definition)
        if fixed in self.occupied():
            raise EditFailure("That connector already has a joint. Disconnect it first.")
        if not track or type(index) is not int or not 0 <= index < len(track.connectors):
            raise EditFailure("Select a connector on the new track.")
        if not track.mates(index, self.definitions[base.definition_id], target.index):
            raise EditFailure("Choose track with compatible scale, gauge, rail count, power system and mating connectors.")
        angle = (base.headings[target.index] + 180 - track.headings[index]) % 360
        dx, dy = _rotate(track.connectors[index], angle)
        return (target.point[0]-dx, target.point[1]-dy), angle

    def attach(self, definition, index, fixed):
        """Place one new track against a free endpoint and record the indexed joint in one undo step."""
        center, angle = self.attachment_pose(definition, index, fixed)
        target = self._end(fixed)
        plan, part = self._with_part(definition, center, angle)
        end = Endpoint(part.id, index, part.connectors[index])
        if math.dist(end.point, target.point) > GAP_LIMIT_M:
            raise EditFailure("Cannot align these endpoints at this coordinate precision.")
        self._commit(replace(plan, joints=(*plan.joints, Joint(end, target))))
        return part.id

    def connect(self, moving, fixed):
        """Snap free endpoints with opposing tangents. A cycle may close only if already aligned."""
        a, b = self._end(moving), self._end(fixed)
        if a.part_id == b.part_id:
            raise EditFailure("Select endpoints on two different parts.")
        source = self.definitions[self.part(a.part_id).definition_id]
        if not source.mates(a.index, self.definitions[self.part(b.part_id).definition_id], b.index):
            raise EditFailure("Choose track with compatible scale, gauge, rail count, power system and connector profile.")
        occupied = self.occupied()
        if moving in occupied or fixed in occupied:
            raise EditFailure("That connector already has a joint. Disconnect it first.")

        delta = _alignment_delta({p.id: p for p in self.plan.parts}, a, b)
        group = self._component(a.part_id)
        plan = self.plan
        if b.part_id in group:
            if math.dist(a.point, b.point) > GAP_LIMIT_M or abs(delta) > HEADING_LIMIT_DEG:
                raise EditFailure("Free endpoints in this group do not already align.")
        else:
            plan = self._rigid(group, a.point, b.point, delta)
            placed = next(p for p in plan.parts if p.id == a.part_id)
            a = replace(a, point=placed.connectors[a.index])
        if math.dist(a.point, b.point) > GAP_LIMIT_M:
            raise EditFailure("Cannot align these endpoints at this coordinate precision.")
        self._commit(replace(plan, joints=(*plan.joints, Joint(a, b))))

    def join_aligned(self, first, second):
        """Record a joint between already aligned free ends without moving either group."""
        a, b = self._end(first), self._end(second)
        parts = {p.id:p for p in self.plan.parts}
        if (a.part_id == b.part_id or first in self.occupied() or second in self.occupied()
                or not self.definitions[parts[a.part_id].definition_id].mates(
                    a.index, self.definitions[parts[b.part_id].definition_id], b.index)
                or math.dist(a.point,b.point) > GAP_LIMIT_M
                or abs(_alignment_delta(parts,a,b)) > HEADING_LIMIT_DEG):
            raise EditFailure("The selected free ends must be compatible and precisely aligned.")
        self._commit(replace(self.plan, joints=(*self.plan.joints,Joint(a,b))))

    def helix(self, definition, start, radius, turns, start_z, rise, thickness, envelope):
        """Build four quarter-circle flex sections per pass, joining successive indexed ends."""
        if type(turns) is not int or not 2 <= turns <= 12 or not math.isfinite(rise) or not rise:
            raise EditFailure("Choose 2–12 turns and a nonzero rise per revolution.")
        if definition not in self.definitions:
            raise EditFailure("Choose a track system.")
        draft = self.draft()
        profiles = list(self.plan.profiles)
        previous = None
        run = math.tau*radius
        for i in range(turns):
            legs = []
            for j,(dx,dy) in enumerate(((0,0),(1,1),(0,2),(-1,1))):
                point = start[0]+radius*dx, start[1]+radius*dy
                key = draft.place_flex(definition, point, 90*j, Flex("arc",(radius,90)))
                if previous is not None:
                    draft.join_aligned((previous,1),(key,0))
                legs.append((key,0,1))
                previous = key
            upper = i > 0 if rise > 0 else i < turns-1
            deck = elevation.Structure("Bridge",0,run,self.definitions[definition].system.width_m,
                                       thickness=thickness,envelope=envelope)
            profiles.append(elevation.Profile(f"Helix {legs[0][0]} · turn {i+1}", tuple(legs),
                            start_z+i*rise,start_z+(i+1)*rise,(deck,) if upper else ()))
        self._commit(replace(draft.plan,profiles=tuple(profiles)))
        return previous

    def disconnect(self, ref):
        """Release precisely the joint incident to the selected endpoint, retaining all poses."""
        end = self._end(ref)
        joints = tuple(j for j in self.plan.joints if not any(
            e.part_id == end.part_id and e.point == end.point for e in (j.a, j.b)))
        if joints == self.plan.joints:
            raise EditFailure("The selected connector has no joint.")
        self._commit(replace(self.plan, joints=joints))
