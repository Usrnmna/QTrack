"""Qt controls for a single editing session. Geometry and history live in Editor."""

from PySide6.QtCore import QSize
from PySide6.QtWidgets import (
    QComboBox,
    QDockWidget,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


from .gui_icons import action_icon
from .length_input import AngleInput, LengthInput
from .units import editable_length_text, length_text, parse_length


def placed_label(part, definitions, unit):
    """Describe the actual installed shape using its true material length for flex."""
    if part.flex:
        return f"Flex · {length_text(part.paths[0].samples[-1][0],unit)} {unit}"
    return definitions[part.definition_id].label(unit)


class EditorPanel(QDockWidget):
    """Choose catalog tracks, exact poses and indexed joints, keeping stable IDs as item data."""

    def __init__(self, window):
        """Bind the dock’s catalog, pose and joint controls to the owning main window."""
        super().__init__("Layout editor", window)
        self.window = window
        body = QWidget()
        layout = QVBoxLayout(body)
        self.scale = QComboBox()
        self.scale.addItems([window.browser.scale.itemText(i) for i in range(window.browser.scale.count())])
        self.scale.currentTextChanged.connect(window.browser.scale.setCurrentText)
        layout.addWidget(QLabel("Scale"))
        layout.addWidget(self.scale)
        self.circuit = QComboBox()
        self.circuit.setAccessibleName("Track circuit")
        self.circuit.currentTextChanged.connect(window.browser.circuit.setCurrentText)
        layout.addWidget(QLabel("Circuit"))
        layout.addWidget(self.circuit)
        self.browse = self._button(layout, "Browse track catalog…", lambda: window.catalog_action.setChecked(True))
        self.catalog = QComboBox()
        self.catalog.setAccessibleName("Compatible track")
        self.catalog.setIconSize(QSize(54, 28))
        self.catalog.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        layout.addWidget(QLabel("Available track"))
        layout.addWidget(self.catalog)
        self.place = QPushButton(action_icon("place"),"Place on canvas…")
        self.place.setCheckable(True)
        self.place.toggled.connect(self._placement)
        layout.addWidget(self.place)
        self.parts = QComboBox()
        self.parts.currentIndexChanged.connect(self._choose_part)
        layout.addWidget(QLabel("Selected part"))
        layout.addWidget(self.parts)
        self.selection_info = QLabel()
        self.selection_info.setWordWrap(True)
        layout.addWidget(self.selection_info)
        form = QFormLayout()
        self.x, self.y = LengthInput(), LengthInput()
        self.xlabel, self.ylabel = QLabel(), QLabel()
        form.addRow(self.xlabel, self.x)
        form.addRow(self.ylabel, self.y)
        self.angle = AngleInput()
        self.angle.setDecimals(10)
        self.angle.setRange(-1e6, 1e6)
        self.angle.setSingleStep(5)
        form.addRow("Rotation (°)", self.angle)
        layout.addLayout(form)
        self.pose = self._button(layout, "Apply pose", self.apply_pose)
        hint = QLabel(
            "Moving or rotating a part carries its connected group. Drag a track to move it."
        )
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.moving, self.fixed = QComboBox(), QComboBox()
        for label, box in (
            ("Moving connector", self.moving),
            ("Fixed part and connector", self.fixed),
        ):
            layout.addWidget(QLabel(label))
            layout.addWidget(box)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.moving.currentIndexChanged.connect(self._choose_connector)
        self.connect_button = self._button(row, "Snap and join", self.join)
        self.disconnect_button = self._button(row, "Disconnect", self.disconnect)
        self.boundary = self._button(layout, "Edit boundary…", self.edit_boundary)
        for control,symbol in ((self.browse,"grid"),(self.connect_button,"join"),(self.pose,"apply"),
                               (self.boundary,"edit")):
            control.setIcon(action_icon(symbol))
        layout.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        self.setWidget(scroll)
        self.set_unit(window.browser.unit)

    def set_unit(self, unit):
        """Update coordinate labels and inputs without committing a plan edit."""
        self.x.set_unit(unit)
        self.y.set_unit(unit)
        self.xlabel.setText(f"X ({unit})")
        self.ylabel.setText(f"Y ({unit})")
        ed = self.window.editor
        if ed:
            for i in range(1, self.parts.count()):
                part = ed.part(int(self.parts.itemData(i)))
                self.parts.setItemText(i, f"{part.id} · {placed_label(part,ed.definitions,unit)}")
            self._targets()

    @staticmethod
    def _button(layout, text, callback):
        """Append a push button to its layout and bind its clicked signal."""
        button = QPushButton(text)
        button.clicked.connect(callback)
        layout.addWidget(button)
        return button

    def _placement(self, checked):
        """Arm or cancel a single canvas placement and display the active gesture."""
        self.window.canvas.placing = checked
        if checked:
            self.window.pasting = None
            self.window.statusBar().showMessage(
                "Click the track center on the canvas. Escape cancels placement."
            )

    def refresh(self):
        """Rebuild the controls from the editor's current history entry without recording a pick."""
        ed = self.window.editor
        selected = next(iter(ed.selection.keys), None)
        self.parts.blockSignals(True)
        self.parts.clear()
        self.parts.addItem("No track selected", None)
        for p in ed.plan.parts:
            self.parts.addItem(f"{p.id} · {placed_label(p,ed.definitions,self.window.browser.unit)}", str(p.id))
        index = self.parts.findData(str(selected)) if selected is not None else -1
        self.parts.setCurrentIndex(max(0, index))
        self.parts.blockSignals(False)
        self._selection()

    def selected_id(self):
        """Qt integer item data is 64-bit. Keep portable JSON identities as decimal text."""
        value = self.parts.currentData()
        return int(value) if value is not None else None

    def _choose_part(self):
        """Treat a part chosen in the workshop the same way as a deliberate canvas pick."""
        key = self.selected_id()
        self.window.choose_sections(() if key is None else (key,))

    def _choose_connector(self):
        """Keep the strand selected when choosing a connector on its primary part."""
        ed = self.window.editor
        if ed:
            self.window.choose_sections(ed.selection.keys, self.moving.currentData())

    def _selection(self):
        """Populate pose and connector fields for the selected stable ID, preferring a free endpoint."""
        ed, key = self.window.editor, self.selected_id()
        old_end = ed.selection.connector
        self.window.canvas.selection_keys = frozenset(ed.selection.keys)
        self.window.canvas.selected = key
        count = len(ed.selection.keys)
        locked = len(self.window.canvas.selection_keys & ed.plan.locked)
        self.selection_info.setText(f"{count} selected · {locked} locked")
        self.window.canvas.update()
        self.moving.blockSignals(True)
        self.moving.clear()
        self.window.reshape_action.setEnabled(bool(ed and key is not None and ed.part(key).flex))
        self.pose.setEnabled(key is not None)
        if ed and key is not None:
            p = ed.part(key)
            self.x.setValue(p.center[0])
            self.y.setValue(p.center[1])
            self.angle.setValue(p.degrees if abs(p.degrees) <= self.angle.maximum() else p.degrees % 360)
            self.displayed_pose = (self.x.value(), self.y.value(), self.angle.value())
            used = ed.occupied()
            for i in range(len(p.connectors)):
                self.moving.addItem(f"{i} · joined" if (key, i) in used else str(i), i)
            first_free = next((i for i in range(len(p.connectors)) if (key, i) not in used), 0)
            self.moving.setCurrentIndex(old_end if old_end is not None else first_free)
        self.moving.blockSignals(False)
        self._targets()

    def _targets(self):
        """Update both browsing surfaces and the existing-part snap menu for the selected node."""
        window = self.window
        ed, key, index = window.editor, self.selected_id(), self.moving.currentData()
        old_fixed = self.fixed.currentData()
        self.fixed.clear()
        interface, description, occupied = None, "", False
        if ed and key is not None and index is not None:
            selected = ed.definitions[ed.part(key).definition_id]
            interface = selected.interface(index)
            occupied = (key, index) in ed.occupied()
            description = f"{'Flex track' if ed.part(key).flex else selected.name} {key} · Connector {index}"
            if occupied:
                description += " is joined. Choose a free connector to add track."
            for part, target in ed.join_targets((key, index)):
                name = placed_label(part,ed.definitions,window.browser.unit)
                self.fixed.addItem(f"{part.id} · {name} [{target}]", (str(part.id), target))
        if old_fixed is not None:
            self.fixed.setCurrentIndex(next((i for i in range(self.fixed.count())
                                             if self.fixed.itemData(i) == old_fixed), 0))
        self.connect_button.setEnabled(bool(self.fixed.count()))
        self.disconnect_button.setEnabled(occupied)
        window.canvas.selected_connector = index
        window.canvas.update()
        if ed and ed.selection.filter_catalog:
            window.browser.set_context(interface, description, not occupied, True)
        else:
            window.browser.set_context(None, "", True, ed is not None)
        self.sync_catalog()

    def sync_catalog(self):
        """Keep quick placement and the detailed browser on the same scale and endpoint."""
        browser = self.window.browser
        self.scale.blockSignals(True)
        self.scale.setCurrentText(browser.scale.currentText())
        self.scale.setEnabled(browser.system is None)
        self.scale.blockSignals(False)
        self.circuit.blockSignals(True)
        self.circuit.clear()
        self.circuit.addItems([browser.circuit.itemText(i) for i in range(browser.circuit.count())])
        self.circuit.setCurrentText(browser.circuit.currentText())
        self.circuit.setEnabled(browser.circuit.isEnabled())
        self.circuit.blockSignals(False)
        old = self.catalog.currentData()
        self.catalog.clear()
        for key, track in sorted(browser.candidates(), key=lambda row: (row[1].category, row[1].name, row[1].size_m)):
            self.catalog.addItem(browser.icons[key], f"{track.label(browser.unit)} · {track.system.series}", key)
        self.catalog.setCurrentIndex(max(0, self.catalog.findData(old)))
        self.place.setEnabled(bool(self.catalog.count()))
        if old != self.catalog.currentData() or not self.catalog.count():
            self.place.setChecked(False)

    def apply_pose(self):
        """Apply all numeric pose fields in one command."""
        p = self.window.editor.part(self.selected_id())
        # Spin boxes round to display precision. Keep untouched source fields exact.
        x, y, angle = (
            old if field.value() == displayed else field.value()
            for old, displayed, field in zip(
                (*p.center, p.degrees), self.displayed_pose, (self.x, self.y, self.angle)
            )
        )
        self.window.command(self.window.editor.transform, p.id, (x, y), angle)

    def join(self):
        """Snap the selected part's group to the fixed indexed connector."""
        target = self.fixed.currentData()
        if target is None:
            return
        key, index = target
        self.window.command(
            self.window.editor.connect,
            (self.selected_id(), self.moving.currentData()),
            (int(key), index),
        )

    def disconnect(self):
        """Submit the selected indexed endpoint to the editor as one reversible command."""
        self.window.command(
            self.window.editor.disconnect, (self.selected_id(), self.moving.currentData())
        )

    def edit_boundary(self):
        """Accept meter pairs in perimeter order, then validate the whole edit before publishing."""
        ed = self.window.editor
        unit = self.window.browser.unit
        originals = [[editable_length_text(v, unit) for v in pt] for pt in ed.plan.boundary]
        value = "\n".join(", ".join(pt) for pt in originals)
        while True:
            value, ok = QInputDialog.getMultiLineText(
                self,
                "Edit boundary",
                f"Corners in perimeter order, one x, y pair per line ({unit}; explicit units accepted)",
                value,
            )
            if not ok:
                return
            try:
                points = []
                for row, line in enumerate(line for line in value.splitlines() if line.strip()):
                    fields = [v.strip() for v in line.split(",")]
                    if len(fields) != 2:
                        raise ValueError(f"Corner {row+1} needs an X and a Y separated by a comma.")
                    # Keep unedited coordinates exact across display rounding and unit conversion.
                    points.append(tuple(ed.plan.boundary[row][i]
                                  if row < len(originals) and v == originals[row][i]
                                  else parse_length(v, unit) for i, v in enumerate(fields)))
                ed.set_boundary(points)
            except ValueError as exc:
                QMessageBox.warning(self, "Invalid boundary", str(exc))
                continue
            self.window.refresh_edit()
            return
