"""Session turnout positions over the same indexed joints and directed paths as route measurement."""

from collections import defaultdict

from . import elevation


def reverse(leg):
    key, entry, exit_index = leg
    return key, exit_index, entry


class Railway:
    """Index physical nodes once per snapshot. Coincident throat aliases share their saved joint."""

    def __init__(self, plan):
        self.plan = plan
        self.paths = elevation.directed_paths(plan)
        self.parts = {part.id: part for part in plan.parts}
        self.joints = elevation.joint_map(plan)
        self.entries = defaultdict(list)
        for leg in self.paths:
            key, entry, _ = leg
            self.entries[key, self.parts[key].connectors[entry]].append(leg)
        self.turnouts = {}
        for part in plan.parts:
            if any(len(self.entries[part.id, point]) > 1 for point in part.connectors):
                self.turnouts[part.id] = tuple(
                    (part.id, r.start, r.end) for r in part.paths
                )
        self.points = dict.fromkeys(self.turnouts, 0)

    def set_points(self, key, choice):
        """Select an indexed rail path without modifying a physical joint or track pose."""
        if key not in self.turnouts or choice not in range(len(self.turnouts[key])):
            raise ValueError("Choose a route on a placed turnout.")
        self.points[key] = choice

    def active(self, leg):
        if leg not in self.paths:
            return False
        if leg[0] not in self.turnouts:
            return True
        selected = self.turnouts[leg[0]][self.points[leg[0]]]
        return leg == selected or reverse(leg) == selected

    def next(self, leg):
        """Return the next aligned rail path, or stop at an open end or misaligned points."""
        if not self.active(leg):
            return None
        key, _, exit_index = leg
        target = self.joints.get((key, self.parts[key].connectors[exit_index]))
        return next(
            (edge for edge in self.entries.get(target, ()) if self.active(edge)), None
        )

    def walk(self, first):
        """Collect one directed pass, stopping before a repeated edge on a closed circuit."""
        route, seen = [], set()
        leg = first
        while leg is not None and self.active(leg) and leg not in seen:
            route.append(leg)
            seen.add(leg)
            leg = self.next(leg)
        return tuple(route)
