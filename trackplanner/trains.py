"""Operating profiles in coupled model metres, independent of plan geometry and display units."""

from dataclasses import dataclass
from math import isfinite


@dataclass(frozen=True)
class Train:
    """Locomotive first, then cars. Limits describe the most restrictive vehicle in the consist."""

    name: str
    vehicles: tuple[float, ...]
    radius: float | None
    height: float | None
    width: float | None
    wheelbase: float | None
    source: str

    def __post_init__(self):
        if not isinstance(self.name, str) or not self.name.strip():
            raise ValueError("Give the train a name.")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("Describe the source of the train dimensions.")
        if not isinstance(self.vehicles, tuple) or not self.vehicles:
            raise ValueError("Enter at least the locomotive's coupled length.")
        limits = (self.radius, self.height, self.width, self.wheelbase)
        for dimension in (*self.vehicles, *(v for v in limits if v is not None)):
            if (
                type(dimension) not in (float, int)
                or not isfinite(dimension)
                or not 0 < dimension <= 1000
            ):
                raise ValueError(
                    "Train dimensions must be positive finite model lengths."
                )
        if self.wheelbase is not None and self.wheelbase > max(self.vehicles):
            raise ValueError("Pivot spacing exceeds the design vehicle length.")

    @property
    def length(self):
        return sum(self.vehicles)


def decode_roster(records):
    """Resolve a native roster atomically, preserving vehicle order and unique names."""
    if not isinstance(records, list):
        raise TypeError("Expected a list of trains.")
    roster = tuple(
        Train(**{**row, "vehicles": tuple(row["vehicles"])}) for row in records
    )
    if len({train.name for train in roster}) != len(roster):
        raise ValueError("Train names must be unique.")
    return roster


def default_train(gauge):
    """Optional scale estimate proportional to running gauge, available without a saved roster."""
    return Train(
        "Estimated local",
        (8 * gauge, 12 * gauge),
        25 * gauge,
        3 * gauge,
        2 * gauge,
        7 * gauge,
        "Scale estimate from running gauge",
    )
