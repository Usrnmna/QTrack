"""Application-wide layout and catalog settings, applied through the desktop controls."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout,
    QLabel, QPushButton, QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
)

from .appearance import THEMES
from .placement import CAPTURE_PIXELS
from .editing import JointLimits
from .length_input import AngleInput, LengthInput

CHECK = Qt.CheckState
ROLE = Qt.ItemDataRole.UserRole


class Preferences(QDialog):
    """Edit saved session defaults independently of the layout and its undo history."""
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle("Preferences")
        self.resize(550, 540)
        self.window = window
        settings, browser = window.settings, window.browser
        layout = QVBoxLayout(self)
        pages = QTabWidget()
        layout.addWidget(pages)
        layout_page, catalog_page = QWidget(), QWidget()
        pages.addTab(layout_page, "Layout")
        pages.addTab(catalog_page, "Catalog")
        appearance = QWidget()
        pages.addTab(appearance, "Appearance")
        self.theme = QComboBox()
        self.theme.setAccessibleName("Theme")
        self.theme.addItems(THEMES)
        self.theme.setCurrentText(window.theme)
        self.theme.currentTextChanged.connect(window.set_theme)
        QFormLayout(appearance).addRow("&Theme", self.theme)
        form = QFormLayout(layout_page)
        self.units = QComboBox()
        self.units.addItems([window.units.itemText(i) for i in range(window.units.count())])
        self.units.setCurrentIndex(window.units.currentIndex())
        self.units.currentIndexChanged.connect(window.units.setCurrentIndex)
        window.units.currentIndexChanged.connect(self.units.setCurrentIndex)
        form.addRow("Measurement units", self.units)
        grid = QCheckBox("Show layout grid")
        grid.setChecked(window.grid.isChecked())
        grid.toggled.connect(window.grid.setChecked)
        window.grid.toggled.connect(grid.setChecked)
        form.addRow(grid)
        self.spacing = QComboBox()
        self.spacing.addItems(["Automatic", "Fixed"])
        self.spacing.setCurrentIndex(int(window.canvas.fixed_grid))
        form.addRow("Grid spacing", self.spacing)
        self.metric_grid = QDoubleSpinBox()
        self.imperial_grid = LengthInput(storage_unit="in")
        self.imperial_grid.set_unit("in")
        for field, label, unit, value in (
            (self.metric_grid, "Metric square size", "mm", window.canvas.metric_grid),
            (self.imperial_grid, "Imperial square size", "in", window.canvas.imperial_grid),
        ):
            if field is self.metric_grid:
                field.setDecimals(4)
            field.setRange(.0001, 1000000)
            field.setSuffix(" " + unit)
            field.setValue(value)
            field.setKeyboardTracking(False)
            field.setEnabled(window.canvas.fixed_grid)
            form.addRow(label, field)
            field.valueChanged.connect(self._grid_changed)
        self.spacing.currentIndexChanged.connect(self._grid_changed)
        self.sensitivity = QComboBox()
        self.sensitivity.addItems(CAPTURE_PIXELS)
        self.sensitivity.setCurrentText(window.sensitivity)
        self.sensitivity.currentTextChanged.connect(self._sensitivity_changed)
        form.addRow("Connector snap sensitivity", self.sensitivity)
        form.addRow(QLabel("Warn on Save or Export when a recorded joint exceeds either limit."))
        limits = window.joint_limits()
        row = QHBoxLayout()
        self.gap = LengthInput()
        self.gap.setAccessibleName("Maximum joint gap")
        self.gap.setMinimum(0)
        self.gap.setValue(limits.gap_m)
        self.gap_unit = QComboBox()
        self.gap_unit.addItems(["mm", "in"])
        default_unit = "in" if window.units.currentData() in ("in", "ft") else "mm"
        self.gap_unit.setCurrentText(settings.value("jointGapUnit", default_unit))
        self.gap_unit.currentTextChanged.connect(self._gap_unit)
        self._gap_unit(self.gap_unit.currentText())
        self.heading = AngleInput()
        self.heading.setDecimals(12)
        self.heading.setRange(0, 180)
        self.heading.setSingleStep(.01)
        self.heading.setKeyboardTracking(False)
        self.heading.setValue(limits.heading_deg)
        self.heading.setSuffix("°")
        row.addWidget(self.gap)
        row.addWidget(self.gap_unit)
        form.addRow("Maximum joint gap", row)
        form.addRow("Maximum heading error", self.heading)
        self.gap.valueChanged.connect(self._limits_changed)
        self.heading.valueChanged.connect(self._limits_changed)
        reset = QPushButton("Restore default joint limits")
        # Return commits the active numeric field. Reset requires explicit activation.
        reset.setAutoDefault(False)
        reset.clicked.connect(self._reset_limits)
        form.addRow(reset)

        catalog = QFormLayout(catalog_page)
        self.view = QComboBox()
        self.view.addItems(["Catalog list", "Type grid"])
        self.view.setCurrentIndex(browser.tabs.currentIndex())
        self.view.currentIndexChanged.connect(browser.tabs.setCurrentIndex)
        browser.tabs.currentChanged.connect(self.view.setCurrentIndex)
        catalog.addRow("Preferred catalog view", self.view)
        self.start_scale = QComboBox()
        self.start_scale.addItems([browser.scale.itemText(i) for i in range(browser.scale.count())])
        self.start_scale.setCurrentText(settings.value("startupScale", "Any scale"))
        self.start_scale.currentTextChanged.connect(lambda value: settings.setValue("startupScale", value))
        catalog.addRow("Default scale at startup", self.start_scale)
        self.systems = QTreeWidget()
        self.systems.setHeaderLabels(["Included brands and track systems"])
        catalog.addRow(self.systems)
        systems = {key.partition(".")[0]: d.system for key,d in browser.definitions.items()}
        groups = {}
        for key, system in sorted(systems.items(), key=lambda row: (row[1].brand,row[1].series,row[0])):
            if system.brand_id not in groups:
                parent = QTreeWidgetItem(self.systems, [system.brand])
                parent.setData(0, ROLE, system.brand_id)
                groups[system.brand_id] = parent
            parent = groups[system.brand_id]
            child = QTreeWidgetItem(parent, [f"{system.series} · {system.scale} · {system.electrical_group}"])
            child.setData(0, ROLE, key)
            child.setCheckState(0, CHECK.Checked if (system.brand_id not in browser.excluded_brands
                                                    and key not in browser.excluded_systems) else CHECK.Unchecked)
        for parent in groups.values():
            self._update_parent(parent)
        self.systems.itemChanged.connect(self._inclusion_changed)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.button(QDialogButtonBox.StandardButton.Close).setAutoDefault(False)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _grid_changed(self):
        """Persist both physical square sizes independently of the current display unit."""
        canvas, settings = self.window.canvas, self.window.settings
        canvas.fixed_grid = self.spacing.currentIndex() == 1
        for field in (self.metric_grid, self.imperial_grid):
            field.setEnabled(canvas.fixed_grid)
        canvas.metric_grid = self.metric_grid.value()
        canvas.imperial_grid = self.imperial_grid.value()
        settings.setValue("fixedGrid", canvas.fixed_grid)
        settings.setValue("metricGridMM", canvas.metric_grid)
        settings.setValue("imperialGridIn", canvas.imperial_grid)
        canvas.update()

    def _sensitivity_changed(self, value):
        self.window.sensitivity = value
        self.window.settings.setValue("snapSensitivity", value)

    def _gap_unit(self, unit):
        """Change the gap editor's display while retaining its meter-valued threshold."""
        self.gap.set_unit(unit)
        self.gap.setSingleStep(.0001)
        self.window.settings.setValue("jointGapUnit", unit)

    def _limits_changed(self):
        settings = self.window.settings
        settings.setValue("jointGapMeters", self.gap.value())
        settings.setValue("jointHeadingDegrees", self.heading.value())
        self.window._clear_joint_error()

    def _reset_limits(self):
        self.gap.setValue(JointLimits().gap_m)
        self.heading.setValue(JointLimits().heading_deg)

    @staticmethod
    def _update_parent(parent):
        states = {parent.child(i).checkState(0) for i in range(parent.childCount())}
        parent.setCheckState(0, states.pop() if len(states) == 1 else CHECK.PartiallyChecked)

    def _inclusion_changed(self, item, column):
        """Preserve whole-brand exclusions, including future systems in an omitted brand."""
        browser = self.window.browser
        parent = item.parent() or item
        brand = parent.data(0, ROLE)
        self.systems.blockSignals(True)
        if item is parent:
            exclude = item.checkState(0) == CHECK.Unchecked
            if exclude:
                browser.excluded_brands.add(brand)
            else:
                browser.excluded_brands.discard(brand)
            for i in range(parent.childCount()):
                child = parent.child(i)
                browser.excluded_systems.discard(child.data(0, ROLE))
                child.setCheckState(0, CHECK.Unchecked if exclude else CHECK.Checked)
        else:
            browser.excluded_brands.discard(brand)
            for i in range(parent.childCount()):
                child = parent.child(i)
                key = child.data(0, ROLE)
                if child.checkState(0) == CHECK.Checked:
                    browser.excluded_systems.discard(key)
                else:
                    browser.excluded_systems.add(key)
        self._update_parent(parent)
        self.systems.blockSignals(False)
        self.window.settings.setValue("excludedBrands", sorted(browser.excluded_brands))
        self.window.settings.setValue("excludedSystems", sorted(browser.excluded_systems))
        browser._circuits()
