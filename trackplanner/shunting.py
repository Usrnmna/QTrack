"""One locomotive, ordered cars and stationary detached cars on a session railway."""

from . import elevation
from .train_routes import reverse

EPS = 1e-12  # station noise at shared coupler faces, in model metres


def split(spans, distance):
    """Split occupied directed intervals at a coupled-length station from the rear."""
    first, rest = [], []
    for leg, lo, hi in spans:
        cut = min(hi, lo + max(0.0, distance))
        if cut - lo > EPS:
            first.append((leg, lo, cut))
        if hi - cut > EPS:
            rest.append((leg, cut, hi))
        distance -= hi - lo
    return tuple(first), tuple(rest)


class Session:
    """The occupied path is stored rear to front. Only the leading end chooses a new route."""

    def __init__(self, rail, train, start):
        self.rail = rail
        self.train = train
        self.coupled = list(range(len(train.vehicles)))
        self.parked = {}
        self.body = ()
        remaining = train.length
        spans = []
        for leg in rail.walk(start):
            length = min(remaining, rail.paths[leg][-1][0])
            spans.append((leg, 0.0, length))
            remaining -= length
            if remaining <= EPS:
                break
        if remaining > EPS:
            raise ValueError(
                "There is insufficient room from this start in the selected direction."
            )
        self.body = tuple(spans)

    @staticmethod
    def sections(spans):
        return {leg[0] for leg, _, _ in spans}

    def occupied(self):
        result = self.sections(self.body)
        for spans in self.parked.values():
            result.update(self.sections(spans))
        return result

    def throw(self, key, choice):
        if key in self.occupied() and choice != self.rail.points[key]:
            raise ValueError(
                f"Turnout {key} is occupied. Pull all vehicles clear first."
            )
        self.rail.set_points(key, choice)

    def flipped(self, spans):
        """Reverse the station axis and direction without moving a single vehicle."""
        result = []
        for leg, lo, hi in reversed(spans):
            length = self.rail.paths[leg][-1][0]
            result.append((reverse(leg), length - hi, length - lo))
        return tuple(result)

    def move(self, distance):
        """Advance until the requested distance, an open end, misaligned points or a parked car."""
        spans = list(self.body if distance >= 0 else self.flipped(self.body))
        remaining, moved = abs(distance), 0.0
        leg, _, station = spans[-1]
        while remaining > EPS:
            length = self.rail.paths[leg][-1][0]
            stop = length
            for car in self.parked.values():
                for edge, lo, hi in car:
                    if edge == reverse(leg):
                        edge, lo, hi = leg, length - hi, length - lo
                    if edge == leg and hi > station + EPS:
                        stop = min(stop, max(station, lo))
            step = min(remaining, stop - station)
            if step > EPS:
                if spans[-1][0] == leg and abs(spans[-1][2] - station) <= EPS:
                    spans[-1] = (leg, spans[-1][1], station + step)
                else:
                    spans.append((leg, station, station + step))
                moved += step
                remaining -= step
                station += step
            if station < length - EPS or remaining <= EPS:
                break
            leg = self.rail.next(leg)
            if leg is None:
                break
            station = 0.0
        if moved:
            _, body = split(spans, moved)
            self.body = body if distance >= 0 else self.flipped(body)
        return moved

    def vehicles(self):
        """Return each vehicle's fixed identifier and its own occupied intervals."""
        result = dict(self.parked)
        body = self.body
        for index in reversed(self.coupled):
            result[index], body = split(body, self.train.vehicles[index])
        return result

    def uncouple(self):
        """Leave the last car exactly where it stands and shorten the powered consist."""
        if len(self.coupled) < 2:
            raise ValueError("There is no coupled car.")
        index = self.coupled.pop()
        self.parked[index], self.body = split(self.body, self.train.vehicles[index])

    def couple(self):
        """Join only touching, aligned couplers along an active physical route."""
        rear, pos, _ = self.body[0]
        for index, car in self.parked.items():
            leg, _, end = car[-1]
            same = leg == rear and abs(end - pos) <= EPS
            adjacent = (
                pos <= EPS
                and self.rail.paths[leg][-1][0] - end <= EPS
                and self.rail.next(leg) == rear
            )
            if same or adjacent:
                self.body = (*car, *self.body)
                self.coupled.append(index)
                del self.parked[index]
                return
        raise ValueError("Bring the rear coupler into contact with the parked car.")

    def traces(self):
        """Clip each vehicle centerline to its current coupler stations for canvas drawing."""
        traces = {}
        for index, spans in self.vehicles().items():
            points = []
            for leg, lo, hi in spans:
                line = self.rail.paths[leg]
                points.append(elevation.at(line, lo)[0])
                points.extend(pt for s, pt in line if lo < s < hi)
                points.append(elevation.at(line, hi)[0])
            traces[index] = points
        return traces
