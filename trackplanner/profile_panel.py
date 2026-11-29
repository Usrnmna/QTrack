"""Qt elevation workshop. All saved dimensions and clearance calculations use the portable model."""

from dataclasses import replace

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDockWidget,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from . import annotations
from . import elevation as el
from .appearance import drawing_colors
from .gui_icons import action_icon
from .editor_help import editor_text
from .editing import EditFailure
from .length_input import LengthInput
from .units import editable_length_text, length_text, parse_length


def measure(value, unit):
    """Format a known meter value in the active unit, preserving unknown measurements."""
    return "unknown" if value is None else f"{length_text(value, unit)} {unit}"


def grade_text(profile, run, unit):
    """Show a dimensionless percent together with a rise in the user's measurement system."""
    grade = profile.grade(run)
    per, ratio = ("ft", 0.3048) if unit in ("in", "ft") else ("m", 1.0)
    rise_unit = "in" if per == "ft" else "mm"
    return (
        f"{grade:+.6g}%   ·   {measure(grade * ratio / 100, rise_unit)} per {per}   ·   "
        f"Rise {measure(profile.end_z - profile.start_z, unit)}   ·   Run {measure(run, unit)}"
    )


def button(layout, label, callback):
    """Place and connect a Qt push button; return it for availability updates."""
    b = QPushButton(label)
    b.clicked.connect(callback)
    layout.addWidget(b)
    return b


class RouteDialog(QDialog):
    """Choose directed sections from one layout snapshot using recorded joint continuations."""

    def __init__(self, window, legs=()):
        super().__init__(window)
        self.plan = window.canvas.plan
        self.paths = el.directed_paths(self.plan)
        self.selected = window.canvas.selected
        self.names = {p.id: ("Flex track" if p.flex else window.browser.definitions[p.definition_id].name) for p in self.plan.parts}
        self.legs = list(legs)
        self.resize(510, 360)
        layout = QVBoxLayout(self)
        self.routes = QListWidget()
        layout.addWidget(self.routes)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.next = QComboBox()
        row.addWidget(self.next, 1)
        self.add = button(row, editor_text("Add section"), self.append)
        self.back = button(row, editor_text("Remove last"), self.pop)
        self.routes.setAccessibleName(editor_text("Chosen route"))
        self.next.setAccessibleName(editor_text("Directed section"))

    def leg_label(self, leg):
        """Identify the part and its entry and exit, including turnout branches."""
        key, entry, end = leg
        return f"{key} · {self.names[key]} · {entry} → {end}"

    def refresh(self):
        """Update the draft route and offer only connected continuations from its current end."""
        self.routes.clear()
        self.routes.addItems([self.leg_label(leg) for leg in self.legs])
        self.next.clear()
        for leg in el.continuations(self.plan, self.legs, self.paths):
            self.next.addItem(self.leg_label(leg), leg)
        if not self.legs:
            for i in range(self.next.count()):
                if self.next.itemData(i)[0] == self.selected:
                    self.next.setCurrentIndex(i)
                    break
        self.add.setEnabled(bool(self.next.count()))
        self.back.setEnabled(bool(self.legs))
        self.preview()

    def append(self):
        """Append the selected directed path before recalculating valid continuations."""
        self.legs.append(tuple(self.next.currentData()))
        self.refresh()

    def pop(self):
        """Remove the last draft leg without modifying the layout."""
        self.legs.pop()
        self.refresh()


class MeasureDialog(RouteDialog):
    """Inspect a temporary route and optionally pin a reading to an editable layout."""

    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle(editor_text("Measure track"))
        self.unit = window.units.currentData()
        self.summary = QLabel()
        self.layout().addWidget(self.summary)
        self.window = window
        row = QHBoxLayout()
        self.layout().addLayout(row)
        self.pin_direct = button(row, editor_text("Pin straight-line"), lambda: self.pin("direct"))
        self.pin_along = button(row, editor_text("Pin along track"), lambda: self.pin("along"))
        self.pin_direct.setVisible(window.editor is not None)
        self.pin_along.setVisible(window.editor is not None)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setText(editor_text("Close"))
        buttons.rejected.connect(self.reject)
        self.layout().addWidget(buttons)
        self.refresh()

    def pin(self, kind):
        """Save the chosen indexed branch while keeping the route available for the other reading."""
        ed = self.window.editor
        record = annotations.Pin(kind, tuple(self.legs))
        self.window.command(ed.set_annotations, ed.plan.labels, (*ed.plan.pins, record))
        self.preview()

    def preview(self):
        """Refresh both readings after adding or removing a section."""
        for widget, kind in ((self.pin_direct, "direct"), (self.pin_along, "along")):
            ed = self.window.editor
            widget.setEnabled(bool(self.legs and ed and annotations.Pin(kind, tuple(self.legs)) not in ed.plan.pins))
        if not self.legs:
            self.summary.setText(editor_text("Choose a direction and add the first section."))
            return
        run, direct = el.route_distances(self.plan, self.legs, self.paths)
        self.summary.setText(f"{editor_text('Along track')}   {measure(run, self.unit)}\n"
                             f"{editor_text('Straight-line')}   {measure(direct, self.unit)}")


class ProfileDialog(RouteDialog):
    """Build a directed chain exclusively from saved joints; apply the complete draft on acceptance."""

    def __init__(self, panel, profile):
        """Populate a draft from the selected profile or start with an empty route."""
        super().__init__(panel.window, profile.legs if profile else ())
        self.setWindowTitle("Railhead profile")
        self.panel, self.original = panel, profile
        layout = self.layout()
        form = QFormLayout()
        layout.insertLayout(0, form)
        self.name = QLineEdit(profile.name if profile else "")
        self.name.setPlaceholderText("e.g. West approach")
        form.addRow("Profile name", self.name)
        self.z = []
        for label, value in (
            ("Start railhead", profile.start_z if profile else 0),
            ("End railhead", profile.end_z if profile else 0),
        ):
            field = LengthInput()
            field.set_unit(panel.unit)
            field.setValue(value)
            self.z.append(field)
            form.addRow(f"{label} ({panel.unit})", field)
            field.valueChanged.connect(self.preview)
        self.summary = QLabel()
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.summary)
        layout.addWidget(self.error)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.commit)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.refresh()

    def draft(self):
        """Return a proposed profile retaining its existing structures for validation."""
        return el.Profile(
            self.name.text().strip(),
            tuple(self.legs),
            *(f.value() for f in self.z),
            self.original.structures if self.original else (),
        )

    def preview(self):
        """Display the grade for the current draft before committing either endpoint."""
        run = sum(self.paths[leg][-1][0] for leg in self.legs)
        self.summary.setText(
            grade_text(self.draft(), run, self.panel.unit)
            if run
            else "Choose a direction and add the first section."
        )

    def commit(self):
        """Keep the draft open with an actionable reason if route validation fails."""
        if self.panel.store(self.original, self.draft(), self.error):
            self.accept()


FIELDS = {
    "station": "Distance from route start",
    "span": "Length along route",
    "width": "Footprint width",
    "offset": "Side offset (+ left)",
    "base": "Base elevation",
    "bed": "Railhead to contact surface",
    "minimum": "Minimum support height",
    "maximum": "Maximum height (optional)",
    "thickness": "Deck thickness (optional)",
    "envelope": "Required vehicle height (optional)",
}


class StructureDialog(QDialog):
    """Edit a route-anchored support or deck, preserving blank optional measurements as unknown."""

    def __init__(self, panel, profile, index=None):
        """Initialize a measurement form from one saved structure or custom dimensions."""
        super().__init__(panel)
        self.panel, self.profile, self.index = panel, profile, index
        asset = profile.structures[index] if index is not None else el.Structure("Riser", 0)
        self.setWindowTitle("Structure dimensions")
        layout = QVBoxLayout(self)
        self.form = QFormLayout()
        layout.addLayout(self.form)
        self.kind = QComboBox()
        self.kind.addItems(el.KINDS)
        self.kind.setCurrentText(asset.kind)
        self.form.addRow("Structure", self.kind)
        self.fields = {}
        for key, label in FIELDS.items():
            val = getattr(asset, key)
            field = QLineEdit("" if val is None else editable_length_text(val, panel.unit))
            self.fields[key] = field
            self.form.addRow(label, field)
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        self.presets = QComboBox()
        self.form.addRow("Reuse measured support", self.presets)
        self.presets.activated.connect(self.use_support)
        for key in ("station", "base", "bed"):
            self.fields[key].textChanged.connect(self.match_supports)
        self.kind.currentTextChanged.connect(self.configure)
        self.configure()
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.commit)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def configure(self):
        """Show dimensions applicable to the contact surface, deck or adjacent station platform."""
        kind = self.kind.currentText()
        keys = {"station", "width"}
        if kind in el.SUPPORTS:
            keys.update(("bed", "base", "minimum", "maximum"))
        else:
            keys.update(("span", "thickness"))
            if kind == "Station platform":
                keys.update(("base", "offset", "envelope"))
            else:
                keys.add("bed")
            if kind in el.BRIDGES:
                keys.add("envelope")
        for key, field in self.fields.items():
            title = FIELDS[key]
            if kind == "Station platform":
                title = {
                    "base": "Platform top elevation",
                    "envelope": "Vehicle half-width (optional)",
                }.get(key, title)
            self.form.labelForField(field).setText(f"{title} ({self.panel.unit})")
            self.form.setRowVisible(field, key in keys)
        self.keys = keys
        self.match_supports()

    def match_supports(self):
        """Offer previously dimensioned supports of this contact type that reach the target height."""
        self.presets.clear()
        self.presets.addItem("Custom dimensions")
        kind = self.kind.currentText()
        self.form.setRowVisible(self.presets, kind in el.SUPPORTS)
        if kind not in el.SUPPORTS:
            return
        try:
            values = {
                k: parse_length(self.fields[k].text(), self.panel.unit)
                for k in ("station", "base", "bed")
            }
        except (ValueError, OverflowError):
            return
        if not 0 <= values["station"] <= self.panel.run + el.EPS:
            return
        known = set()
        for profile in self.panel.plan.profiles:
            for part in profile.structures:
                sizes = (part.minimum, part.maximum, part.width)
                if part.kind != kind or part.maximum is None or sizes in known:
                    continue
                height, ok = el.support_height(self.profile, self.panel.run, replace(part, **values))
                if ok:
                    known.add(sizes)
                    dims = [measure(v, self.panel.unit) for v in sizes]
                    self.presets.addItem(
                        f"{profile.name} · {dims[0]} – {dims[1]} · width {dims[2]}", sizes
                    )

    def use_support(self, index):
        """Copy the selected hardware dimensions while preserving this support's station and base."""
        sizes = self.presets.itemData(index)
        if sizes:
            for key, size in zip(("minimum", "maximum", "width"), sizes):
                self.fields[key].setText(editable_length_text(size, self.panel.unit))

    def commit(self):
        """Parse dimensions using the current unit; reject invalid text without changing the plan."""
        try:
            values = {}
            for key in self.keys:
                text = self.fields[key].text().strip()
                values[key] = (
                    None
                    if not text and key in ("thickness", "envelope", "maximum")
                    else parse_length(text, self.panel.unit)
                )
            asset = el.Structure(self.kind.currentText(), **values)
            assets = list(self.profile.structures)
            if self.index is None:
                assets.append(asset)
            else:
                assets[self.index] = asset
            updated = replace(self.profile, structures=tuple(assets))
            if self.panel.store(self.profile, updated, self.error):
                self.accept()
        except (ValueError, OverflowError) as exc:
            self.error.setText(str(exc))


class SideView(QWidget):
    """Draw an exaggerated side elevation with labeled railhead endpoints and crossing clearances."""

    def __init__(self, panel):
        """Create a read-only chart bound to the active workshop selection."""
        super().__init__()
        self.panel = panel
        self.setMinimumSize(235, 100)
        self.setAccessibleName("Route side profile")

    def paintEvent(self, event):
        """Map horizontal station and vertical elevation independently to the visible profile area."""
        p = QPainter(self)
        colors = drawing_colors(self.palette())
        p.fillRect(self.rect(), QColor(colors.chart))
        profile = self.panel.current()
        if not profile:
            return
        run, unit = self.panel.run, self.panel.unit
        heights = [0, profile.start_z, profile.end_z]
        lines = []
        for asset, hits in self.panel.analysis:
            s, t = asset.station, asset.station + asset.span
            top = profile.height(s, run) - asset.bed
            top_end = profile.height(t, run) - asset.bed
            if asset.kind in el.SUPPORTS:
                height, _ = el.support_height(profile, run, asset)
                if height is not None:
                    lines.append((s, asset.base, s, asset.base + height, colors.structure, 4))
            else:
                if asset.kind == "Station platform":
                    top = top_end = asset.base
                lines.append((s, top, t, top_end, colors.structure, 3))
                if asset.thickness is not None:
                    lines.append((s, top - asset.thickness, t, top_end - asset.thickness, colors.structure, 2))
            for loc, _, z, gap in hits:
                if z is not None:
                    lines.append((loc - 0.015 * run, z, loc + 0.015 * run, z, colors.crossing, 3))
                    if gap is not None:
                        lines.append((loc, z, loc, z + gap, colors.crossing, 1))
        for _, a, _, b, _, _ in lines:
            heights.extend((a, b))
        lo, hi = min(heights), max(heights)
        padding = max((hi - lo) * 0.12, 0.002)
        lo, hi = lo - padding, hi + padding

        def point(s, z):
            return QPointF(
                12 + s / run * (self.width() - 24),
                self.height() - 22 - (z - lo) / (hi - lo) * (self.height() - 46),
            )

        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        for s, a, t, b, color, width in [
            (0, 0, run, 0, colors.baseline, 1),
            *lines,
            (0, profile.start_z, run, profile.end_z, colors.grade, 2),
        ]:
            p.setPen(QPen(QColor(color), width))
            p.drawLine(point(s, a), point(t, b))
        p.setPen(QColor(colors.caption))
        p.drawText(8, 15, measure(profile.start_z, unit))
        end = measure(profile.end_z, unit)
        p.drawText(self.width() - 8 - p.fontMetrics().horizontalAdvance(end), 15, end)
        p.drawText(8, self.height() - 4, "0")
        length = measure(run, unit)
        p.drawText(
            self.width() - 8 - p.fontMetrics().horizontalAdvance(length), self.height() - 4, length
        )


class ElevationPanel(QDockWidget):
    """Own profile and structure controls, read-only inspection, and the live side-view projection."""

    def __init__(self, window):
        """Attach profile controls to the owning window and refresh when the dock is shown."""
        super().__init__("Elevation workshop", window)
        self.window = window
        self.plan = None
        self.unit = "mm"
        self.paths = {}
        self.analysis = []
        body = QWidget()
        layout = QVBoxLayout(body)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.profiles = QComboBox()
        self.profiles.setAccessibleName("Elevation profile")
        row.addWidget(self.profiles, 1)
        self.new = button(row, "Add profile…", lambda: self.profile_dialog(None))
        self.helix = button(row, "Design helix…", self.design_helix)
        self.new.setToolTip("Design a constant-grade ramp along connected track.")
        self.edit = button(row, "Edit…", lambda: self.profile_dialog(self.current()))
        self.remove = button(row, "Remove profile", self.remove_profile)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        layout.addWidget(self.summary)
        middle = QHBoxLayout()
        layout.addLayout(middle, 1)
        self.plot = SideView(self)
        middle.addWidget(self.plot, 1)
        self.assets = QListWidget()
        self.assets.setAccessibleName("Structures and clearances")
        self.assets.setWordWrap(True)
        middle.addWidget(self.assets, 1)
        bottom = QHBoxLayout()
        layout.addLayout(bottom)
        self.add = button(bottom, "Add structure…", lambda: self.asset_dialog(None))
        self.change = button(
            bottom, "Edit structure…", lambda: self.asset_dialog(self.assets.currentRow())
        )
        self.delete = button(bottom, "Remove structure", self.remove_asset)
        for control, symbol in (
            (self.new, "elevation"),
            (self.edit, "edit"),
            (self.remove, "remove"),
            (self.add, "structure"),
            (self.change, "edit"),
            (self.delete, "remove"),
        ):
            control.setIcon(action_icon(symbol))
        bottom.addStretch()
        self.setWidget(body)
        self.profiles.currentIndexChanged.connect(self.display)
        self.assets.currentRowChanged.connect(self.actions)
        self.visibilityChanged.connect(self.refresh)

    def current(self):
        """Resolve the currently selected profile against this immutable layout snapshot."""
        index = self.profiles.currentIndex()
        if self.plan and 0 <= index < len(self.plan.profiles):
            return self.plan.profiles[index]

    def refresh(self, *unused, select=None):
        """Rebuild lookup tables on plan or unit changes, preserving the selected named profile."""
        if not self.isVisible():
            self.window.canvas.highlight = None
            self.window.canvas.update()
            return
        name = select if select is not None else self.profiles.currentText()
        self.plan = self.window.canvas.plan
        self.unit = self.window.units.currentData()
        self.paths = el.directed_paths(self.plan) if self.plan else {}
        self.by_id = {p.id: p for p in self.plan.parts} if self.plan else {}
        self.profiles.blockSignals(True)
        self.profiles.clear()
        self.profiles.addItems([p.name for p in self.plan.profiles] if self.plan else [])
        self.profiles.setCurrentIndex(max(0, self.profiles.findText(name)))
        self.profiles.blockSignals(False)
        self.display()

    def actions(self, *unused):
        """Enable mutation only for an editable plan and an appropriate selection."""
        editing = self.window.editor is not None
        self.helix.setEnabled(editing)
        self.new.setEnabled(editing and bool(self.paths))
        for widget in (self.edit, self.remove, self.add):
            widget.setEnabled(editing and self.current() is not None)
        for widget in (self.change, self.delete):
            widget.setEnabled(editing and self.assets.currentRow() >= 0)

    def display(self, *unused):
        """Update profile metrics and dimensions from the same geometry used for the plan drawing."""
        profile = self.current()
        self.assets.clear()
        self.analysis = []
        if profile:
            self.run = sum(self.paths[l][-1][0] for l in profile.legs)
            title = "Per revolution · " if el.revolution(self.plan,profile,self.paths) else ""
            self.summary.setText(title + grade_text(profile, self.run, self.unit) + self.transitions(profile))
            for asset in profile.structures:
                hits = (
                    el.crossings(self.plan, profile, asset, self.paths)
                    if asset.kind in el.BRIDGES
                    else []
                )
                self.analysis.append((asset, hits))
                self.assets.addItem(self.asset_summary(profile, asset, hits))
        else:
            self.summary.setText(
                "Add a profile to set railhead heights along a connected route."
                if self.window.editor
                else "Edit a library plan to add an elevation profile."
            )
        self.actions()
        self.window.canvas.highlight = profile.name if profile else None
        self.window.canvas.update()
        self.plot.update()

    def transitions(self, profile):
        """Report the adjoining grades in the direction of travel at each profile endpoint."""
        joints = el.joint_map(self.plan)
        result = []
        for leg, index, label, direction in (
            (profile.legs[0], 1, "Approach", -1),
            (profile.legs[-1], 2, "Departure", 1),
        ):
            node = (leg[0], self.by_id[leg[0]].connectors[leg[index]])
            for other in self.plan.profiles:
                if other is profile:
                    continue
                for l, i, outward in ((other.legs[0], 1, 1), (other.legs[-1], 2, -1)):
                    end = (l[0], self.by_id[l[0]].connectors[l[i]])
                    if end in (node, joints.get(node)):
                        grade = other.grade(sum(self.paths[a][-1][0] for a in other.legs))
                        result.append(f"{label} {other.name} {direction * outward * grade:+.4g}%")
        return ("   ·   " + " / ".join(result)) if result else ""

    def asset_summary(self, profile, asset, hits):
        """Describe support fit, platform clearance, or each actual lower crossing and its margin."""
        fmt = lambda v: measure(v, self.unit)
        start = asset.station
        heading = f"{asset.kind} at {fmt(start)}"
        if asset.kind in el.SUPPORTS:
            height, ok = el.support_height(profile, self.run, asset)
            if ok is None:
                status = "unknown contact" if height is None else "maximum unknown"
            else:
                status = "within range" if ok else "outside range"
            return f"{heading} · required {fmt(height)} · {status}"
        top = (
            asset.base
            if asset.kind == "Station platform"
            else profile.height(start, self.run) - asset.bed
        )
        info = [
            heading,
            f"span {fmt(asset.span)}",
            f"top {fmt(top)}",
            f"underside {fmt(None if asset.thickness is None else top - asset.thickness)}",
        ]
        if asset.kind == "Station platform":
            side = abs(asset.offset) - asset.width / 2
            info.append(f"track center to near edge {fmt(side)}")
            if asset.envelope is not None:
                info.append(f"side margin {fmt(side - asset.envelope)}")
        if asset.kind in el.BRIDGES:
            if not hits:
                info.append("no lower track crossing")
            for station, leg, _, gap in hits:
                label = f"part {leg[0]} at {fmt(station)}: clearance {fmt(gap)}"
                if gap is None or asset.envelope is None:
                    label += " · margin unknown"
                else:
                    margin = gap - asset.envelope
                    label += f" · {'adequate' if margin >= -el.EPS else 'insufficient'} ({fmt(margin)})"
                info.append(label)
        return " · ".join(info)

    def store(self, original, updated, error=None):
        """Submit one undoable command; keep the draft and show the reason on failure."""
        profiles = [updated if p is original else p for p in self.plan.profiles]
        if original is None:
            profiles.append(updated)
        try:
            self.window.editor.set_profiles([p for p in profiles if p is not None])
        except EditFailure as exc:
            if error is not None:
                error.setText(str(exc))
            return False
        self.window.refresh_edit()
        self.refresh(select=updated.name if updated else None)
        return True

    def profile_dialog(self, profile):
        """Edit a local draft in a modal form while the route and camera remain visible behind it."""
        ProfileDialog(self, profile).exec()

    def design_helix(self):
        from .construction_panel import HelixDialog
        self.window.construction(HelixDialog)

    def asset_dialog(self, index):
        """Edit dimensions at a station in the selected profile."""
        StructureDialog(self, self.current(), index).exec()

    def remove_profile(self):
        """Remove the selected profile and its dependent supports as one undoable command."""
        self.store(self.current(), None)

    def remove_asset(self):
        """Remove the selected support or deck while retaining the track profile."""
        p = self.current()
        index = self.assets.currentRow()
        self.store(p, replace(p, structures=p.structures[:index] + p.structures[index + 1 :]))
