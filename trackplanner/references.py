"""Optional room and two-rail reference records carried by native plan snapshots."""
from collections import defaultdict
from dataclasses import asdict, dataclass, fields, replace
from math import isfinite

Terminal = tuple[int, int, str]  # instance, connector, rail looking along route 0 → 1


@dataclass(frozen=True)
class Room:
    """Room survey in world-aligned millimetres. Boxes use (west, south, east, north)."""
    walls: tuple = (-900, -900, 2400, 1700)
    cabinet: tuple = (1800, 100, 2400, 700)
    door: tuple = (-900, -900, 800)  # hinge and +X to +Y swing radius
    aisle_mm: float = 750
    shed_anchor: tuple = (555, 380)
    shed_prototype: tuple = (8000, 4800, 4000)
    scale: float = 160
    stock: tuple = (19, 64)  # thickness in plan and vertical depth
    braces: int = 2


@dataclass(frozen=True)
class ReferenceNotes:
    """Room, explicit two-rail section identities, insulated terminals and paired feeds."""
    room: Room
    sections: tuple[int, ...]
    gaps: tuple[Terminal, ...]
    feeders: tuple  # stable feeder name, section ID and connector index


def starter():
    """Generate the N workshop loop and attach a freestanding survey and wiring example."""
    from .editing import Editor, empty_layout

    ed = Editor(empty_layout())
    ed.set_boundary(((0, 0), (1.2, 0), (1.2, .8), (0, .8)))
    article = 'n-atlas-c80.C-248-30'
    first = ed.place(article, (.6 - .24765, .4))
    last = first
    for _ in range(11):
        last = ed.attach(article, 0, (last, 1))
    if (last, 1) not in ed.occupied():
        ed.join_aligned((last, 1), (first, 0))
    notes = ReferenceNotes(Room(), tuple(p.id for p in ed.plan.parts),
                           ((last, 1, 'A'), (last, 1, 'B')), (('F1', 1, 0), ('F2', 7, 0)))
    return replace(ed.plan, references=notes)


def encode(notes):
    """Store survey values, terminal identities and the two feeder leads in the native envelope."""
    return asdict(notes)


def _dimensions(values, count, *, positive=False):
    """Accept finite, usable survey dimensions while rejecting booleans and malformed rows."""
    if not isinstance(values, (list, tuple)) or len(values) != count or any(
        type(v) not in (int, float) or not isfinite(v) or abs(v) > 1e12
        or (positive and v <= 0) for v in values
    ):
        raise ValueError('Invalid reference survey dimensions.')
    return tuple(values)


def decode(data, plan, definitions):
    """Validate the saved survey and resolve wiring terminals against simple two-rail routes."""
    if not isinstance(data, dict) or set(data) != {'room', 'sections', 'gaps', 'feeders'}:
        raise ValueError('Invalid native reference fields.')
    if not isinstance(data['room'], dict) or set(data['room']) != {f.name for f in fields(Room)}:
        raise ValueError('Incomplete reference room survey.')
    if any(not isinstance(data[name], list) for name in ('sections', 'gaps', 'feeders')):
        raise ValueError('Expected arrays of reference sections, gaps and feeders.')
    room = Room(**data['room'])
    walls = _dimensions(room.walls, 4)
    cabinet = _dimensions(room.cabinet, 4)
    door = _dimensions(room.door, 3)
    for box in (walls, cabinet):
        if box[0] >= box[2] or box[1] >= box[3]:
            raise ValueError('Invalid room or obstruction bounds.')
    if door[2] <= 0 or type(room.braces) is not int or not 0 <= room.braces <= 1000:
        raise ValueError('Invalid door swing or benchwork brace count.')
    _dimensions((room.aisle_mm, room.scale), 2, positive=True)
    if room.scale < 1:
        raise ValueError('Reference scenery requires a scale denominator of at least one.')
    room = replace(room, walls=walls, cabinet=cabinet, door=door,
                   shed_anchor=_dimensions(room.shed_anchor, 2),
                   shed_prototype=_dimensions(room.shed_prototype, 3, positive=True),
                   stock=_dimensions(room.stock, 2, positive=True))
    sections = tuple(data['sections'])
    parts = {part.id: part for part in plan.parts}
    if not sections or any(type(key) is not int or key not in parts for key in sections):
        raise ValueError('A wiring section references missing track.')
    wired = set(sections)
    if len(wired) != len(sections):
        raise ValueError('Duplicate wiring section.')
    for key in sections:
        part = parts[key]
        if (definitions[part.definition_id].system.rail_count != 2
                or len(part.connectors) != 2 or len(part.paths) != 1
                or {part.paths[0].start, part.paths[0].end} != {0, 1}):
            raise ValueError('Reference wiring requires an explicit two-rail through section.')

    def valid_end(key, index):
        return type(key) is int and key in wired and type(index) is int and index in (0, 1)

    gaps = tuple(tuple(row) for row in data['gaps'])
    for key, index, rail in gaps:
        if not valid_end(key, index) or rail not in ('A', 'B'):
            raise ValueError('Invalid insulated rail terminal.')
    feeders = tuple(tuple(row) for row in data['feeders'])
    names = set()
    for name, key, index in feeders:
        if (not isinstance(name, str) or not name.strip() or len(name) > 80
                or name in names or not valid_end(key, index)):
            raise ValueError('Invalid feeder identity or terminal.')
        names.add(name)
    if len(gaps) != len(set(gaps)):
        raise ValueError('Duplicate insulated terminal.')
    return ReferenceNotes(room, sections, gaps, feeders)


@dataclass(frozen=True)
class RoomReport:
    """Calculated finish cuts, scaled scenery and the east working aisle in millimetres."""
    clearance: float | None
    required: float
    cuts: tuple
    shed_mm: tuple

    @property
    def too_narrow(self):
        return self.clearance is not None and self.clearance < self.required


def room_report(plan):
    """Calculate the east aisle and square-ended butt-joint cuts for a rectangular board."""
    room = plan.references.room
    points = tuple((1000*x, 1000*y) for x, y in plan.boundary)
    xs, ys = zip(*points)
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    cuts, clearance = (), None
    rectangle = {(x0, y0), (x0, y1), (x1, y0), (x1, y1)}
    if len(points) == 4 and set(points) == rectangle and all(
        a[0] == b[0] or a[1] == b[1] for a, b in zip(points, (*points[1:], points[0]))
    ):
        cross = y1-y0-2*room.stock[0]
        if cross > 0:
            cuts = ((2, x1-x0), (2+room.braces, cross))
        obstacle = room.cabinet
        clearance = room.walls[2]-x1
        if obstacle[0] <= room.walls[2] and obstacle[2] >= x1 and max(y0, obstacle[1]) < min(y1, obstacle[3]):
            clearance = min(clearance, max(0, obstacle[0]-x1))
    return RoomReport(clearance, room.aisle_mm, cuts, tuple(v/room.scale for v in room.shed_prototype))


@dataclass(frozen=True)
class Circuit:
    """Connected rail-terminal sets, conducting joint bridges and feeder-to-net assignments."""
    nets: tuple
    bridges: frozenset
    feeds: dict


def topology(plan):
    """Trace only declared two-rail paths. Gaps interrupt rail continuity at geometric joints.

    Rail A is on the left when travelling from connector 0 to 1. Like-index joints
    reverse local travel direction and therefore bridge A to B and B to A.
    Feeder pairs label supply points; they do not merge otherwise isolated rails.
    """
    notes = plan.references
    wired, gaps = set(notes.sections), set(notes.gaps)
    links = defaultdict(set)
    for key in wired:
        for rail in ('A', 'B'):
            a, b = (key, 0, rail), (key, 1, rail)
            links[a].add(b)
            links[b].add(a)
    bridges = set()
    for joint in plan.joints:
        a, b = joint.a, joint.b
        if a.part_id not in wired or b.part_id not in wired:
            continue
        for rail, opposite in (('A', 'B'), ('B', 'A')):
            p = (a.part_id, a.index, rail)
            q = (b.part_id, b.index, opposite if a.index == b.index else rail)
            if p not in gaps and q not in gaps:
                bridges.add(tuple(sorted((p, q))))
                links[p].add(q)
                links[q].add(p)
    membership, nets = {}, []
    for start in sorted(links):
        if start in membership:
            continue
        stack, net = [start], set()
        while stack:
            terminal = stack.pop()
            if terminal in net:
                continue
            net.add(terminal)
            stack.extend(links[terminal] - net)
        nets.append(frozenset(net))
        membership.update(dict.fromkeys(net, start))
    feeds = {name: tuple(membership[key, index, rail] for rail in ('A', 'B'))
             for name, key, index in notes.feeders}
    return Circuit(tuple(nets), frozenset(bridges), feeds)
