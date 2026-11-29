"""Shared result and location types for on-demand plan inspection."""
from dataclasses import dataclass

from PySide6.QtCore import QPointF
from PySide6.QtGui import QPainterPath, QPolygonF

from .model import Point
from .units import FACTORS, length_text


@dataclass(frozen=True)
class Measurement:
    """Measured value and rule limit in metres, square metres, or degrees."""
    label: str
    value: float
    limit: float
    unit: str = "length"

    def text(self, display_unit):
        """Format lengths with the plan ruler and areas in the corresponding square unit."""
        def format_value(value):
            if self.unit == "area":
                return f"{value / FACTORS[display_unit]**2:.7g} {display_unit}²"
            if self.unit == "°":
                return f"{value:.7g}°"
            return f"{length_text(value, display_unit)} {display_unit}"
        return f"{self.label} {format_value(self.value)} (limit {format_value(self.limit)})"


@dataclass(frozen=True)
class Finding:
    """One reported location in world metres with stable part and connector identities."""
    kind: str
    description: str
    parts: tuple[int, ...]
    point: Point
    ends: tuple[tuple[int, int], ...] = ()

    measurements: tuple[Measurement, ...] = ()
    feature: str = ""
    cause: tuple = ()
    pairs: tuple = ()

    def text(self, unit):
        """Include measurements in display units and the stable targets of Locate."""
        return "\n".join(filter(None, (self.description, self.references,
                                      " · ".join(m.text(unit) for m in self.measurements))))

    @property
    def references(self):
        if self.pairs:
            return " · ".join(f"{a}[{i}] ↔ {b}[{j}]" for (a, i), (b, j) in self.pairs)
        if self.ends:
            return " ↔ ".join(f"{part}[{index}]" for part, index in self.ends)
        parts = ("Part " if len(self.parts) == 1 else "Parts ") + ", ".join(map(str, self.parts))
        return " · ".join(filter(None, (self.feature, parts if self.parts else "")))


def _polygon(vertices):
    """Return a closed filled path for one world-space catalog bed or board contour."""
    path = QPainterPath()
    path.addPolygon(QPolygonF([QPointF(*pt) for pt in vertices]))
    path.closeSubpath()
    return path


def _location(region):
    """Choose a point on the actual protruding area, including disconnected or concave regions."""
    for polygon in region.toSubpathPolygons():
        if len(polygon) >= 3:
            center = polygon.boundingRect().center()
            point = center if region.contains(center) else polygon[0]
            return point.toTuple()
    return None
