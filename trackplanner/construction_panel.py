"""Qt construction previews. Dialogs edit detached snapshots until the user chooses Apply."""

from dataclasses import replace
from math import dist, isinf

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import (
    QColor,
    QPainter,
    QPainterPath,
    QPainterPathStroker,
    QPen,
    QPolygonF,
)
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
)

from . import board, elevation
from .canvas import LayoutCanvas
from .closure import endpoint_heights, propose
from .flex import Flex
from .profile_panel import grade_text, measure
from .units import editable_length_text, parse_length


def board_outline(plan, margin, organic):
    """Offset actual bed polygons in millimetre drawing space before extracting an outer contour."""
    if not plan.parts or margin < 0:
        raise ValueError("Place track and enter a nonnegative margin.")
    merged = QPainterPath()
    stroke = QPainterPathStroker()
    stroke.setWidth(2000 * margin)
    stroke.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    for part in plan.parts:
        for bed in part.beds:
            path = QPainterPath()
            path.addPolygon(QPolygonF([QPointF(x * 1000, y * 1000) for x, y in bed]))
            path.closeSubpath()
            if margin:
                path = path.united(stroke.createStroke(path))
            merged = merged.united(path)
    if not organic:
        # Axis-aligned support lines of a round offset are exactly margin from the bed extents.
        pts = [p for part in plan.parts for bed in part.beds for p in bed]
        xs, ys = zip(*pts)
        l, r, b, t = min(xs) - margin, max(xs) + margin, min(ys) - margin, max(ys) + margin
        ring = ((l, b), (r, b), (r, t), (l, t))
    else:
        rings = []
        for polygon in merged.simplified().toSubpathPolygons():
            points = tuple((p.x() / 1000, p.y() / 1000) for p in polygon)
            if points and points[0] == points[-1]:
                points = points[:-1]
            if len(points) >= 3:
                rings.append(points)
        if not rings:
            raise ValueError("No trackbed outline found.")
        ring = max(
            rings, key=lambda pts: abs(sum(board.turn(pts[0], a, b) for a, b in board.edges(pts)))
        )
        if any(not board.inside(other[0], ring) for other in rings if other is not ring):
            raise ValueError("Separate trackbeds need a larger margin or a rectangular board.")
    board.validate(ring, plan.openings)
    for opening in plan.openings:
        hole = QPainterPath()
        hole.addPolygon(QPolygonF([QPointF(x * 1000, y * 1000) for x, y in opening]))
        hole.closeSubpath()
        if merged.intersects(hole):
            raise ValueError("A retained opening intersects the trackbed margin.")
    return ring


class PreviewCanvas(LayoutCanvas):
    """Show draft contours or tangent handles and emit one world position on release."""

    handle_moved = Signal(int, object)

    def __init__(self):
        super().__init__()
        self.handles = ()
        self.links = ()
        self.held = None
        self.new_ids = set()
        self.setMinimumSize(280, 220)
        self.setAccessibleName("Construction preview")

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            transform = self.world_to_view()
            nearby = [
                ((transform.map(QPointF(*p)) - event.position()).manhattanLength(), i)
                for i, p in enumerate(self.handles)
            ]
            if nearby and min(nearby)[0] < 12:
                self.held = min(nearby)[1]
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.held is not None:
            self.pointer = event.position()
            self.update()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if self.held is not None:
            pt = self.world_to_view().inverted()[0].map(event.position())
            i, self.held, self.pointer = self.held, None, None
            self.handle_moved.emit(i, (pt.x(), pt.y()))
            self.update()
        else:
            super().mouseReleaseEvent(event)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        transform = self.world_to_view()
        painter.setPen(QPen(QColor(self.colors.preview), 2))
        if self.new_ids and self.plan:
            for part in self.plan.parts:
                if part.id in self.new_ids:
                    for path in part.paths:
                        painter.drawPolyline(
                            QPolygonF([transform.map(QPointF(*p)) for _, p in path.samples])
                        )
        pen = QPen(QColor(self.colors.selection), 2)
        painter.setPen(pen)
        painter.setBrush(QColor(self.colors.background))
        points = [self.world_to_view().map(QPointF(*p)) for p in self.handles]
        if self.held is not None and self.pointer is not None:
            points[self.held] = self.pointer
        for a, b in self.links:
            painter.drawLine(points[a], points[b])
        for pt in points:
            painter.drawRect(int(pt.x() - 4), int(pt.y() - 4), 8, 8)


class DraftDialog(QDialog):
    """Share preview, error and explicit acceptance semantics for construction commands."""

    def __init__(self, window, title):
        super().__init__(window)
        self.window = window
        self.original = window.editor.plan
        self.unit = window.units.currentData()
        self.setWindowTitle(title)
        layout = QVBoxLayout(self)
        self.canvas = PreviewCanvas()
        layout.addWidget(self.canvas, 1)
        self.canvas.set_plan(self.original)
        self.form = QFormLayout()
        layout.addLayout(self.form)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.preview = self.buttons.addButton("Preview", QDialogButtonBox.ButtonRole.ActionRole)
        self.preview.clicked.connect(self.refresh)
        self.buttons.accepted.connect(self.commit)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.selected = None
        self.resize(560, 580)

    def field(self, label, value=None):
        """Add a keyboard-editable dimension, optionally blank for an unknown measurement."""
        box = QLineEdit("" if value is None else editable_length_text(value, self.unit))
        self.form.addRow(f"{label} ({self.unit})", box)
        return box

    def length(self, field):
        return parse_length(field.text(), self.unit)

    def refresh(self):
        """Build a detached snapshot and show any validation failure without mutating history."""
        try:
            plan, summary = self.draft()
        except (ValueError, OverflowError) as exc:
            self.summary.setText(str(exc))
            return None
        self.canvas.update_layout(plan)
        self.summary.setText(summary)
        # Reserve the wrapped report before the canvas claims the remaining height.
        # Wayland may otherwise present only the first line until another resize.
        if self.isVisible():
            self.summary.setMinimumHeight(self.summary.heightForWidth(self.summary.width()))
        self.layout().activate()
        self.canvas.update()
        return plan

    def commit(self):
        plan = self.refresh()
        if plan is not None:
            self.window.editor.apply_proposal(self.original, plan)
            self.window.refresh_edit(self.selected)
            self.accept()


class BoardDialog(DraftDialog):
    """Edit closed contour coordinates or drag their handles on a board-generation preview."""

    def __init__(self, window):
        super().__init__(window, "Shape board")
        self.rings = [self.original.boundary, *self.original.openings]
        self.contour = QComboBox()
        self.contour.addItem("Outer board")
        self.contour.addItems([f"Opening {i}" for i in range(1, len(self.rings))])
        row = QHBoxLayout()
        row.addWidget(self.contour)
        for name, callback in (
            ("Add opening", self.add_opening),
            ("Remove opening", self.remove_opening),
        ):
            button = QPushButton(name)
            button.clicked.connect(callback)
            row.addWidget(button)
        self.form.addRow("Contour", row)
        self.points = QPlainTextEdit()
        self.points.setMaximumHeight(88)
        self.form.addRow(f"Corners x, y ({self.unit})", self.points)
        self.edge_length = QLabel()
        self.form.addRow("Selected edge", self.edge_length)
        self.points.cursorPositionChanged.connect(self.select_edge)
        self.margin = self.field("Trackbed margin", 0.025)
        self.style = QComboBox()
        self.style.addItems(["Follow trackbeds", "Rectangle"])
        build = QPushButton("Generate outline")
        build.clicked.connect(self.generate)
        row = QHBoxLayout()
        row.addWidget(self.style)
        row.addWidget(build)
        self.form.addRow("Board around track", row)
        self.active = 0
        self.contour.currentIndexChanged.connect(self.switch)
        self.canvas.handle_moved.connect(self.move_handle)
        self.show_ring()
        self.refresh()

    def parse_ring(self):
        """Parse edited coordinate pairs, preserving unedited full-precision values."""
        if self.points.toPlainText() == self.original_text:
            return self.rings[self.active]
        ring = tuple(
            tuple(parse_length(v, self.unit) for v in line.split(","))
            for line in self.points.toPlainText().splitlines()
            if line.strip()
        )
        board.validate(ring, ())
        return ring

    def show_ring(self):
        self.original_text = "\n".join(
            ", ".join(editable_length_text(v, self.unit) for v in pt) for pt in self.rings[self.active]
        )
        self.points.setPlainText(self.original_text)
        self.canvas.handles = self.rings[self.active]
        self.select_edge()

    def select_edge(self):
        """Measure the outgoing edge of the coordinate row selected with the mouse or keyboard."""
        ring = self.canvas.handles
        if not ring:
            return
        index = min(self.points.textCursor().blockNumber(), len(ring) - 1)
        following = (index + 1) % len(ring)
        self.edge_length.setText(
            f"{index + 1} → {following + 1} · {measure(dist(ring[index], ring[following]), self.unit)}"
        )
        self.canvas.links = ((index, following),)
        self.canvas.update()

    def switch(self, index):
        """Retain typed vertices before switching which contour owns the handles."""
        if index < 0:
            return
        try:
            ring = self.parse_ring()
            self.rings[self.active] = ring
        except ValueError as exc:
            self.contour.blockSignals(True)
            self.contour.setCurrentIndex(self.active)
            self.contour.blockSignals(False)
            self.summary.setText(str(exc))
            return
        self.active = index
        self.show_ring()
        self.refresh()

    def add_opening(self):
        x, y = zip(*self.rings[0])
        cx, cy = (max(x) + min(x)) / 2, (max(y) + min(y)) / 2
        w, h = (max(x) - min(x)) / 10, (max(y) - min(y)) / 10
        self.rings.append(((cx - w, cy - h), (cx + w, cy - h), (cx + w, cy + h), (cx - w, cy + h)))
        self.contour.addItem(f"Opening {len(self.rings) - 1}")
        self.contour.setCurrentIndex(len(self.rings) - 1)

    def remove_opening(self):
        if self.active:
            self.rings.pop(self.active)
            self.contour.blockSignals(True)
            self.contour.removeItem(self.active)
            self.active = 0
            self.contour.setCurrentIndex(0)
            for i in range(1, self.contour.count()):
                self.contour.setItemText(i, f"Opening {i}")
            self.contour.blockSignals(False)
            self.show_ring()
            self.refresh()

    def move_handle(self, index, pt):
        ring = list(self.rings[self.active])
        ring[index] = pt
        proposed = self.rings.copy()
        proposed[self.active] = tuple(ring)
        try:
            board.validate(proposed[0], proposed[1:])
        except ValueError as exc:
            self.summary.setText(str(exc))
            return
        self.rings = proposed
        self.show_ring()
        self.refresh()

    def generate(self):
        """Offset the current trackbeds and replace only the draft outer contour."""
        try:
            self.rings[self.active] = self.parse_ring()
            ring = board_outline(
                replace(self.original, openings=tuple(self.rings[1:])),
                self.length(self.margin),
                self.style.currentIndex() == 0,
            )
        except ValueError as exc:
            self.summary.setText(str(exc))
            return
        self.rings[0] = ring
        self.contour.blockSignals(True)
        self.contour.setCurrentIndex(0)
        self.contour.blockSignals(False)
        self.active = 0
        self.show_ring()
        self.refresh()

    def draft(self):
        proposed = self.rings.copy()
        proposed[self.active] = self.parse_ring()
        ed = self.window.editor.draft()
        ed.set_board(proposed[0], proposed[1:])
        self.rings = proposed
        self.canvas.handles = self.rings[self.active]
        ring = self.canvas.handles
        self.select_edge()
        xs, ys = zip(*ring)
        return ed.plan, (
            f"{len(ring)} corners · {measure(max(xs) - min(xs), self.unit)} × "
            f"{measure(max(ys) - min(ys), self.unit)} · perimeter "
            f"{measure(sum(dist(a, b) for a, b in board.edges(ring)), self.unit)}"
        )


def system_choice(dialog, existing=None):
    """Use catalog system metadata for native flex without counting a sectional article."""
    window = dialog.window
    combo = QComboBox()
    systems = {}
    for key, d in window.editor.definitions.items():
        if d.shape == "straight" and not d.interfaces and window.browser.included(key, d):
            systems.setdefault(key.split(".")[0], (key, d.system.series))
    if existing is not None:
        systems[existing.split(".")[0]] = (
            existing,
            window.editor.definitions[existing].system.series,
        )
    for library, (key, name) in sorted(systems.items()):
        combo.addItem(f"{name} ({library})", key)
    preferred = existing or window.panel.catalog.currentData()
    if not preferred and dialog.original.libraries:
        preferred = dialog.original.libraries[0]
    if preferred:
        for i in range(combo.count()):
            if combo.itemData(i).split(".")[0] == preferred.split(".")[0]:
                combo.setCurrentIndex(i)
                break
    combo.setEnabled(existing is None)
    dialog.form.addRow("Track system", combo)
    return combo


def flex_summary(part, unit):
    radius = part.flex.minimum_radius()
    return (
        f"Length {measure(part.paths[0].samples[-1][0], unit)} · minimum radius "
        f"{'∞ (straight)' if isinf(radius) else measure(radius, unit)} · "
        f"outward headings {part.headings[0]:.6f}° / {part.headings[1]:.6f}°"
    )


class FlexDialog(DraftDialog):
    """Draw one independent straight, circular arc or draggable cubic in the plan frame."""

    def __init__(self, window, part=None):
        super().__init__(window, "Edit flex track" if part else "Draw flex track")
        self.part = part
        self.system = system_choice(self, part.definition_id if part else None)
        self.mode = QComboBox()
        for name, key in (
            ("Straight", "straight"),
            ("Radius and angle", "arc"),
            ("Freehand", "freehand"),
        ):
            self.mode.addItem(name, key)
        self.form.addRow("Centerline", self.mode)
        self.start = QLineEdit(self.pair_text(part.center if part else (0, 0)))
        self.form.addRow(f"Start x, y ({self.unit})", self.start)
        self.angle = QLineEdit(str(part.degrees if part else 0))
        self.form.addRow("Rotation (°)", self.angle)
        for field in (self.start, self.angle):
            field.setReadOnly(part is not None)
        self.size = self.field("Length or radius", 0.5)
        self.sweep = QLineEdit("90")
        self.form.addRow("Signed sweep (°)", self.sweep)
        self.controls = []
        for label, p in zip(
            ("First tangent handle", "Second tangent handle", "End"),
            ((0.1, 0), (0.2, 0.1), (0.3, 0.1)),
        ):
            field = QLineEdit(self.pair_text(p))
            self.form.addRow(f"{label} x, y ({self.unit}, local)", field)
            self.controls.append(field)
        if part:
            shape = part.flex
            self.mode.setCurrentIndex(self.mode.findData(shape.kind))
            if shape.kind == "freehand":
                for i, field in enumerate(self.controls):
                    field.setText(self.pair_text(shape.values[2 * i : 2 * i + 2]))
            else:
                self.size.setText(editable_length_text(shape.values[0], self.unit))
                if shape.kind == "arc":
                    self.sweep.setText(str(shape.values[1]))
        self.original_fields = (
            self.mode.currentData(),
            self.size.text(),
            self.sweep.text(),
            tuple(field.text() for field in self.controls),
        )
        self.canvas.handle_moved.connect(self.move_handle)
        self.mode.currentIndexChanged.connect(self.configure)
        self.configure()

    def pair_text(self, p):
        return ", ".join(editable_length_text(v, self.unit) for v in p)

    def pair(self, field):
        coords = field.text().split(",")
        if len(coords) != 2:
            raise ValueError("Enter an x, y pair.")
        return tuple(parse_length(v, self.unit) for v in coords)

    def configure(self):
        kind = self.mode.currentData()
        self.form.setRowVisible(self.size, kind != "freehand")
        self.form.setRowVisible(self.sweep, kind == "arc")
        for field in self.controls:
            self.form.setRowVisible(field, kind == "freehand")
        self.canvas.handles = self.canvas.links = ()
        self.refresh()

    def draft(self):
        from .editing import _rotate

        kind = self.mode.currentData()
        start = self.part.center if self.part else self.pair(self.start)
        angle = self.part.degrees if self.part else float(self.angle.text())
        if kind == "freehand":
            points = [self.pair(field) for field in self.controls]
            shape = Flex(kind, tuple(v for p in points for v in p))
        elif kind == "arc":
            shape = Flex(kind, (self.length(self.size), float(self.sweep.text())))
        else:
            shape = Flex(kind, (self.length(self.size),))
        fields = (
            kind,
            self.size.text(),
            self.sweep.text(),
            tuple(field.text() for field in self.controls),
        )
        if self.part and fields == self.original_fields:
            shape = self.part.flex
        ed = self.window.editor.draft()
        self.selected = (
            ed.edit_flex(self.part.id, shape)
            if self.part
            else ed.place_flex(self.system.currentData(), start, angle, shape)
        )
        if kind == "freehand":
            self.canvas.handles = tuple(
                (start[0] + dx, start[1] + dy)
                for dx, dy in (_rotate(pt, angle) for pt in ((0, 0), *points))
            )
            self.canvas.links = ((0, 1), (2, 3))
        return ed.plan, flex_summary(ed.part(self.selected), self.unit)

    def move_handle(self, index, point):
        from .editing import _rotate

        try:
            if index:
                start = self.pair(self.start)
                local = _rotate(
                    (point[0] - start[0], point[1] - start[1]), -float(self.angle.text())
                )
                self.controls[index - 1].setText(self.pair_text(local))
            elif not self.part:
                self.start.setText(self.pair_text(point))
            self.refresh()
        except ValueError as exc:
            self.summary.setText(str(exc))


class HelixDialog(DraftDialog):
    """Design complete turns using railhead heights and optional underside and envelope inputs."""

    def __init__(self, window):
        super().__init__(window, "Design helix")
        self.system = system_choice(self)
        self.x = self.field("Entry X", 0)
        self.y = self.field("Entry Y", 0)
        self.radius = self.field("Centerline radius", 0.5)
        self.turns = QSpinBox()
        self.turns.setRange(2, 12)
        self.form.addRow("Revolutions", self.turns)
        self.base = self.field("Entry railhead", 0)
        self.rise = self.field("Rise per revolution", 0.1)
        self.deck = self.field("Railhead to underside")
        self.envelope = self.field("Vehicle height")
        self.refresh()

    def draft(self):
        ed = self.window.editor.draft()
        deck, vehicle = (
            self.length(f) if f.text().strip() else None for f in (self.deck, self.envelope)
        )
        self.selected = ed.helix(
            self.system.currentData(),
            (self.length(self.x), self.length(self.y)),
            self.length(self.radius),
            self.turns.value(),
            self.length(self.base),
            self.length(self.rise),
            deck,
            vehicle,
        )
        profiles = ed.plan.profiles[len(self.original.profiles) :]
        upper = profiles[1] if self.length(self.rise) > 0 else profiles[0]
        paths = elevation.directed_paths(ed.plan)
        run = sum(paths[leg][-1][0] for leg in upper.legs)
        gap = None if deck is None else abs(upper.end_z - upper.start_z) - deck
        margin = None if vehicle is None or gap is None else gap - vehicle
        return ed.plan, (
            "Per revolution · "
            + grade_text(upper, run, self.unit)
            + f" · Adjacent clearance {measure(gap, self.unit)} · margin {measure(margin, self.unit)}"
        )


class GapDialog(DraftDialog):
    """Choose two indexed open ends. Apply only the displayed, validated closure proposal."""

    def __init__(self, window):
        super().__init__(window, "Close track gap")
        ed = window.editor
        self.ends = []
        occupied = ed.occupied()
        for label in ("Start connector", "Destination connector"):
            combo = QComboBox()
            for part in ed.plan.parts:
                for index in range(len(part.connectors)):
                    if (part.id, index) not in occupied:
                        combo.addItem(
                            f"{part.id}[{index}] · {'Flex' if part.flex else part.definition_id}",
                            (str(part.id), index),
                        )
            self.form.addRow(label, combo)
            self.ends.append(combo)
        if self.ends[1].count() > 1:
            self.ends[1].setCurrentIndex(self.ends[1].count() - 1)
        self.flex = QCheckBox("Allow flex if sectional pieces do not fit")
        self.form.addRow(self.flex)
        self.confirmed = None
        for combo in self.ends:
            combo.currentIndexChanged.connect(self.invalidate)
        self.flex.toggled.connect(self.invalidate)
        self.invalidate()

    def invalidate(self):
        self.confirmed = None
        self.canvas.new_ids.clear()
        self.canvas.set_plan(self.original)
        self.summary.setText("Select the open ends and preview the connection.")
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(False)

    def draft(self):
        """Preview the indexed joints, pieces and available elevation constraints."""
        refs = []
        for combo in self.ends:
            if combo.currentData() is None:
                raise ValueError("The layout has no open connectors.")
            key, index = combo.currentData()
            refs.append((int(key), index))
        ed = self.window.editor
        plan = propose(ed, *refs, self.flex.isChecked())
        added = plan.parts[len(self.original.parts) :]
        self.canvas.new_ids = {p.id for p in added}

        def label(p, i):
            # Suppress sub-picometre roundoff from rotating an axial catalog section.
            x, y = (round(value, 12) for value in p.connectors[i])
            return f"{p.id}[{i}] ({measure(x, self.unit)}, {measure(y, self.unit)}) {p.headings[i]:.6g}°"

        endpoints = [(ed.part(key), i) for key, i in refs]
        info = [" → ".join(label(p, i) for p, i in endpoints)]
        for p in added:
            description = f"Flex · {flex_summary(p, self.unit)}" if p.flex else p.definition_id
            info.append(f"{description} · {label(p, 0)} / {label(p, 1)}")
        if not added:
            info.append("Direct joint")
        heights = endpoint_heights(self.original)
        levels = [measure(heights.get((p.id, p.connectors[i])), self.unit) for p, i in endpoints]
        info.append(f"Start / destination railhead: {' / '.join(levels)}")
        self.confirmed = plan
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setEnabled(True)
        return plan, "\n".join(info)

    def commit(self):
        if self.confirmed is not None:
            self.window.editor.apply_proposal(self.original, self.confirmed)
            self.window.refresh_edit()
            self.accept()
