"""Qt Widgets drawing and navigation in device-independent pixels."""
from math import ceil, floor, log10

from .appearance import drawing_colors
from . import elevation
from .annotation_panel import draw_markings, draw_tracing
from .units import FACTORS, length_text
from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF, QTransform
from PySide6.QtWidgets import QWidget


def _pen(color, width):
    """Create a line whose width stays legible as the world scale changes."""
    pen = QPen(QColor(color))
    pen.setWidthF(width)
    pen.setCosmetic(True)
    return pen


class LayoutCanvas(QWidget):
    """Paint a validated plan. Camera changes never modify the source geometry."""

    picked = Signal(object)
    placed = Signal(object)
    node_picked = Signal(object, int)
    moved = Signal(object, object)
    node_dragged = Signal(object, int, object, bool, object)

    def __init__(self):
        """Initialize a fitted camera and independent selection, drag and grid display state."""
        super().__init__()
        self.colors = drawing_colors(self.palette())
        self.plan = None
        self.scale = self.fit_scale = 1.0
        self.offset = QPointF()
        self.editing = self.placing = False
        self.selected = self.track_drag = self.pointer = None
        self.selected_connector = None
        self.selection_keys = frozenset()
        self.drag = None
        self.vehicle_traces = {}
        self.trace_pixels = None
        self.drop_preview = None
        self.preview_group = self.proposed_joints = ()
        self.node_drag = None
        self.fixed_grid = False
        self.metric_grid = 10.0
        self.imperial_grid = .25
        self.fitted = True
        self.highlight = None
        self.located_joint = None
        self.show_grid = False
        self.unit = "mm"
        self.setMinimumSize(240, 180)
        self.setAccessibleName("Track plan")

    def changeEvent(self, event):
        """Keep the drawing palette current even when a dock or catalog hides the canvas."""
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange:
            self.colors = drawing_colors(self.palette())

    def set_plan(self, plan):
        """Install a complete layout and frame its boundary and track outlines."""
        self.plan = plan
        self.fit_view()

    def update_layout(self, plan):
        """Refit while framing all track, or when an edit would leave new track off screen.

        Manual pan and zoom survive selection, save and edits inside the visible area.
        The board polygon remains the user's measured boundary.
        """
        previous = self.plan
        self.plan = plan
        if previous is plan:
            return
        if self.fitted or previous is None:
            self.fit_view()
            return
        old = {part.id: part for part in previous.parts}
        viewport = self.rect().adjusted(12, 12, -12, -12)
        transform = self.world_to_view()
        points = (p for part in plan.parts if old.get(part.id) != part for bed in part.beds for p in bed)
        outside = lambda p: not viewport.contains(transform.map(QPointF(*p)).toPoint())
        if ((plan.profiles != previous.profiles and any(outside(p) for p in
                (plan.bounds()[:2],plan.bounds()[2:]))) or any(outside(p) for p in points) or
                (plan.boundary != previous.boundary and any(outside(p) for p in plan.boundary))):
            self.fit_view()
        else:
            self.update()

    def grid_step(self):
        """Return the fixed physical square size, or a readable interval at the current zoom."""
        if self.fixed_grid:
            if self.unit in ("in", "ft"):
                return self.imperial_grid * FACTORS["in"]
            return self.metric_grid * FACTORS["mm"]
        minimum = 32 / self.scale
        if self.unit in ("in", "ft"):
            for inches in (1/64, 1/32, 1/16, 1/8, 1/4, 1/2, 1, 2, 3, 6):
                if inches * FACTORS["in"] >= minimum:
                    return inches * FACTORS["in"]
            base = FACTORS["ft"]
        else:
            base = 1
        decade = base * 10 ** floor(log10(minimum/base))
        return next(m * decade for m in (1, 2, 5, 10) if m * decade >= minimum)

    def _draw_grid(self, painter, step):
        """Draw visible Cartesian grid lines in screen pixels, anchored at world (0, 0)."""
        painter.setPen(_pen(self.colors.grid, 1))
        spacing = self.scale * step
        # At extreme zoom-out draw major lines only; every visible line still falls on a square.
        if spacing < 3:
            spacing *= 10 ** ceil(log10(3 / spacing))
        for origin, extent, vertical in ((self.offset.x(), self.width(), True),
                                         (self.offset.y(), self.height(), False)):
            for i in range(ceil(-origin / spacing), floor((extent-origin)/spacing)+1):
                at = origin + i * spacing
                if vertical:
                    painter.drawLine(QPointF(at, 0), QPointF(at, self.height()))
                else:
                    painter.drawLine(QPointF(0, at), QPointF(self.width(), at))

    def fit_view(self):
        """Fit the complete world extent with a margin in logical pixels."""
        if self.plan is None:
            return
        x0, y0, x1, y1 = self.plan.bounds()
        self.scale = self.fit_scale = min((self.width() - 48) / max(x1 - x0, 1e-6),
                                          (self.height() - 48) / max(y1 - y0, 1e-6))
        self.offset = QPointF(self.width()/2 - self.scale * (x0 + x1)/2,
                              self.height()/2 + self.scale * (y0 + y1)/2)
        self.fitted = True
        self.update()

    def locate_joint(self, joint):
        """Center the two saved endpoints, reserving logical-pixel space for both callouts."""
        (ax, ay), (bx, by) = joint.a.point, joint.b.point
        # Keep some neighboring track visible even if the connectors coincide.
        self.scale = min((self.width() - 96) / max(abs(ax - bx), .03),
                         (self.height() - 96) / max(abs(ay - by), .03),
                         self.fit_scale * 256)
        self.offset = QPointF(self.width()/2 - self.scale * (ax + bx)/2,
                              self.height()/2 + self.scale * (ay + by)/2)
        self.fitted = False
        self.located_joint = joint
        self.update()

    def _draw_located_joint(self, painter, transform):
        """Draw a ring and a smaller square with opposite labels, including at exact overlap."""
        joint = self.located_joint
        for end, label, color in ((joint.a, "A", self.colors.marker_a), (joint.b, "B", self.colors.marker_b)):
            at = transform.map(QPointF(*end.point))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(color), 3))
            if label == "A":
                painter.drawEllipse(at, 11, 11)
                label_center = at + QPointF(0, -24)
            else:
                painter.drawRect(QRectF(at.x()-6, at.y()-6, 12, 12))
                label_center = at + QPointF(0, 22)
            bounds = painter.fontMetrics().boundingRect(label).adjusted(-4, -2, 4, 2)
            bounds.moveCenter(label_center.toPoint())
            painter.fillRect(bounds, QColor(self.colors.background))
            painter.drawText(bounds, Qt.AlignmentFlag.AlignCenter, label)

    def world_to_view(self):
        """Map Cartesian meters to Qt logical pixels. Qt applies the device scale."""
        return QTransform(self.scale, 0, 0, -self.scale, self.offset.x(), self.offset.y())

    def zoom(self, factor, anchor=None):
        """Change scale about a cursor or canvas center, within fit-relative limits."""
        if self.plan is None:
            return
        if anchor is None:
            anchor = QPointF(self.width()/2, self.height()/2)
        scale = min(self.fit_scale * 256, max(self.fit_scale / 16, self.scale * factor))
        self.offset = anchor + (self.offset - anchor) * (scale / self.scale)
        self.scale = scale
        self.fitted = False
        self.update()

    def resizeEvent(self, event):
        """Refit a fitted plan, otherwise keep the previous world center in view."""
        if self.fitted:
            self.fit_view()
        elif event.oldSize().isValid():
            change = event.size() - event.oldSize()
            self.offset += QPointF(change.width()/2, change.height()/2)
        super().resizeEvent(event)

    def mousePressEvent(self, event):
        """Resolve a logical-pixel hit to a free placement, indexed node, part or background pan."""
        if self.plan and event.button() == Qt.MouseButton.LeftButton:
            pt = self.world_to_view().inverted()[0].map(event.position())
            if self.placing:
                self.placed.emit((pt.x(), pt.y()))
                return
            # Prefer the selected part at an overlapping saved joint. Hit radius is in screen pixels.
            transform = self.world_to_view()
            nearest = None
            for part in self.plan.parts:
                for i, endpoint in enumerate(part.connectors):
                    delta = transform.map(QPointF(*endpoint)) - event.position()
                    distance = delta.x()**2 + delta.y()**2
                    candidate = (distance, part.id != self.selected, part.id, i)
                    if distance <= 7**2 and (nearest is None or candidate < nearest):
                        nearest = candidate
            if nearest:
                if self.editing:
                    key, index = nearest[2:]
                    part = next(p for p in self.plan.parts if p.id == key)
                    if not any(e.part_id == key and e.point == part.connectors[index]
                               for joint in self.plan.joints for e in (joint.a, joint.b)):
                        self.node_drag = (key, index, event.position())
                    else:
                        self.node_picked.emit(key, index)
                    return
                self.node_picked.emit(nearest[2], nearest[3])
            for part in (() if nearest else reversed(self.plan.parts)):
                if any(QPolygonF([QPointF(*p) for p in bed]).containsPoint(
                        pt, Qt.FillRule.OddEvenFill) for bed in part.beds):
                    if self.editing:
                        self.track_drag = (part, event.position())
                        self.pointer = event.position()
                        return
                    self.picked.emit(part.id)
                    break
        if self.plan and event.button() == Qt.MouseButton.LeftButton:
            self.drag = event.position()
            self.setCursor(Qt.CursorShape.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        """Preview a track drag or translate the camera by the pointer delta in logical pixels."""
        if self.node_drag:
            key, index, start = self.node_drag
            if self.drop_preview or (event.position() - start).manhattanLength() > 2:
                self.node_dragged.emit(key, index, event.globalPosition().toPoint(), False, event.modifiers())
        if self.track_drag:
            self.pointer = event.position()
            self.update()
        if self.drag is not None:
            self.offset += event.position() - self.drag
            self.drag = event.position()
            self.fitted = False
            self.update()

    def mouseReleaseEvent(self, event):
        """Commit a completed track drag once in world meters and release the pan cursor."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.node_drag:
                key, index, start = self.node_drag
                self.node_drag = None
                if self.drop_preview or (event.position() - start).manhattanLength() > 2:
                    self.node_dragged.emit(key, index, event.globalPosition().toPoint(), True, event.modifiers())
                else:
                    self.node_picked.emit(key, index)
            if self.track_drag:
                part, start = self.track_drag
                self.track_drag = None
                delta = event.position() - start
                if delta.manhattanLength() > 2:
                    self.moved.emit(part.id, (part.center[0] + delta.x()/self.scale,
                                              part.center[1] - delta.y()/self.scale))
                else:
                    self.picked.emit(part.id)
                self.update()
            self.drag = None
            self.unsetCursor()

    def wheelEvent(self, event):
        """Scale around the pointer using wheel steps or touchpad pixel deltas."""
        steps = event.angleDelta().y() / 120 or event.pixelDelta().y() / 80
        self.zoom(1.25 ** max(-8, min(8, steps)), event.position())
        event.accept()

    def _draw_structure(self, painter, polygon):
        """Draw a deck or support in plan coordinates beneath the rails it carries."""
        painter.setPen(_pen(self.colors.structure, 1))
        painter.setBrush(QColor(self.colors.structure_fill))
        painter.drawPolygon(polygon)

    def _draw_track(self, painter, part):
        """Render the placed trackbed and rails using the active world transform and clip."""
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(self.colors.bed))
        for bed in part.beds:
            painter.drawPolygon(QPolygonF([QPointF(*pt) for pt in bed]))
        painter.setPen(_pen(self.colors.rail, 1.5))
        for rail in part.rails:
            painter.drawPolyline(QPolygonF([QPointF(*pt) for pt in rail]))

    def _draw_selection(self, painter, transform):
        """Outline the strand, mark its boundary joints and show locks at fixed screen size."""
        if len(self.selection_keys) > 1:
            painter.setBrush(QColor(43, 132, 181, 55))
            painter.setPen(_pen(self.colors.selection, 2))
            for part in self.plan.parts:
                if part.id in self.selection_keys:
                    for bed in part.beds:
                        painter.drawPolygon(transform.map(QPolygonF([QPointF(*pt) for pt in bed])))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for joint in self.plan.joints:
                if (joint.a.part_id in self.selection_keys) != (joint.b.part_id in self.selection_keys):
                    point = joint.a.point if joint.a.part_id in self.selection_keys else joint.b.point
                    at = transform.map(QPointF(*point))
                    painter.drawRect(QRectF(at.x()-7, at.y()-7, 14, 14))
        if self.plan.locked:
            painter.setPen(_pen(self.colors.structure, 2))
            for part in self.plan.parts:
                if part.id in self.plan.locked:
                    at = transform.map(QPointF(*part.center)) + QPointF(0, -10)
                    painter.setBrush(Qt.BrushStyle.NoBrush)
                    painter.drawRoundedRect(QRectF(at.x()-3, at.y()-6, 6, 8), 3, 3)
                    painter.setBrush(QColor(self.colors.structure_fill))
                    painter.drawRect(QRectF(at.x()-5, at.y()-1, 10, 7))

    def paintEvent(self, event):
        """Paint Cartesian shapes first, then screen-sized markers at both saved ends."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(self.colors.background))
        if self.plan is None:
            painter.setPen(QColor(self.colors.caption))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Create a layout from File, or open a .trackapp file")
            return
        if self.show_grid:
            step = self.grid_step()
            self._draw_grid(painter, step)
        transform = self.world_to_view()
        painter.setWorldTransform(transform)
        draw_tracing(self, painter)
        painter.setPen(_pen(self.colors.boundary, 2))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPolygon(QPolygonF([QPointF(*pt) for pt in self.plan.boundary]))
        painter.setPen(_pen(self.colors.opening,2))
        brush = QColor(self.colors.opening_fill)
        brush.setAlpha(145)
        painter.setBrush(brush)
        for opening in self.plan.openings:
            painter.drawPolygon(QPolygonF([QPointF(*pt) for pt in opening]))
        paths = elevation.directed_paths(self.plan) if self.plan.profiles else {}
        parts = {part.id: part for part in self.plan.parts}
        bridges = []
        selected = []
        for profile in self.plan.profiles:
            line = elevation.stations(profile.legs, paths)
            for asset in profile.structures:
                polygon = QPolygonF([QPointF(*pt) for pt in elevation.footprint(line, asset)])
                if asset.kind in elevation.BRIDGES:
                    height = profile.height(asset.station + asset.span / 2, line[-1][0])
                    bridges.append((height, polygon, profile.legs, asset))
                else:
                    self._draw_structure(painter, polygon)
                if profile.name == self.highlight:
                    selected.append(polygon)
        for part in self.plan.parts:
            self._draw_track(painter, part)
        # Clip the deck and its carried track to the span. A lower line may have a later part ID.
        for _, polygon, legs, asset in sorted(bridges, key=lambda item: item[0]):
            self._draw_structure(painter, polygon)
            clip = QPainterPath()
            clip.addPolygon(polygon)
            painter.save()
            painter.setClipPath(clip)
            start = 0.
            for leg in legs:
                end = start + paths[leg][-1][0]
                if end > asset.station and start < asset.station + asset.span:
                    self._draw_track(painter, parts[leg[0]])
                start = end
            painter.restore()
        for profile in self.plan.profiles:
            if profile.name == self.highlight:
                line = elevation.stations(profile.legs, paths)
                pen = _pen(self.colors.preview, 2)
                pen.setStyle(Qt.PenStyle.DashLine)
                painter.setPen(pen)
                painter.drawPolyline(QPolygonF([QPointF(*pt) for _,pt in line]))
                painter.setBrush(Qt.BrushStyle.NoBrush)
                painter.setPen(_pen(self.colors.structure, 1.5))
                for polygon in selected:
                    painter.drawPolygon(polygon)

        for index, points in self.vehicle_traces.items():
            color = self.colors.selection if index == 0 else self.colors.structure
            pen = _pen(color, 7 if index == 0 else 5)
            pen.setCapStyle(Qt.PenCapStyle.FlatCap)
            painter.setPen(pen)
            painter.drawPolyline(QPolygonF([QPointF(*pt) for pt in points]))

        # Use exactly the track transform for marker centers. Marker radius stays
        # in logical pixels and the window handles fractional display scaling.
        if self.drop_preview:
            part, targets = self.drop_preview
            painter.setPen(_pen(self.colors.preview, 2))
            painter.setBrush(QColor(0, 150, 158, 45))
            for moving in self.preview_group:
                for bed in moving.beds:
                    painter.drawPolygon(QPolygonF([QPointF(*pt) for pt in bed]))
            painter.resetTransform()
            for target in targets[1:]:
                painter.drawEllipse(transform.map(QPointF(*target)), 5, 5)
            if targets:
                at = transform.map(QPointF(*targets[0]))
                painter.drawRect(QRectF(at.x()-8, at.y()-8, 16, 16))
            for joint in self.proposed_joints:
                at = transform.map(QPointF(*joint.a.point))
                painter.drawEllipse(at, 4, 4)
                painter.drawRect(QRectF(at.x()-8, at.y()-8, 16, 16))
        painter.resetTransform()
        self._draw_selection(painter, transform)
        if self.selected is not None:
            painter.setPen(_pen(self.colors.selection, 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for part in self.plan.parts:
                if part.id == self.selected:
                    for point in dict.fromkeys(part.connectors):
                        indices = [i for i, pt in enumerate(part.connectors) if pt == point]
                        at = transform.map(QPointF(*point))
                        radius = 8 if self.selected_connector in indices else 5
                        painter.drawEllipse(at, radius, radius)
                        painter.drawText(at + QPointF(6, -6), "/".join(map(str, indices)))
        if self.track_drag:
            painter.setPen(_pen(self.colors.selection, 1))
            painter.drawLine(self.track_drag[1], self.pointer)
        painter.setPen(QPen(QColor(self.colors.joint), 1))
        painter.setBrush(QColor(self.colors.joint_fill))
        for joint in self.plan.joints:
            for end in (joint.a, joint.b):
                painter.drawEllipse(transform.map(QPointF(*end.point)), 4, 4)
        if self.show_grid:
            painter.setPen(QColor(self.colors.caption))
            label = f"Grid {length_text(step, self.unit)} {self.unit}"
            if self.fixed_grid and self.scale * step < 3:
                label += " · major lines only"
            painter.drawText(QPointF(8, self.height()-7), label)
        if self.plan.labels or self.plan.pins:
            draw_markings(self, painter, transform)
        if self.located_joint is not None:
            self._draw_located_joint(painter, transform)
