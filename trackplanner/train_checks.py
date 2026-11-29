"""Train-specific limits and canvas locations in world metres."""

from dataclasses import dataclass
from math import cos, hypot, inf, radians, remainder, sin, sqrt

from . import elevation
from .units import length_text


@dataclass(frozen=True)
class Reading:
    """Available length or radius, required limit and the track where they were compared."""

    kind: str
    parts: tuple
    point: tuple
    available: float | None
    required: float | None
    missing: str = ""

    @property
    def margin(self):
        if self.available is not None and self.required is not None:
            return self.available - self.required

    @property
    def failed(self):
        return self.margin is not None and self.margin < 0

    def describe(self, train, unit):
        def length(value):
            return (
                f"{length_text(value, unit)} {unit}" if value is not None else "unknown"
            )

        refs = ", ".join(map(str, self.parts))
        title = f"{self.kind} · {train.name} · Track {refs}"
        comparison = (
            f"{length(self.available)} available / {length(self.required)} required"
        )
        if self.margin is None:
            outcome = "Unknown — " + self.missing
        else:
            outcome = (
                f"{length(abs(self.margin))} {'shortfall' if self.failed else 'spare'}"
            )
        return f"{title}\n{comparison} · {outcome}"


def check_train(rail, route, train, definitions):
    """Measure only the chosen usable interval; inspect individual sectional bends plan-wide."""
    rows = []
    if route:
        length, _ = elevation.route_distances(rail.plan, route, rail.paths)
        ids = tuple(dict.fromkeys(leg[0] for leg in route))
        rows.append(
            Reading(
                "Usable length", ids, rail.paths[route[0]][0][1], length, train.length
            )
        )
    for part in rail.plan.parts:
        definition = definitions[part.definition_id]
        if part.flex or definition.shape == "curve":
            radius, local = (
                part.flex.tightest_bend() if part.flex else (definition.size_m, None)
            )
            if radius == inf:
                continue
            line = part.paths[0].samples
            point = elevation.at(line, line[-1][0] / 2)[0]
            if local is not None:
                angle = radians(part.degrees % 360)
                x, y = local
                point = (
                    part.center[0] + x * cos(angle) - y * sin(angle),
                    part.center[1] + x * sin(angle) + y * cos(angle),
                )
            rows.append(
                Reading(
                    "Flex radius" if part.flex else "Curve radius",
                    (part.id,),
                    point,
                    radius,
                    train.radius,
                    "train minimum radius",
                )
            )
    for profile in rail.plan.profiles:
        line = elevation.stations(profile.legs, rail.paths)
        for asset in profile.structures:
            if asset.kind in elevation.BRIDGES:
                for station, lower, z, gap in elevation.crossings(
                    rail.plan, profile, asset, rail.paths
                ):
                    missing = []
                    if z is None:
                        missing.append("lower railhead height")
                    if asset.thickness is None:
                        missing.append("deck thickness")
                    if train.height is None:
                        missing.append("vehicle height")
                    offset = 0
                    for leg in profile.legs:
                        offset += rail.paths[leg][-1][0]
                        if offset >= station:
                            break
                    rows.append(
                        Reading(
                            "Under bridge",
                            (lower[0], leg[0]),
                            elevation.at(line, station)[0],
                            gap,
                            train.height,
                            ", ".join(missing),
                        )
                    )
            elif asset.kind == "Station platform":
                rows.extend(platform_readings(rail, profile, asset, train, definitions))
    return rows


def platform_readings(rail, profile, platform, train, definitions):
    """Compare the near platform edge to the design vehicle on each spanned track section.

    For a circular arc, the pivots form a chord. Its midpoint sets the inside edge,
    and the outer body corner sets the outside sweep. Offset is left of travel.
    """
    station = 0.0
    for leg in profile.legs:
        line = rail.paths[leg]
        end = station + line[-1][0]
        start = max(station, platform.station)
        stop = min(end, platform.station + platform.span)
        if stop > start:
            part = rail.parts[leg[0]]
            definition = definitions[part.definition_id]
            point = elevation.at(line, (start + stop) / 2 - station)[0]
            gap = abs(platform.offset) - platform.width / 2
            extent = None
            missing = ""
            if train.width is None:
                missing = "vehicle width"
            elif (not part.flex and definition.shape != "curve" and len(line) == 2) or (
                part.flex and part.flex.minimum_radius() == inf
            ):
                extent = train.width / 2
            elif not (
                (part.flex and part.flex.kind == "arc")
                or (not part.flex and definition.shape == "curve")
            ):
                missing = "constant local curve radius"
            elif train.wheelbase is None:
                missing = "vehicle pivot spacing"
            else:
                radius = part.flex.values[0] if part.flex else definition.size_m
                if train.wheelbase > 2 * radius:
                    missing = "pivot spacing exceeds curve diameter"
                else:
                    if len(line) >= 3:
                        (_, a), (_, b), (_, c) = line[:3]
                        turn = (b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (
                            c[0] - b[0]
                        )
                    else:
                        turn = remainder(
                            part.headings[leg[2]] - part.headings[leg[1]] - 180, 360
                        )
                    center = sqrt(radius**2 - (train.wheelbase / 2) ** 2)
                    if platform.offset * turn > 0:
                        extent = radius - center + train.width / 2
                    else:
                        extent = (
                            hypot(center + train.width / 2, max(train.vehicles) / 2)
                            - radius
                        )
            yield Reading("Platform side", (part.id,), point, gap, extent, missing)
        station = end


def extend_siding(editor, route):
    """Repeat the final sectional straight on a detached board, carrying any known end grade."""
    from dataclasses import replace

    from .closure import _clear
    from .editing import EditFailure, JointLimits, _validate_joints
    from .plan_inspection import _board_findings

    last, entry, exit_index = route[-1]
    end = editor.part(last)
    if end.flex or editor.definitions[end.definition_id].shape != "straight":
        raise EditFailure("Choose a siding ending in an open sectional straight.")
    draft = editor.draft()
    key = draft.attach(end.definition_id, entry, (last, exit_index))
    local = replace(
        draft.plan, parts=(end, draft.part(key)), joints=(draft.plan.joints[-1],)
    )
    _validate_joints(local, JointLimits())
    if any(row.parts == (key,) for row in _board_findings(local)):
        raise EditFailure("The extension would cross the board edge or an opening.")
    if not _clear(draft.plan, {key}):
        raise EditFailure("The proposed trackbed overlaps placed track.")
    paths = elevation.directed_paths(draft.plan)
    for profile in editor.plan.profiles:
        for i, leg in enumerate(profile.legs):
            if leg[0] != last or set(leg[1:]) != {entry, exit_index}:
                continue
            lengths = [paths[edge][-1][0] for edge in profile.legs]
            forward = leg[2] == exit_index
            station = sum(lengths[: i + int(forward)])
            run = sum(lengths)
            z = profile.height(station, run)
            rise = profile.grade(run) / 100 * paths[key, entry, exit_index][-1][0]
            name = f"Siding extension {key}"
            while any(p.name == name for p in draft.plan.profiles):
                name += " +"
            continuation = elevation.Profile(
                name, ((key, entry, exit_index),), z, z + (rise if forward else -rise)
            )
            draft.set_profiles((*draft.plan.profiles, continuation))
            return draft.plan
    return draft.plan
