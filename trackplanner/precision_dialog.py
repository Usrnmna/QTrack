"""Layout-session inputs for optional precision checks."""
from math import isfinite

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView,
    QLabel, QLineEdit, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout,
)

from .precision_geometry import Footprint, PrecisionOptions
from .units import editable_length_text, parse_length


class PrecisionDialog(QDialog):
    """Edit local inspection settings without adding track, changing a plan or its history."""

    def __init__(self, parent, options, unit):
        super().__init__(parent)
        self.unit = unit
        self._options = options
        self.setWindowTitle("Precision settings")
        self.minimum = QLineEdit(self._length_text(options.minimum_radius))
        self.minimum.setPlaceholderText("Optional")
        form = QFormLayout()
        form.addRow(f"Minimum &flex radius ({unit})", self.minimum)
        self.table = QTableWidget(0, 8)
        self.table.setAccessibleName("Fixed footprints")
        self.table.setHorizontalHeaderLabels((
            "Type", "Name", "Center X", "Center Y", "Length / Ø", "Thickness", "Angle (°)", "Min. track gap"))
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setStretchLastSection(True)
        for asset in options.footprints:
            self._add_row(asset)
        add_backdrop = QPushButton("Add &backdrop")
        add_table = QPushButton("Add &turntable")
        remove = QPushButton("&Remove selected")
        add_backdrop.clicked.connect(lambda: self.add_footprint("Backdrop"))
        add_table.clicked.connect(lambda: self.add_footprint("Fixed turntable"))
        remove.clicked.connect(self._remove_rows)
        row = QHBoxLayout()
        for button in (add_backdrop, add_table, remove):
            row.addWidget(button)
        row.addStretch()
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        self.error = QLabel()
        self.error.setWordWrap(True)
        self.error.hide()
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        note = QLabel(f"Fixed footprints use board coordinates in {unit}. Enter the panel length and thickness "
                      "or the turntable’s outer diameter before cutting its hole. Measure the minimum gap from the footprint edge "
                      "to the trackbed. Leave unknown dimensions blank.")
        note.setWordWrap(True)
        layout.addWidget(note)
        layout.addWidget(self.table)
        layout.addLayout(row)
        layout.addWidget(self.error)
        layout.addWidget(buttons)
        self.resize(820, 380)

    def _length_text(self, value):
        """Show optional lengths in the current display unit and retain parseable fractions."""
        return "" if value is None else editable_length_text(value, self.unit, 17)

    def _add_row(self, asset):
        """Append editable dimensions and retain exact original values for untouched cells."""
        row = self.table.rowCount()
        self.table.insertRow(row)
        values = (asset.kind, asset.name, *asset.center, asset.size, asset.depth, asset.degrees, asset.clearance)
        for column, value in enumerate(values):
            if column < 2:
                text = value
            elif column == 6:
                text = str(value)
            else:
                text = self._length_text(value)
            item = QTableWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole, (text, value))
            if column == 0 or (asset.kind == "Fixed turntable" and column in (5,6)):
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                if column:
                    item.setText("—")
            self.table.setItem(row, column, item)
        return row

    def add_footprint(self, kind):
        """Start a named reservation at board origin with unknown sizes and required clearance."""
        used = {self.table.item(i, 1).text() for i in range(self.table.rowCount())}
        serial = 1
        while f"{kind} {serial}" in used:
            serial += 1
        asset = Footprint(kind, f"{kind} {serial}", (0, 0), None)
        row = self._add_row(asset)
        self.table.setCurrentCell(row, 1)

    def _remove_rows(self):
        """Drop selected reservations from the draft; Cancel still restores the original settings."""
        selected = self.table.selectionModel().selectedRows()
        for row in sorted((index.row() for index in selected), reverse=True):
            self.table.removeRow(row)

    def _length(self, text, name, *, positive=False, allow_negative=False, optional=True):
        """Parse an optional or required finite length, reporting errors in the same dialog."""
        if not text.strip() and optional:
            return None
        try:
            value = parse_length(text, self.unit)
        except (ValueError, OverflowError) as exc:
            raise ValueError(f"{name} requires a length in {self.unit} or an explicit unit.") from exc
        if abs(value) > 1e9 or (positive and value <= 0) or (not allow_negative and value < 0):
            raise ValueError(f"Check the value for {name}.")
        return value

    def _asset(self, row):
        """Read a single draft row in world metres; missing dimensions remain unknown."""
        cells = [self.table.item(row, col) for col in range(self.table.columnCount())]
        kind, name = cells[0].text(), cells[1].text().strip()
        if not name:
            raise ValueError("Give every footprint a name.")

        def field(column, **kwargs):
            cell = cells[column]
            original, value = cell.data(Qt.ItemDataRole.UserRole)
            if original == cell.text():
                return value
            return self._length(cell.text(), f"{name} – {self.table.horizontalHeaderItem(column).text()}", **kwargs)

        x, y = (field(c, allow_negative=True, optional=False) for c in (2,3))
        depth, angle = None, 0.
        if kind == "Backdrop":
            depth = field(5, positive=True)
            try:
                angle = float(cells[6].text().strip())
            except ValueError as exc:
                raise ValueError(f"Enter a degree angle for {name}.") from exc
            if not isfinite(angle) or abs(angle) > 360:
                raise ValueError(f"Enter an angle between −360° and 360° for {name}.")
        return Footprint(kind, name, (x,y), field(4, positive=True), depth, angle, field(7))

    def accept(self):
        """Publish the draft only after all rows parse and all reservation names are distinct."""
        try:
            original = self._options.minimum_radius
            radius = (original if self.minimum.text() == self._length_text(original) else
                      self._length(self.minimum.text(), "minimum flex radius", positive=True))
            footprints = tuple(self._asset(i) for i in range(self.table.rowCount()))
            if len({asset.name.casefold() for asset in footprints}) != len(footprints):
                raise ValueError("Give every footprint a different name.")
        except ValueError as exc:
            self.error.setText(str(exc))
            self.error.show()
            return
        self._options = PrecisionOptions(radius, footprints)
        super().accept()

    def options(self):
        """Return the last accepted values, or the original settings when cancelled."""
        return self._options
