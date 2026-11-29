"""Bounded sectional gap search and tangent-constrained flex fallback in world metres."""

from collections import deque
from functools import lru_cache
from math import cos, dist, radians, remainder, sin

from . import board, elevation
from .editing import GAP_LIMIT_M, HEADING_LIMIT_DEG, EditFailure, _rotate
from .flex import Flex


def _routes(editor, source, target):
    """Breadth-first search up to four pieces and 20,000 distinct poses in the source system."""
    base, index = editor.part(source[0]), source[1]
    end, i = editor.part(target[0]), target[1]
    goal, heading = end.connectors[i], (end.headings[i] + 180) % 360
    options = []
    start_interface = editor.definitions[base.definition_id].interface(index)
    finish_interface = editor.definitions[end.definition_id].interface(i)
    library = base.definition_id.split(".")[0]
    for key, d in sorted(
        editor.definitions.items(), key=lambda item: (item[0] != base.definition_id, item[0])
    ):
        if (
            (key.split(".")[0] != library and not any(
                start_interface.compatible(interface) for interface in d.interfaces))
            or d.shape not in ("straight", "curve")
            or d.category == "Accessory tracks"
        ):
            continue
        for entry in range(2) if d.shape == "curve" or d.interfaces else (0,):
            exit_i = 1 - entry
            delta = (
                d.connectors[exit_i][0] - d.connectors[entry][0],
                d.connectors[exit_i][1] - d.connectors[entry][1],
            )
            step = _rotate(delta, 180 - d.headings[entry])
            turn = (d.headings[exit_i] + 180 - d.headings[entry]) % 360
            options.append((d.interface(entry), key, entry, step, turn, d.interface(exit_i)))

    @lru_cache(maxsize=None)
    def mates(interface):
        """Cache choices per physical interface across thousands of bounded search poses."""
        return [row[1:] for row in options if interface.compatible(row[0])]

    queue = deque([(base.connectors[index], base.headings[index], start_interface, ())])
    visited = set()
    while queue:
        pt, angle, interface, route = queue.popleft()
        if (
            dist(pt, goal) <= GAP_LIMIT_M
            and abs(remainder(angle - heading, 360)) <= HEADING_LIMIT_DEG
            and interface.compatible(finish_interface)
        ):
            yield route
        if len(route) == 4 or len(visited) >= 20000:
            continue
        for key, entry, step, turn, next_interface in mates(interface):
            dx, dy = _rotate(step, angle)
            point = pt[0] + dx, pt[1] + dy
            direction = (angle + turn) % 360
            signature = round(point[0], 9), round(point[1], 9), round(direction, 7) % 360, next_interface
            if signature not in visited and len(visited) < 20000:
                visited.add(signature)
                queue.append((point, direction, next_interface, (*route, (key, entry))))


def _inside_bed(point, polygon):
    """Strict interior test in metres, excluding shared end faces and their vertices."""
    if not board.inside(point, polygon):
        return False
    for a, b in board.edges(polygon):
        if abs(board.turn(a, b, point)) <= 1e-9 * dist(a, b) and all(
            min(a[i], b[i]) - 1e-9 <= point[i] <= max(a[i], b[i]) + 1e-9 for i in (0, 1)
        ):
            return False
    return True


def _overlapping_beds(first, second):
    """Test proper edge crossings and strict containment including aligned rectangular strips."""

    def straddles(a, b, c, d):
        tol = 1e-9 * dist(a, b)
        v, w = sorted((board.turn(a, b, c), board.turn(a, b, d)))
        return v < -tol and tol < w

    for a, b in board.edges(first):
        for c, d in board.edges(second):
            if straddles(a, b, c, d) and straddles(c, d, a, b):
                return True
    for bed, polygon in ((first, second), (second, first)):
        for a, b in board.edges(bed):
            midpoint = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
            if _inside_bed(a, polygon) or _inside_bed(midpoint, polygon):
                return True
        # Identical beds (including reversed vertex order) share all their edges.
        # The midpoint of the first cross-section's two sides lies on the centerline.
        middle = len(bed) // 4
        a, b = bed[middle], bed[-1 - middle]
        if _inside_bed(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), polygon):
            return True
    return set(first) == set(second)


def _clear(plan, new_ids):
    """Check only newly introduced trackbeds and permit touching connector faces."""
    beds = []
    for part in plan.parts:
        for bed in part.beds:
            xs, ys = zip(*bed)
            left, bottom, right, top = min(xs), min(ys), max(xs), max(ys)
            if part.id in new_ids:
                for key, other, (x0, y0, x1, y1) in beds:
                    if (
                        key != part.id
                        and min(right, x1) - max(left, x0) > 1e-9
                        and min(top, y1) - max(bottom, y0) > 1e-9
                        and _overlapping_beds(bed, other)
                    ):
                        return False
            beds.append((part.id, bed, (left, bottom, right, top)))
    return True


def endpoint_heights(plan):
    """Index known railhead heights by physical part endpoint, including aliased throats."""
    heights = {}
    paths = elevation.directed_paths(plan)
    parts = {p.id: p for p in plan.parts}
    for profile in plan.profiles:
        run = sum(paths[leg][-1][0] for leg in profile.legs)
        station = 0.0
        for leg in profile.legs:
            key, a, b = leg
            part = parts[key]
            heights[key, part.connectors[a]] = profile.height(station, run)
            station += paths[leg][-1][0]
            heights[key, part.connectors[b]] = profile.height(station, run)
    return heights


def propose(editor, source, target, allow_flex):
    """Return a detached validated closure snapshot. Source poses and history stay untouched."""
    base, end = editor.part(source[0]), editor.part(target[0])
    start, finish = editor._end(source), editor._end(target)
    first = editor.definitions[base.definition_id]
    last = editor.definitions[end.definition_id]
    if (
        source[0] == target[0]
        or source in editor.occupied()
        or target in editor.occupied()
        or (first.system.scale, first.system.gauge_m, first.system.electrical_group) !=
           (last.system.scale, last.system.gauge_m, last.system.electrical_group)
    ):
        raise EditFailure("Choose compatible open ends on two different sections.")
    heights = endpoint_heights(editor.plan)
    z0, z1 = heights.get((base.id, start.point)), heights.get((end.id, finish.point))
    if z0 is not None and z1 is not None and abs(z1 - z0) > elevation.EPS:
        raise EditFailure("Endpoint heights differ. Design the connecting ramp first.")
    for route in _routes(editor, source, target):
        draft = editor.draft()
        fixed = source
        ids = []
        for key, entry in route:
            placed = draft.attach(key, entry, fixed)
            ids.append(placed)
            fixed = placed, 1 - entry
        draft.join_aligned(fixed, target)
        if _clear(draft.plan, ids):
            return draft.plan
    if allow_flex and not first.interfaces and first.mates(1, last, finish.index):
        gap = dist(start.point, finish.point)
        if gap > GAP_LIMIT_M:
            angle = base.headings[source[1]]
            x, y = _rotate(
                (finish.point[0] - start.point[0], finish.point[1] - start.point[1]), -angle
            )
            tangent = radians(end.headings[target[1]] + 180 - angle)
            arm = gap / 3
            shape = Flex("freehand", (arm, 0, x - arm * cos(tangent), y - arm * sin(tangent), x, y))
            draft = editor.draft()
            key = draft.place_flex(base.definition_id, start.point, angle, shape)
            draft.join_aligned(source, (key, 0))
            draft.join_aligned((key, 1), target)
            if _clear(draft.plan, [key]):
                return draft.plan
    raise EditFailure(
        "No clear exact fit within four sectional pieces and 20,000 poses. Check the ends or allow flex."
    )
