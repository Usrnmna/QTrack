"""Desktop boundary: local file selection, transactional Open and Qt lifetime."""
import json
from pathlib import Path
import sys

from . import DISPLAY_NAME

from PySide6.QtCore import QEvent, QSize, Qt, QStandardPaths, QSettings
from PySide6.QtGui import QAction, QKeySequence
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDockWidget, QFileDialog, QHBoxLayout, QHeaderView, QInputDialog, QLabel,
    QDialog, QDialogButtonBox, QListWidget, QListWidgetItem, QSplitter, QMainWindow, QMessageBox, QPushButton, QTreeWidget, QTreeWidgetItem, QStackedWidget, QVBoxLayout, QWidget,
)

from .appearance import THEMES, apply_theme
from .annotation_panel import AnnotationDialog, TracingDialog
from .canvas import LayoutCanvas
from .construction_panel import BoardDialog, FlexDialog, GapDialog
from .catalog import active_catalog
from .catalog_browser import CatalogBrowser, ROLE
from .editing import Editor, EditFailure, JointAlignmentError, empty_layout, quantities, serialize, write_atomic
from .plan_inspection import install as install_plan_inspection
from .placement import CAPTURE_PIXELS, preview as placement_preview
from .preferences import Preferences
from .reference_panel import show_references
from .stock_panel import StockDialog
from .editing import JointLimits
from .gui_icons import action_icon
from .editor_panel import EditorPanel
from .profile_panel import ElevationPanel, MeasureDialog
from .importer import ImportFailure, parse_plan, read_export
from .library import LibraryFailure, PlanLibrary
from .library_panel import LibraryDock
from .editor_help import editor_text
from .practice import PracticeDock, show_editor_help
from .units import UNIT_NAMES, length_text


class MainWindow(QMainWindow):
    """Native editor with separate read-only inspection and durable library workflows."""

    def __init__(self, data_dir=None):
        """Wire the catalog, canvas and docks. An optional data directory isolates plans and preferences."""
        settings = (QSettings(str(Path(data_dir) / "display.ini"), QSettings.Format.IniFormat)
                    if data_dir else QSettings(QSettings.Format.IniFormat, QSettings.Scope.UserScope,
                                               "TrackPlanner", "display"))
        theme = settings.value("theme", "System")
        if theme not in THEMES:
            theme = "System"
        apply_theme(theme)
        super().__init__()
        self.settings = settings
        self.theme = theme
        self.setWindowTitle(DISPLAY_NAME)
        self.resize(1000, 680)
        self.canvas = LayoutCanvas()
        try:
            catalog = active_catalog()
            definitions = {key: d for lib in catalog.libraries.values() for key, d in lib.items()}
            status, detail = f"Catalog · {catalog.backend}", f"{catalog.path}\n{catalog.diagnostic}"
        except ValueError as exc:
            definitions, status, detail = {}, "Catalog unavailable", str(exc)
        self.browser = CatalogBrowser(definitions)
        self.pages = QStackedWidget()
        self.pages.addWidget(self.browser)
        self.pages.addWidget(self.canvas)
        self.workspace = QSplitter()
        self.workspace.setChildrenCollapsible(False)
        self.workspace.addWidget(self.pages)
        self.setCentralWidget(self.workspace)
        self.track_group = self.pasting = None
        toolbar = self.addToolBar("Plan")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(18,18))
        toolbar.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.catalog_action = toolbar.addAction(action_icon("grid"),"Track catalog")
        self.catalog_action.setCheckable(True)
        self.catalog_action.setChecked(True)
        self.catalog_action.toggled.connect(self._catalog_page)
        self.open_action = toolbar.addAction(action_icon("open"),"Open…", self.choose_file)
        self.open_action.setShortcut(QKeySequence.StandardKey.Open)
        self.import_action = toolbar.addAction(action_icon("import"),"Import to library…", self.choose_import)
        directory = data_dir or QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation)
        self.library = PlanLibrary(Path(directory))
        self.displayed_id = self.editor = self.source = None
        self.seen_sources = set()
        self.plan_name = ""
        self._build_library()
        toolbar.addAction(self.dock.toggleViewAction())
        toolbar.addSeparator()
        for label, shortcut, callback in (
            ("Fit to view", "F", self.canvas.fit_view),
            ("Zoom in", QKeySequence.StandardKey.ZoomIn, lambda: self.canvas.zoom(1.25)),
            ("Zoom out", QKeySequence.StandardKey.ZoomOut, lambda: self.canvas.zoom(0.8)),
        ):
            symbol = {"Fit to view":"fit","Zoom in":"zoom-in","Zoom out":"zoom-out"}[label]
            action = QAction(action_icon(symbol),editor_text(label), self)
            action.setShortcut(shortcut)
            action.triggered.connect(callback)
            toolbar.addAction(action)
            if label == "Fit to view":
                self.fit_action = action
        toolbar.addSeparator()
        toolbar.addWidget(QLabel(editor_text("Units") + " "))
        self.units = QComboBox()
        self.units.setAccessibleName(editor_text("Measurement units"))
        for symbol, label in UNIT_NAMES.items():
            self.units.addItem(f"{editor_text(label)} ({symbol})", symbol)
        self.browser.excluded_brands = set(self.settings.value("excludedBrands", [], type=list))
        self.browser.excluded_systems = set(self.settings.value("excludedSystems", [], type=list))
        self.browser.scale.setCurrentText(self.settings.value("startupScale", "Any scale"))
        self.browser._circuits()
        self.browser.tabs.setCurrentIndex(1 if self.settings.value("typeGrid",False,type=bool) else 0)
        self.browser.tabs.currentChanged.connect(lambda index: self.settings.setValue("typeGrid",index==1))
        self.units.setCurrentIndex(max(0, self.units.findData(self.settings.value("lengthUnit", "mm"))))
        self.browser.set_unit(self.units.currentData())
        toolbar.addWidget(self.units)
        self.canvas.unit = self.units.currentData()
        self.grid = QCheckBox("Show grid")
        self.grid.setToolTip("Show a measurement grid anchored to the layout origin")
        self.grid.setChecked(self.settings.value("showGrid", False, type=bool))
        self.canvas.show_grid = self.grid.isChecked()
        self.grid.toggled.connect(self._toggle_grid)
        self.statusBar().addPermanentWidget(self.grid)
        self.grid.hide()
        self.pages.currentChanged.connect(lambda _: self.grid.setVisible(self.pages.currentWidget() == self.canvas))
        self.snap = QCheckBox("Snap to connectors")
        self.snap.setToolTip("Snap to connectors · Hold Shift to place without joining")
        self.snap.setChecked(self.settings.value("snapConnectors", True, type=bool))
        self.snap.toggled.connect(lambda enabled: self.settings.setValue("snapConnectors", enabled))
        self.statusBar().addPermanentWidget(self.snap)
        self.canvas.fixed_grid = self.settings.value("fixedGrid", False, type=bool)
        for key, field, default in (("metricGridMM", "metric_grid", 10.),
                                    ("imperialGridIn", "imperial_grid", .25)):
            value = self.settings.value(key, default, type=float)
            setattr(self.canvas, field, value if .0001 <= value <= 1_000_000 else default)
        self.sensitivity = self.settings.value("snapSensitivity", "Standard")
        if self.sensitivity not in CAPTURE_PIXELS:
            self.sensitivity = "Standard"
        self._drag_request = self._preview_key = self._proposal = None
        self._shift_down = False
        self.canvas.node_dragged.connect(self._node_drag)
        QApplication.instance().installEventFilter(self)
        self._build_editor()
        self._build_joint_diagnostic()
        self.browser.tabs.currentChanged.connect(self._arrange_catalog)
        for source in (self.browser.gallery, self.browser.tree):
            source.drag_cancelled.connect(self.cancel_placement)
            source.drag_position.connect(self._tile_drag)
        self.units.currentIndexChanged.connect(self._change_units)
        self.browser.filters_changed.connect(self.panel.sync_catalog)
        self.browser.clear_context.connect(self.clear_track_selection)
        self.browser.use_track.connect(self.choose_placement)
        self.browser.attach_track.connect(self.attach_track)
        self.catalog_status = QLabel(status)
        self.catalog_status.setToolTip(detail)
        self.statusBar().addPermanentWidget(self.catalog_status)
        self.summary = QLabel()
        self.statusBar().addPermanentWidget(self.summary)
        try:
            self.dock.populate(self.library.entries())
            self.dock.setVisible(bool(self.listing.topLevelItemCount()))
            if not self.listing.topLevelItemCount() and definitions:
                self._display(empty_layout(), "Untitled layout", None)
                self.start_edit(pristine=True)
                self.catalog_action.setChecked(True)
                self.statusBar().showMessage("Drag a catalog article onto the board")
        except LibraryFailure as exc:
            self.statusBar().showMessage(str(exc))

        install_plan_inspection(self)
        from .train_panel import TrainDock
        self.trains = TrainDock(self)
        self.practice = PracticeDock(self)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.practice)
        self.practice.hide()
        help_menu = self.menuBar().addMenu(editor_text("&Help"))
        practice_action = self.practice.toggleViewAction()
        practice_action.setShortcut("F1")
        help_menu.addAction(practice_action)
        self.editor_help_action = help_menu.addAction(editor_text("Editor commands…"),
                                                     lambda: show_editor_help(self))

    def _toggle_grid(self, checked):
        """Persist the display preference separately from the saved layout."""
        self.canvas.show_grid = checked
        self.settings.setValue("showGrid", checked)
        self.canvas.update()

    def _change_units(self):
        """Apply the display preference to both views. Layouts and undo history contain meters."""
        unit = self.units.currentData()
        self.settings.setValue("lengthUnit", unit)
        self.canvas.unit = unit
        if hasattr(self, "inspection") and self.inspection.checked_plan is not None:
            self.inspection.populate(self.inspection.results.currentRow())
        if hasattr(self, "trains") and self.trains.isVisible():
            self.trains.refresh()
        self.canvas.update()
        self.browser.set_unit(unit)
        self.panel.set_unit(unit)
        self.elevation.refresh()
        if self.canvas.plan:
            self._counts(self.canvas.plan)

    def _catalog_page(self, show):
        """Switch views without changing the plan, history, selection or camera."""
        if not show and self.canvas.plan is None:
            self.catalog_action.setChecked(True)
            return
        self._arrange_catalog()
        if show:
            self._restore_elevation = self.elevation.isVisible()
            self.elevation.hide()
        elif getattr(self,"_restore_elevation",False):
            self.elevation.show()
        self.elevation_action.setEnabled(not show and self.canvas.plan is not None)
        self.catalog_action.setText("Back to layout" if show and self.canvas.plan else "Track catalog")
        if self.editor is not None:
            self.panel.setVisible(not show)
            if show:
                self._restore_counts = self.parts_dock.isVisible()
                self.parts_dock.hide()
            else:
                self.parts_dock.setVisible(getattr(self, "_restore_counts", True))
        if show:
            self.panel.place.setChecked(False)

    def _arrange_catalog(self):
        """Keep either catalog view beside an editable plan and retain full-width inspection."""
        show = self.catalog_action.isChecked()
        side = bool(show and self.editor)
        if side:
            if self.pages.indexOf(self.browser) >= 0:
                self.pages.removeWidget(self.browser)
                self.workspace.insertWidget(0,self.browser)
                self.workspace.setSizes([max(330,self.width()//3),self.width()*2//3])
            self.pages.setCurrentWidget(self.canvas)
            self.browser.show()
        else:
            if self.pages.indexOf(self.browser) < 0:
                self.pages.insertWidget(0,self.browser)
            self.pages.setCurrentWidget(self.browser if show else self.canvas)
        self.grid.setVisible(self.pages.currentWidget() == self.canvas)
        self.elevation_action.setEnabled(self.canvas.plan is not None and not show)

    def cancel_placement(self):
        """Discard any temporary tile or paste gesture without adding an undo step."""
        self.pasting = None
        self.panel.place.setChecked(False)
        self.canvas.placing = False
        self.browser.gallery.cancel_drag()
        self.browser.tree.cancel_drag()
        self.canvas.node_drag = self.canvas.track_drag = None
        self._end_drag()

    def _end_drag(self):
        """Clear transient pointer, modifier and outline state at every gesture boundary."""
        if self._drag_request:
            self.statusBar().clearMessage()
            if self.browser.displayed_article != self.browser.selected_key():
                self.browser.show_article(self.browser.selected_key())
        self._drag_request = self._preview_key = self._proposal = None
        self._shift_down = False
        self.canvas.drop_preview = None
        self.canvas.preview_group = self.canvas.proposed_joints = ()
        self.canvas.update()

    def eventFilter(self, watched, event):
        """Recompute the preview on Shift transitions even with a stationary pointer."""
        if self._drag_request and event.type() in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
            pressed = event.type() == QEvent.Type.KeyPress
            if event.key() == Qt.Key.Key_Shift and not event.isAutoRepeat() and pressed != self._shift_down:
                self._shift_down = pressed
                self._update_drag(*self._drag_request, False, Qt.KeyboardModifier.NoModifier)
        return super().eventFilter(watched, event)

    def _tile_drag(self, key, global_point, finished, modifiers, flipped):
        """Resolve the source row and route index to the effective catalog article for this drag."""
        if self.browser.selected_key() == key:
            index = self.browser.end.currentData()
            mirror = self.browser.definitions[key].mirror
            if flipped and mirror and index >= 0:
                key, indices = mirror
                index = indices[index]
            self._update_drag(key, index, None, global_point, finished, modifiers)

    def _node_drag(self, key, index, global_point, finished, modifiers):
        if self.editor:
            self._update_drag(self.editor.part(key).definition_id, index, key, global_point, finished, modifiers)

    def _update_drag(self, article, index, moving_id, global_point, finished, modifiers):
        """Use the same proposal for rendering and release in all three drag sources."""
        canvas = self.canvas
        point = canvas.mapFromGlobal(global_point)
        if not (self.editor and canvas.isVisible() and canvas.rect().contains(point)):
            self._end_drag()
            return
        self._drag_request = (article, index, moving_id, global_point)
        world = canvas.world_to_view().inverted()[0].map(point.toPointF())
        if modifiers & Qt.KeyboardModifier.ShiftModifier:
            self._shift_down = True
        magnetic = self.snap.isChecked() and not self._shift_down
        pixels = CAPTURE_PIXELS.get(self.sensitivity, CAPTURE_PIXELS["Standard"])
        try:
            preview_key = (self._drag_request, magnetic, pixels)
            if finished and self._preview_key == preview_key:
                proposal = self._proposal
            else:
                proposal = placement_preview(self.editor, article, index, (world.x(), world.y()),
                                             pixels / canvas.scale if magnetic else None, moving_id)
                self._preview_key, self._proposal = preview_key, proposal
            if finished:
                self.editor.apply_proposal(proposal.original, proposal.result)
                if moving_id is None:
                    self.editor.select((proposal.outlines[0].id,), record=False,
                                       filter_catalog=self.editor.selection.filter_catalog)
                elif moving_id not in self.editor.selection.keys:
                    self.editor.select((moving_id,), index, record=False)
                self._end_drag()
                self.refresh_edit()
                return
        except EditFailure as exc:
            self._end_drag()
            self.statusBar().showMessage(str(exc))
            return
        canvas.drop_preview = proposal.outlines[0], proposal.candidates
        canvas.preview_group = proposal.outlines
        canvas.proposed_joints = proposal.joints
        if proposal.joints:
            hint = "Release to close loop" if len(proposal.joints) > 1 else "Release to join"
        else:
            hint = "Release to place freely"
        if moving_id is None and self.browser.definitions[article].mirror:
            if self.browser.displayed_article != article:
                self.browser.show_article(article)
            number = self.browser.definitions[article].number
            hint = self.tr("{number} · connector {index} · {hint}").format(number=number, index=index, hint=hint)
        if self.snap.isChecked():
            hint += " · Hold Shift to place without joining"
        self.statusBar().showMessage(hint)
        canvas.update()

    def choose_placement(self, key):
        """Arm free placement from a leaf in the catalog using its stable exchange ID."""
        index = self.panel.catalog.findData(key)
        if self.editor and index >= 0:
            self.panel.catalog.setCurrentIndex(index)
            self.panel.place.setChecked(True)

    def attach_track(self, key, end):
        """Join the catalog choice to the current indexed endpoint as one editor gesture."""
        if self.editor and self.panel.selected_id() is not None:
            self.catalog_action.setChecked(False)
            self.command(self.editor.attach, key, end, (self.panel.selected_id(), self.panel.moving.currentData()))

    def _build_library(self):
        """Connect local project browsing to the existing open, rename and save workflows."""
        self.dock = LibraryDock(self)
        self.listing = self.dock.listing
        self.reopen_button, self.rename_button = self.dock.reopen, self.dock.rename
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.dock)

    def reopen_selected(self):
        """Revalidate saved bytes and change the canvas only on success."""
        items = self.listing.selectedItems()
        if items:
            key = items[0].data(0, Qt.ItemDataRole.UserRole)
            if not self.may_leave():
                return
            try:
                entry, plan = self.library.reopen(key)
            except (ImportFailure, LibraryFailure) as exc:
                self.statusBar().showMessage(f"Cannot reopen plan — {exc}")
                return
            self.dock.reveal(entry)
            self._display(plan, entry.name, entry.id)

    def choose_name(self):
        """Request a new library label. Cancel or a failed transaction retains the view."""
        items = self.listing.selectedItems()
        if not items:
            return
        item = items[0]
        name, accepted = QInputDialog.getText(self, "Rename plan", "Plan name", text=item.text(0))
        if accepted:
            try:
                entry = self.library.rename(item.data(0, Qt.ItemDataRole.UserRole), name)
            except LibraryFailure as exc:
                self.statusBar().showMessage(f"Cannot rename plan — {exc}")
                return
            self.dock.reveal(entry)
            if self.displayed_id == entry.id:
                self.plan_name = entry.name
                self._title()
            self.statusBar().showMessage(f"Renamed to {entry.name}")

    def choose_import(self):
        """Select a local export for validation and durable import."""
        self._pick_file("Import to library", self.import_file)

    def choose_file(self):
        """Open a Qt Widgets picker for local files. Cancel leaves the view intact."""
        self._pick_file("Open track plan", self.open_file)

    def _pick_file(self, title, callback):
        """Use the same in-process local picker for inspection and library import."""
        picker = QFileDialog(self)
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        picker.setWindowTitle(title)
        picker.setFileMode(QFileDialog.FileMode.ExistingFile)
        picker.setNameFilter("Track plans (*.trackapp *.trackplan);;All files (*)")
        picker.setSupportedSchemes(["file"])
        picker.fileSelected.connect(callback)
        picker.open()

    def open_file(self, filename):
        """Commit the replacement only after every geometry and joint resolves."""
        path = Path(filename)
        try:
            raw = read_export(path)
            plan = parse_plan(raw)
        except ImportFailure as exc:
            self.statusBar().showMessage(f"Cannot open {path.name} — {exc}")
            return
        if self.may_leave():
            self._display(plan, path.name, None)
            self.source = (path.resolve(), raw)
            self.seen_sources.add(path.resolve())

    def import_file(self, filename):
        """Publish the library row and view only after the validated import commits."""
        path = Path(filename)
        if not self.may_leave():
            return
        try:
            entry, plan = self.library.import_file(path)
        except (ImportFailure, LibraryFailure) as exc:
            self.statusBar().showMessage(f"Cannot import {path.name} — {exc}")
            return
        self.dock.reveal(entry)
        self.dock.show()
        self._display(plan, entry.name, entry.id)

    def _display(self, plan, name, key):
        """Install a verified layout, fit it, then update the visible name and counts."""
        self._clear_joint_error()
        self.cancel_placement()
        if hasattr(self, "inspection"):
            self.inspection.reset()
        if hasattr(self, "trains"):
            self.trains.reset()
        self.editor = self.source = None
        self.panel.place.setChecked(False)
        self.canvas.editing = False
        self.canvas.selected = self.canvas.track_drag = None
        self.canvas.selection_keys = frozenset()
        self.panel.hide()
        self.displayed_id, self.plan_name = key, name
        self.canvas.set_plan(plan)
        self.canvas.selected_connector = None
        self.browser.set_context(None, "", True, False)
        self.catalog_action.setChecked(False)
        self._actions()
        self._title()
        self._counts(plan)
        self.statusBar().showMessage("Drag to pan · Scroll to zoom · F to fit")

    def _build_editor(self):
        """Expose editing and exchange actions alongside the original read-only toolbar."""
        file = self.menuBar().addMenu(editor_text("&File"))
        edit = self.menuBar().addMenu(editor_text("&Edit"))
        view = self.menuBar().addMenu(editor_text("&View"))

        def action(menu, text, callback, shortcut=None):
            """Register a menu command with its shortcut and return the QAction for state updates."""
            item = menu.addAction(text, callback)
            if shortcut:
                item.setShortcut(shortcut)
            return item

        self.new_action = action(file, "New layout…", self.new_layout, QKeySequence.StandardKey.New)
        file.addActions([self.open_action, self.import_action])
        self.edit_action = action(edit, "Edit library plan", self.start_edit)
        self.copy_action = action(file, "Create editable local copy", self.copy_inspection)
        self.save_action = action(file, editor_text("Save to library"), self.save, QKeySequence.StandardKey.Save)
        self.export_action = action(file, "Export .trackapp as…", self.choose_export,
                                    QKeySequence.StandardKey.SaveAs)
        self.native_action = action(file, "Save native copy as…", lambda: self._save_dialog(False,native=True))
        self.backup_action = action(file, "Recover original to file…", self.choose_backup)
        self.preferences_action = action(edit, "Preferences…", self.preferences)
        self.group_copy_action = action(edit, "Copy track sections…", self.copy_sections, QKeySequence.StandardKey.Copy)
        self.paste_action = action(edit, "Paste track sections…", self.paste_sections, QKeySequence.StandardKey.Paste)
        self.strand_action = action(edit, "Select strand", lambda: self.command(self.editor.select_strand))
        self.lock_action = action(edit, "Lock selected track", lambda: self.command(self.editor.toggle_lock))
        self.delete_action = action(edit, "Delete selected track", lambda: self.command(self.editor.delete_selection),
                                    QKeySequence.StandardKey.Delete)
        self.board_action = action(edit, "Shape board…", lambda: self.construction(BoardDialog))
        self.flex_action = action(edit, "Draw flex track…", lambda: self.construction(FlexDialog))
        self.reshape_action = action(edit, "Edit selected flex…", self.reshape_flex)
        self.gap_action = action(edit, "Close track gap…", lambda: self.construction(GapDialog))
        self.annotation_action = action(edit, "Track labels and pins…", lambda: self.construction(AnnotationDialog))
        self.trace_action = action(edit, "Trace reference image…", lambda: self.construction(TracingDialog))
        self.references_action = action(view, "Offline reference collections…", lambda: show_references(self))
        self.inventory_action = action(view, "Personal track inventory…", self.inventory)
        self.undo_action = action(edit, editor_text("Undo"), lambda: self.command(self.editor.undo),
                                  QKeySequence.StandardKey.Undo)
        self.redo_action = action(edit, editor_text("Redo"), lambda: self.command(self.editor.redo),
                                  QKeySequence.StandardKey.Redo)
        for item, symbol in ((self.new_action,"add"), (self.save_action,"save"), (self.native_action,"save"),
                             (self.edit_action,"edit"), (self.undo_action,"undo"), (self.redo_action,"redo")):
            item.setIcon(action_icon(symbol))
        self.measure_action = action(view, editor_text("Measure track…"), self.measure_track)
        self.elevation = ElevationPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.elevation)
        self.elevation.hide()
        self.elevation_action = self.elevation.toggleViewAction()
        self.elevation_action.setIcon(action_icon("elevation"))
        view.addAction(self.elevation_action)
        self.panel = EditorPanel(self)
        self.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.panel)
        self.panel.hide()
        view.addAction(self.panel.toggleViewAction())
        view.addAction(self.dock.toggleViewAction())
        self.parts_dock = QDockWidget("Parts list", self)
        self.bill = QTreeWidget()
        self.bill.setRootIsDecorated(False)
        self.bill.setHeaderLabels(["Track", "Required", "Owned", "Missing"])
        self.bill.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.parts_dock.setWidget(self.bill)
        self.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self.parts_dock)
        self.parts_dock.hide()
        view.addAction(self.parts_dock.toggleViewAction())
        self.canvas.placed.connect(self.place_at)
        self.canvas.picked.connect(self._pick_part)
        self.canvas.node_picked.connect(self._pick_node)
        self.canvas.moved.connect(lambda key, pt: self.command(
            self.editor.transform, key, pt, self.editor.part(key).degrees,
            select_after=None if key in self.editor.selection.keys else key))
        cancel = QAction(self)
        cancel.setShortcut("Escape")
        cancel.triggered.connect(self.cancel_placement)
        self.addAction(cancel)
        self._actions()

    def set_theme(self, choice):
        """Persist the appearance preference independently of the active layout."""
        self.theme = choice
        self.settings.setValue("theme", choice)
        apply_theme(choice)

    def preferences(self):
        dialog = Preferences(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def joint_limits(self):
        """Load canonical thresholds. An invalid preferences file uses the original defaults."""
        defaults = JointLimits()
        try:
            return JointLimits(float(self.settings.value("jointGapMeters", defaults.gap_m)),
                               float(self.settings.value("jointHeadingDegrees", defaults.heading_deg)))
        except (ValueError, TypeError, OverflowError):
            return defaults

    def inventory(self):
        try:
            dialog = StockDialog(self)
        except LibraryFailure as exc:
            self.statusBar().showMessage(str(exc))
            return
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def copy_sections(self):
        """Copy checked instances to a window-local clipboard that survives switching plans."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Copy track sections")
        layout = QVBoxLayout(dialog)
        layout.addWidget(QLabel("Check the sections to copy together."))
        items = QListWidget()
        layout.addWidget(items)
        for part in self.canvas.plan.parts:
            item = QListWidgetItem(f"{part.id} · {'Flex track' if part.flex else part.definition_id}",items)
            item.setData(ROLE,str(part.id))
            chosen = part.id in self.canvas.selection_keys or part.id == self.canvas.selected
            item.setCheckState(Qt.CheckState.Checked if chosen else Qt.CheckState.Unchecked)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        layout.addWidget(buttons)
        buttons.rejected.connect(dialog.reject)

        def copy():
            keys = [int(items.item(i).data(ROLE)) for i in range(items.count())
                    if items.item(i).checkState() == Qt.CheckState.Checked]
            if not keys:
                return
            source = self.editor or Editor(self.canvas.plan)
            group = source.copy_group(keys)
            self.track_group = group
            self._actions()
            message = f"Copied {len(keys)} sections."
            if group.external_joints:
                refs = [f"{j.a.part_id}[{j.a.index}] ↔ {j.b.part_id}[{j.b.index}]" for j in group.external_joints]
                message += " Omitted external joints: " + ", ".join(refs) + "."
            if group.omitted_profiles:
                message += " Omitted partial profiles: " + ", ".join(group.omitted_profiles)
            self.statusBar().showMessage(message)
            dialog.accept()

        buttons.accepted.connect(copy)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def paste_sections(self):
        """Arm one group paste anchored at the first copied part's center."""
        self.cancel_placement()
        self.catalog_action.setChecked(False)
        self.pasting = self.track_group
        self.canvas.placing = True
        self.statusBar().showMessage("Click the new center of the first copied track. Escape cancels.")

    def measure_track(self):
        """Open a modal, disposable route draft for either inspection or editing."""
        dialog = MeasureDialog(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def clear_track_selection(self):
        """Return the catalog to unrestricted scale browsing without moving any parts."""
        if self.editor:
            self.choose_sections(())
        else:
            self.canvas.selected = self.canvas.selected_connector = None
            self.browser.set_context(None, "", True, False)
            self.canvas.update()

    def choose_sections(self, keys, connector=None, *, record=True):
        """Synchronize one canvas or workshop pick with its single session history entry."""
        if record:
            self.editor.select(keys, connector)
        else:
            self.editor.inspect_selection(keys, connector)
        self.panel.refresh()
        self._actions()

    def _pick_part(self, key, *, record=True):
        """Select a placed part by stable ID. Inspection prefers its first unoccupied connector."""
        if self.editor:
            self.choose_sections((key,), record=record)
        else:
            part = next(p for p in self.canvas.plan.parts if p.id == key)
            used = {e.point for joint in self.canvas.plan.joints for e in (joint.a, joint.b) if e.part_id == key}
            self._pick_node(key, next((i for i, pt in enumerate(part.connectors) if pt not in used), 0))

    def _pick_node(self, key, index, *, record=True):
        """A click on a connector selects the exact part and endpoint in the workshop menu."""
        if self.editor:
            self.choose_sections((key,), index, record=record)
            return
        part = next(p for p in self.canvas.plan.parts if p.id == key)
        track = self.browser.definitions[part.definition_id]
        joined = any(e.part_id == key and e.point == part.connectors[index]
                     for joint in self.canvas.plan.joints for e in (joint.a, joint.b))
        description = f"{'Flex track' if part.flex else track.name} {key} · Connector {index}" + (" is joined." if joined else "")
        self.canvas.selected, self.canvas.selected_connector = key, index
        self.browser.set_context(track.interface(index), description, not joined, False)
        self.canvas.update()

    def construction(self, dialog, *args):
        """Open a modal preview tied to the current editable snapshot."""
        if self.editor:
            form = dialog(self,*args)
            form.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
            form.open()

    def reshape_flex(self):
        key = self.panel.selected_id()
        if self.editor and key is not None and self.editor.part(key).flex:
            self.construction(FlexDialog,self.editor.part(key))

    def _actions(self):
        """Reflect library ownership, edit history and dirty state in the available commands."""
        ed = self.editor
        self.snap.setVisible(ed is not None)
        self.group_copy_action.setEnabled(bool(self.canvas.plan and self.canvas.plan.parts))
        self.paste_action.setEnabled(bool(ed and self.track_group))
        selected = frozenset(ed.selection.keys) if ed else frozenset()
        for item in (self.strand_action, self.lock_action, self.delete_action):
            item.setEnabled(bool(selected))
        self.lock_action.setText("Unlock selected track" if selected and selected <= ed.plan.locked
                                 else "Lock selected track")
        self.annotation_action.setEnabled(bool(ed and ed.plan.parts))
        self.trace_action.setEnabled(ed is not None)
        self.measure_action.setEnabled(self.canvas.plan is not None)
        self.elevation_action.setEnabled(self.canvas.plan is not None and self.pages.currentWidget() == self.canvas)
        self.elevation.refresh()
        self.panel.toggleViewAction().setEnabled(ed is not None)
        self.edit_action.setEnabled(ed is None and self.displayed_id is not None)
        self.copy_action.setEnabled(ed is None and self.displayed_id is None and self.canvas.plan is not None)
        self.save_action.setEnabled(ed is not None and ed.dirty)
        self.undo_action.setEnabled(ed is not None and ed.can_undo)
        self.redo_action.setEnabled(ed is not None and ed.can_redo)
        for action in (self.board_action,self.flex_action,self.gap_action):
            action.setEnabled(ed is not None)
        key = self.panel.selected_id()
        self.reshape_action.setEnabled(bool(ed and key is not None and ed.part(key).flex))
        self.native_action.setEnabled(ed is not None)
        self.export_action.setEnabled(ed is not None)
        self.export_action.setText("Export 2D .trackapp as…" if ed and ed.plan.profiles else "Export .trackapp as…")
        self.backup_action.setEnabled(self.displayed_id is not None)

        if hasattr(self, "inspection"):
            self.inspection.sync()
        if hasattr(self, "trains"):
            self.trains.sync()

    def _counts(self, plan):
        """Use the same current layout for the parts table, total and status summary."""
        self.bill.clear()
        try:
            rows = self.library.requirements(plan)
        except LibraryFailure as exc:
            self.statusBar().showMessage(str(exc))
            rows = {key: (n,"—","—") for key,n in quantities(plan).items()}
        for key, (number, owned, missing) in sorted(rows.items()):
            track = self.browser.definitions[key]
            label = f"{track.label(self.browser.unit)} · {track.system.series} · {track.system.electrical_group}"
            row = QTreeWidgetItem(self.bill, [label, str(number), str(owned), str(missing)])
            row.setData(0, ROLE, key)
            row.setToolTip(0, f"{track.system.series} · {track.number}")
            row.setIcon(0, self.browser.icons[key])
        material = {}
        for p in plan.parts:
            if p.flex:
                system = p.definition_id.split(".")[0]
                material[system] = material.get(system,0.) + p.paths[0].samples[-1][0]
        for system,length in sorted(material.items()):
            unit = self.units.currentData()
            QTreeWidgetItem(self.bill,[f"Flex track · {system}", f"{length_text(length,unit)} {unit}"])
        QTreeWidgetItem(self.bill, ["Total", str(len(plan.parts))])
        count = len(plan.joints)
        self.summary.setText(f"{len(plan.parts)} parts · {count} joint{'s' if count != 1 else ''}")

    def _title(self):
        """Show the library label and the unsaved-edit indicator in the title bar."""
        marker = " *" if self.editor and self.editor.dirty else ""
        self.setWindowTitle(f"{self.plan_name}{marker} — {DISPLAY_NAME}")

    def new_layout(self):
        """Name a new in-memory layout. The first explicit save creates its library row."""
        name, ok = QInputDialog.getText(self, "New layout", "Library name")
        if ok and name.strip() and self.may_leave():
            key = self.browser.selected_key() or next((key for key, _ in self.browser.candidates()), None)
            library = key.partition(".")[0] if key else "n-atlas-c80"
            self._display(empty_layout(library), name.strip(), None)
            self.start_edit()

    def copy_inspection(self):
        """Create a durable editable copy of the displayed bytes without rereading their source."""
        if self.source is None:
            return
        try:
            entry, plan = self.library.import_snapshot(*self.source)
        except (ImportFailure, LibraryFailure) as exc:
            self.statusBar().showMessage(str(exc))
            return
        self.dock.reveal(entry)
        self._display(plan, entry.name, entry.id)
        self.start_edit()

    def start_edit(self, *, pristine=False):
        """Open a working snapshot. The untouched startup board needs no discard prompt."""
        try:
            self.editor = Editor(self.canvas.plan, saved=self.displayed_id is not None)
            if pristine:
                self.editor.pristine = self.editor.plan
        except ValueError as exc:
            self.statusBar().showMessage(str(exc))
            return
        self.canvas.editing = True
        self.panel.show()
        self.parts_dock.show()
        self.refresh_edit(self.editor.plan.parts[-1].id if self.editor.plan.parts else None)
        self.statusBar().showMessage("Choose a track, click Place on canvas, then click its center.")

    def place_at(self, point):
        """Consume one canvas placement in world meters and submit it to the active editor."""
        if self.pasting:
            group = self.pasting
            x, y = group.parts[0].center
            self.cancel_placement()
            self.command(self.editor.paste_group, group, (point[0]-x,point[1]-y))
            return
        self.panel.place.setChecked(False)
        self.command(self.editor.place, self.panel.catalog.currentData(), point)

    def command(self, operation, *args, select_after=None):
        """Publish the completed command as one view update. A rejected command retains history."""
        try:
            selected = operation(*args)
        except EditFailure as exc:
            self.statusBar().showMessage(str(exc))
            return
        self.refresh_edit(selected if select_after is None else select_after)

    def refresh_edit(self, selected=None):
        """Refresh the workspace framing, selection, quantities and history after an edit."""
        if self.canvas.plan is not self.editor.plan:
            self._clear_joint_error()
        self.canvas.update_layout(self.editor.plan)
        if selected is not None:
            self.editor.select((selected,), record=False)
        self.panel.refresh()
        self._counts(self.editor.plan)
        self._title()
        self._actions()
        self.canvas.update()

    def _build_joint_diagnostic(self):
        """Create the shared keyboard-accessible Save and Export diagnostic below the canvas."""
        self.joint_error = None
        self.joint_dock = QDockWidget("Joint alignment", self)
        self.joint_dock.setFeatures(QDockWidget.DockWidgetFeature.NoDockWidgetFeatures)
        body = QWidget()
        row = QHBoxLayout(body)
        self.joint_message = QLabel()
        self.joint_message.setWordWrap(True)
        row.addWidget(self.joint_message, 1)
        self.locate_button = QPushButton("Locate joint")
        self.locate_button.clicked.connect(self._locate_joint)
        row.addWidget(self.locate_button)
        self.joint_dock.setWidget(body)
        self.addDockWidget(Qt.DockWidgetArea.BottomDockWidgetArea, self.joint_dock)
        self.joint_dock.hide()

    def _show_joint_error(self, operation, error):
        """Keep the typed failure available for inspection until retry or a snapshot change."""
        self.joint_error = error
        text = f"Cannot {operation} — {error}"
        self.joint_message.setText(text)
        self.locate_button.setAccessibleDescription(text)
        self.joint_dock.show()
        self.locate_button.setFocus(Qt.FocusReason.OtherFocusReason)
        self.statusBar().clearMessage()

    def _locate_joint(self):
        """Bring the layout forward before framing and labeling the failing connectors."""
        self.catalog_action.setChecked(False)
        self.canvas.locate_joint(self.joint_error.joint)

    def _clear_joint_error(self):
        """Discard the previous failure and its canvas overlay together."""
        if self.joint_error is None:
            return
        self.joint_error = None
        self.joint_dock.hide()
        self.canvas.located_joint = None
        self.canvas.update()

    def save(self):
        """Advance the clean snapshot and library UI only after the save transaction commits."""
        self._clear_joint_error()
        try:
            entry = self.library.save(self.displayed_id, self.plan_name, self.editor.plan, self.editor.saved,
                                      limits=self.joint_limits())
        except JointAlignmentError as exc:
            self._show_joint_error("save", exc)
            return False
        except (LibraryFailure, ImportFailure, EditFailure) as exc:
            self.statusBar().showMessage(f"Cannot save — {exc}")
            return False
        self.dock.reveal(entry)
        self.displayed_id, self.plan_name = entry.id, entry.name
        self.editor.mark_saved()
        self.refresh_edit()
        self.statusBar().showMessage("Saved to library")
        return True

    def may_leave(self):
        """Guard every replacement and window close. Cancel or save failure keeps live edits."""
        if self.editor is None or not self.editor.dirty:
            return True
        b = QMessageBox.StandardButton
        answer = QMessageBox.question(self, "Unsaved changes", f"Save changes to {self.plan_name}?",
                                      b.Save | b.Discard | b.Cancel, b.Cancel)
        return answer == b.Discard or (answer == b.Save and self.save())

    def closeEvent(self, event):
        """Accept the close only after the user resolves pending edits."""
        if self.may_leave():
            event.accept()
        else:
            event.ignore()

    def choose_export(self):
        """Request explicit 2D exchange when a native layout contains elevations or structures."""
        if self.editor.plan.trains:
            self.statusBar().showMessage("Train profiles require Save native copy as… (.trackplan).")
            return
        if self.editor.plan.labels or self.editor.plan.pins or self.editor.plan.tracing or self.editor.plan.locked:
            self.statusBar().showMessage("Labels, pinned measurements, tracing images and locks require Save native copy as…")
            return
        if self.editor.plan.references is not None:
            self.statusBar().showMessage("Room and wiring references require Save native copy as… (.trackplan).")
            return
        if self.editor.plan.openings or any(p.flex for p in self.editor.plan.parts):
            self.statusBar().showMessage("Board openings and flex track require Save native copy as… (.trackplan).")
            return
        if self.editor.plan.profiles:
            self._clear_joint_error()
            answer = QMessageBox.question(self,"Export 2D track plan",
                "Version 3 exports include the boundary, track and joints. Elevations and structures "
                "are kept by Save to library. Export a 2D copy?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Cancel)
            if answer != QMessageBox.StandardButton.Yes:
                return
        self._save_dialog(False)

    def choose_backup(self):
        """Request a local destination for the original imported bytes."""
        self._save_dialog(True)

    def _save_dialog(self, backup, native=False):
        """Use a local Qt Widgets Save As dialog including overwrite confirmation."""
        if not backup:
            self._clear_joint_error()
        picker = QFileDialog(self)
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        if backup:
            try:
                native = "nativeVersion" in json.loads(self.library.original(self.displayed_id))
            except (ValueError, LibraryFailure) as exc:
                self.statusBar().showMessage(f"Cannot recover original — {exc}")
                return
        title = "Save native copy" if native else self.export_action.text().rstrip("…")
        picker.setWindowTitle("Recover original" if backup else title)
        picker.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        suffix = "trackplan" if native else "trackapp"
        picker.setNameFilter(f"Track plans (*.{suffix})")
        picker.setDefaultSuffix(suffix)
        picker.setSupportedSchemes(["file"])
        picker.fileSelected.connect(lambda path: self.export_file(path, backup, native=native))
        picker.open()

    def export_file(self, filename, backup=False, *, native=False):
        """Write working or backup bytes to a separate file without changing the save point."""
        if not backup:
            self._clear_joint_error()
        path = Path(filename)
        try:
            if path.resolve() in self.seen_sources:
                raise EditFailure("Choose another destination to preserve the original source.")
            self.library.protect_destination(path)
            raw = self.library.original(self.displayed_id) if backup else serialize(
                self.editor.plan, flat=not native, limits=self.joint_limits())
            write_atomic(path, raw)
        except JointAlignmentError as exc:
            self._show_joint_error("export", exc)
            return
        except (OSError, ImportFailure, LibraryFailure, EditFailure) as exc:
            self.statusBar().showMessage(f"Cannot export — {exc}")
            return
        self.statusBar().showMessage(f"Wrote {path.name}")


def main():
    """Start the Qt event loop on the current desktop and return its exit status."""
    app = QApplication.instance() or QApplication(sys.argv)
    # The internal name locates existing libraries through QStandardPaths.
    app.setApplicationName("TrackPlanner")
    app.setApplicationDisplayName(DISPLAY_NAME)
    app.setDesktopFileName("org.trackplanner.TrackPlanner")
    window = MainWindow()
    window.show()
    return app.exec()
