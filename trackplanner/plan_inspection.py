"""On-demand trackbed and connector inspection and local whole-plan PNG rendering."""
from collections import defaultdict
from dataclasses import replace
from itertools import pairwise, product
from math import dist, floor, remainder
from pathlib import Path

from PySide6.QtCore import QEvent, QIODevice, QPoint, QPointF, QSaveFile, QSize, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import (
    QDialog, QDialogButtonBox, QDockWidget, QFileDialog, QFormLayout, QHBoxLayout,
    QLabel, QListWidget, QListWidgetItem, QPushButton, QSpinBox, QVBoxLayout, QWidget,
)

from .canvas import LayoutCanvas
from .editing import GAP_LIMIT_M, HEADING_LIMIT_DEG
from .library import LibraryFailure
from .geometry_findings import Finding, Measurement, _location, _polygon
from .tiled_pdf import choose_tiled_pdf
from .precision_geometry import precision_findings, PrecisionOptions
from .precision_dialog import PrecisionDialog


def _area(region):
    """Sum filled area using Qt's rewound polygons, including any holes in a region."""
    return sum(abs(sum(a.x()*b.y() - b.x()*a.y() for a, b in pairwise(polygon))) / 2
               for polygon in region.toFillPolygons())


def _pose(part):
    return part.definition_id, part.center, part.degrees % 360, part.flex


def _board_findings(plan, groups):
    """Test each distinct footprint once. Coincident copies share one intrusion report."""
    outer = _polygon(plan.boundary)
    openings = [_polygon(vertices) for vertices in plan.openings]
    for copies in groups:
        bed = QPainterPath()
        for polygon in copies[0].beds:
            bed = bed.united(_polygon(polygon))
        ids = tuple(sorted(part.id for part in copies))
        regions = [("edge", "Trackbed extends past board edge", bed.subtracted(outer), ())]
        regions.extend(("opening", f"Trackbed enters opening {i}", bed.intersected(opening),
                        (plan.openings[i-1],)) for i, opening in enumerate(openings, 1))
        for kind, message, region, cause in regions:
            point = _location(region)
            if point is not None:
                yield Finding(kind, message, ids, point, measurements=(
                    Measurement("Trackbed area outside usable board", _area(region), 0, "area"),
                ), cause=cause)


def _unjoined_ends(plan, definitions):
    """Compare free, opposing physical endpoints in adjacent join-tolerance-sized cells.

    Indexed turnout throats can alias one physical endpoint. Occupancy applies to every
    index there. A finding names one aligned index pair per pair of physical ends.
    """
    occupied = {(e.part_id, e.point) for j in plan.joints for e in (j.a, j.b)}
    cells = defaultdict(list)
    for part in sorted(plan.parts, key=lambda p: p.id):
        endpoints = defaultdict(list)
        for i, pt in enumerate(part.connectors):
            if (part.id, pt) not in occupied:
                endpoints[pt].append(i)
        for point, indices in endpoints.items():
            x, y = (floor(value / GAP_LIMIT_M) for value in point)
            for dx, dy in product((-1, 0, 1), repeat=2):
                for other, previous, other_indices in cells.get((x+dx, y+dy), ()):
                    if other.id == part.id or dist(point, previous) > GAP_LIMIT_M:
                        continue
                    pair = next(((i, j) for i in other_indices for j in indices if abs(
                        remainder(other.headings[i] + 180 - part.headings[j], 360)
                    ) <= HEADING_LIMIT_DEG), None)
                    if pair is None:
                        continue
                    compatible = definitions[other.definition_id].mates(
                        pair[0], definitions[part.definition_id], pair[1])
                    kind, label = (("unjoined", "Coincident compatible ends are unjoined") if compatible
                                   else ("transition", "Abutting incompatible ends need a transition"))
                    yield Finding(kind, label, (other.id, part.id), point,
                                  ((other.id, pair[0]), (part.id, pair[1])),
                                  (Measurement("Gap", dist(point, previous), GAP_LIMIT_M),
                                   Measurement("Heading error", abs(remainder(
                                       other.headings[pair[0]] + 180 - part.headings[pair[1]], 360)),
                                               HEADING_LIMIT_DEG, "°")))
            cells[x, y].append((part, point, indices))


def _group_ends(plan, definitions):
    """Report coincident copies at one physical break once, retaining every indexed pair."""
    pose = {part.id: _pose(part) for part in plan.parts}
    groups = defaultdict(list)
    for row in _unjoined_ends(plan, definitions):
        break_ends = frozenset((pose[key], index) for key, index in row.ends)
        groups[break_ends].append(row)
    for rows in groups.values():
        first = rows[0]
        if len(rows) == 1:
            yield first
        else:
            pairs = tuple(row.ends for row in rows)
            ends = tuple(dict.fromkeys(end for pair in pairs for end in pair))
            yield replace(first, parts=tuple(sorted({key for key, _ in ends})), ends=ends, pairs=pairs)


def check_geometry(plan, definitions, options=None):
    """Inspect immutable geometry without changing joints, posing track or running save validation."""
    poses = defaultdict(list)
    for part in plan.parts:
        poses[_pose(part)].append(part)
    findings = list(_board_findings(plan, poses.values()))
    for (_, point, _, _), parts in poses.items():
        if len(parts) > 1:
            findings.append(Finding("duplicate", "Duplicate track at the same pose",
                                    tuple(sorted(p.id for p in parts)), point))
    findings.extend(_group_ends(plan, definitions))
    findings.extend(precision_findings(plan, options))
    return findings


class FindingMarker(QWidget):
    """A transparent canvas overlay tracks a single finding through camera pan, zoom and resize."""

    def __init__(self, canvas):
        super().__init__(canvas)
        self.finding = None
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground)
        canvas.installEventFilter(self)
        self.hide()

    def eventFilter(self, watched, event):
        """Keep the transparent overlay aligned with the canvas after a viewport resize."""
        if event.type() == QEvent.Type.Resize:
            self.setGeometry(watched.rect())
        return super().eventFilter(watched, event)

    def paintEvent(self, event):
        """Project the finding with the live camera and label it in screen pixels."""
        if self.finding is None:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        at = self.parentWidget().world_to_view().map(QPointF(*self.finding.point))
        painter.setPen(QPen(QColor(self.parentWidget().colors.opening), 3))
        painter.drawEllipse(at, 12, 12)
        rect = painter.fontMetrics().boundingRect(self.finding.references).adjusted(-5, -3, 5, 3)
        rect.moveBottomLeft((at + QPointF(14,-12)).toPoint())
        painter.fillRect(rect, QColor(self.parentWidget().colors.background))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.finding.references)


def render_plan(plan, width, height, preview_size=None):
    """Paint an independent canvas using the chosen image geometry, also for a scaled preview.

    The canvas fit reserves 24 image pixels on each side. The painter scales both the
    margin and drawing into the preview without allocating an export-sized preview image.
    """
    size = QSize(width, height)
    output = size.scaled(preview_size, Qt.AspectRatioMode.KeepAspectRatio) if preview_size else size
    output = output.expandedTo(QSize(1, 1))
    image = QImage(output, QImage.Format.Format_RGB32)
    if image.isNull():
        raise OSError("Insufficient memory for the requested image dimensions.")
    image.fill(Qt.GlobalColor.white)
    canvas = LayoutCanvas()
    # PNGs have a fixed white paper background regardless of desktop appearance.
    paper = QPalette(QColor("white"))
    canvas.setPalette(paper)
    canvas.setMinimumSize(1, 1)
    canvas.resize(size)
    canvas.set_plan(plan)
    painter = QPainter(image)
    try:
        painter.scale(output.width() / width, output.height() / height)
        canvas.render(painter, QPoint())
    finally:
        painter.end()
    return image


class PngDialog(QDialog):
    """Preview a snapshot and atomically export it at explicitly selected pixel dimensions."""

    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.plan = window.canvas.plan
        self.setWindowTitle("Export whole plan as PNG")
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setFixedSize(420, 270)
        self.preview.setAccessibleName("Whole-plan image preview")
        form = QFormLayout()
        self.width_px = self._dimension(form, "&Width", 1600)
        self.height_px = self._dimension(form, "&Height", 1000)
        self.info = QLabel("24 px minimum margins · White background")
        self.info.setWordWrap(True)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save |
                                        QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText("Export PNG…")
        self.buttons.accepted.connect(self.choose_file)
        self.buttons.rejected.connect(self.reject)
        row = QHBoxLayout()
        row.addWidget(self.preview)
        row.addLayout(form)
        layout = QVBoxLayout(self)
        layout.addLayout(row)
        layout.addWidget(self.info)
        layout.addWidget(self.buttons)
        self.width_px.valueChanged.connect(self.refresh)
        self.height_px.valueChanged.connect(self.refresh)
        self.refresh()

    @staticmethod
    def _dimension(form, label, default):
        dimension = QSpinBox()
        dimension.setRange(64, 8192)
        dimension.setValue(default)
        dimension.setSuffix(" px")
        form.addRow(label, dimension)
        return dimension

    def refresh(self):
        """Rebuild the whole-plan preview when either output dimension changes."""
        image = render_plan(self.plan, self.width_px.value(), self.height_px.value(), self.preview.size())
        self.preview.setPixmap(QPixmap.fromImage(image))

    def choose_file(self):
        """Use the local Save As chooser and its overwrite confirmation before rendering the PNG."""
        picker = QFileDialog(self, "Export whole plan as PNG")
        picker.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        picker.setOption(QFileDialog.Option.DontUseNativeDialog)
        picker.setAcceptMode(QFileDialog.AcceptMode.AcceptSave)
        picker.setNameFilter("PNG images (*.png)")
        picker.setDefaultSuffix("png")
        picker.setSupportedSchemes(["file"])
        picker.selectFile(f"{Path(self.window.plan_name).stem or 'plan'}.png")
        picker.fileSelected.connect(self.write)
        picker.open()

    def write(self, filename):
        """Write a PNG through QSaveFile so a failed encode cannot truncate an existing file."""
        path = Path(filename)
        try:
            if path.resolve() in self.window.seen_sources:
                raise OSError("Choose another destination to preserve the original source.")
            self.window.library.protect_destination(path)
            image = render_plan(self.plan, self.width_px.value(), self.height_px.value())
            destination = QSaveFile(str(path))
            if not destination.open(QIODevice.OpenModeFlag.WriteOnly):
                raise OSError(destination.errorString())
            if not image.save(destination, "PNG"):
                destination.cancelWriting()
                raise OSError("The PNG encoder could not write this image.")
            if not destination.commit():
                raise OSError(destination.errorString())
        except (OSError, LibraryFailure) as exc:
            self.info.setText(f"Cannot export — {exc}")
            return
        self.window.statusBar().showMessage(f"Wrote {path.name} · {image.width()} × {image.height()} px")
        self.accept()


class InspectionDock(QDockWidget):
    """Present findings beside the active plan and expire them whenever the snapshot changes."""

    def __init__(self, window):
        super().__init__("Geometry checks", window)
        self.window = window
        self.precision_options = None
        self.checked_plan = None
        self.observed_plan = None
        self.ignored = {}
        self.findings = []
        self.marker = FindingMarker(window.canvas)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.results = QListWidget()
        self.results.setAccessibleName("Geometry findings")
        self.results.setWordWrap(True)
        self.results.currentRowChanged.connect(self.select_result)
        self.results.itemActivated.connect(self.locate_finding)
        self.locate = QPushButton("&Locate")
        self.locate.clicked.connect(self.locate_finding)
        self.ignore = QPushButton("&Ignore")
        self.ignore.clicked.connect(self.ignore_selected)
        self.again = QPushButton("Run &again")
        self.again.clicked.connect(self.check)
        row = QHBoxLayout()
        row.addWidget(self.locate)
        row.addWidget(self.ignore)
        row.addWidget(self.again)
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.addWidget(self.summary)
        layout.addWidget(self.results)
        layout.addLayout(row)
        self.precision = QPushButton("&Precision settings…")
        self.precision.clicked.connect(self.configure_precision)
        layout.addWidget(self.precision)
        self.setWidget(body)
        window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self)
        self.hide()
        self.visibilityChanged.connect(self._visibility)
        view_menu = window.measure_action.parent()
        file_menu = window.export_action.parent()
        self.check_action = view_menu.addAction("Geometry checks…", self.check)
        self.png_action = file_menu.addAction("Export whole plan as PNG…", self.export)
        self.pdf_action = file_menu.addAction("Export full-size tiled PDF…", lambda: choose_tiled_pdf(window))
        self.sync()

    def configure_precision(self):
        """Apply optional session inputs only after the precision dialog is accepted."""
        form = PrecisionDialog(self, self.precision_options or PrecisionOptions(), self.window.canvas.unit)
        form.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        def apply_options():
            self.precision_options = form.options()
            self.check()

        form.accepted.connect(apply_options)
        form.open()

    def _visibility(self, visible):
        if not visible:
            self.marker.hide()

    def reset(self):
        """Discard session-only decisions when opening or replacing a document."""
        self.ignored.clear()
        self.precision_options = None
        self.observed_plan = self.checked_plan = None
        self.marker.finding = None
        self.marker.hide()

    @staticmethod
    def _dependencies(finding, plan):
        """Track changes to the reported cause between scans, including repair then Undo."""
        parts = tuple((p.id, _pose(p)) for p in plan.parts if p.id in finding.parts)
        board = plan.boundary if finding.kind == "footprint-edge" else ()
        if finding.kind in ("opening", "footprint-opening"):
            board = finding.cause[-1] in plan.openings
        if finding.kind in ("edge", "opening", "duplicate") and parts:
            # Adding or removing a coincident copy changes the affected IDs.
            pose = parts[0][1]
            parts = tuple((p.id, pose) for p in plan.parts if _pose(p) == pose)
        part_map = {p.id: p for p in plan.parts if p.id in finding.parts}
        ends = {(key, part_map[key].connectors[index]) for key, index in finding.ends
                if key in part_map and index < len(part_map[key].connectors)}
        joints = tuple(j for j in plan.joints if any(
            (e.part_id, e.point) in ends for e in (j.a, j.b))) if ends else ()
        return parts, board, joints

    def _still_applies(self, finding, dependencies, plan):
        """Revisit only the ignored footprint when a board reshape may have repaired it."""
        if self._dependencies(finding, plan) != dependencies:
            return False
        if finding.kind == "edge" and self.observed_plan.boundary != plan.boundary:
            copies = [p for p in plan.parts if p.id in finding.parts]
            return finding in _board_findings(plan, [copies])
        return True

    def ignore_selected(self):
        """Hide one unchanged cause for the current document without recording an edit."""
        row = self.results.currentRow()
        if 0 <= row < len(self.findings):
            finding = self.findings.pop(row)
            self.ignored[finding] = self._dependencies(finding, self.checked_plan)
            self.populate(row)

    def sync(self):
        """Invalidate stale locations after an edit or layout switch without running a new check."""
        plan = self.window.canvas.plan
        if self.observed_plan is not plan:
            if plan is not None:
                self.ignored = {f: deps for f, deps in self.ignored.items()
                                if self._still_applies(f, deps, plan)}
            self.observed_plan = plan
        self.pdf_action.setEnabled(plan is not None)
        self.png_action.setEnabled(plan is not None)
        self.check_action.setEnabled(plan is not None)
        if self.checked_plan is not plan:
            self.checked_plan = None
            self.findings.clear()
            self.results.clear()
            self.marker.hide()
            self.ignore.setEnabled(False)
            self.locate.setEnabled(False)
            self.summary.setText("Run again to check the current layout.")

    def check(self):
        """Scan the current snapshot on request and replace the previous list of findings."""
        if self.window.canvas.plan is None:
            return
        self.window.catalog_action.setChecked(False)
        self.checked_plan = self.window.canvas.plan
        active = check_geometry(self.checked_plan, self.window.browser.definitions, self.precision_options)
        self.ignored = {f: self.ignored[f] for f in active if f in self.ignored}
        self.findings = [f for f in active if f not in self.ignored]
        self.populate()
        self.show()
        self.raise_()
        self.results.setFocus()

    def populate(self, row=0):
        """Refresh visible findings in current units without rescanning geometry."""
        self.marker.hide()
        self.results.clear()
        for finding in self.findings:
            self.results.addItem(QListWidgetItem(finding.text(self.window.canvas.unit)))
        count = len(self.findings)
        self.summary.setText("No findings." if not count else f"{count} finding{'s' if count != 1 else ''}")
        if self.ignored:
            self.summary.setText(self.summary.text() + f" · {len(self.ignored)} ignored")
        self.results.setCurrentRow(min(row, count - 1))
        self.select_result(self.results.currentRow())

    def select_result(self, row):
        self.marker.hide()
        self.locate.setEnabled(0 <= row < len(self.findings))
        self.ignore.setEnabled(self.locate.isEnabled())

    def locate_finding(self, *_):
        """Frame the finding and select its first implicated track or indexed connector for editing."""
        row = self.results.currentRow()
        if self.checked_plan is not self.window.canvas.plan or not 0 <= row < len(self.findings):
            return
        finding = self.findings[row]
        locate_on_canvas(self.window, finding, self.marker)

    def export(self):
        if self.window.canvas.plan is not None:
            PngDialog(self.window).open()


def install(window):
    """Add the two optional plan actions after the main window has constructed its menus."""
    window.inspection = InspectionDock(window)


def locate_on_canvas(window, finding, marker):
    """Frame referenced sections and mark the finding without adding an edit-history step."""
    window.catalog_action.setChecked(False)
    if finding.ends:
        window._pick_node(*finding.ends[0], record=False)
    elif finding.parts:
        window._pick_part(finding.parts[0], record=False)
    canvas = window.canvas
    parts = [part for part in canvas.plan.parts if part.id in finding.parts]
    x, y = finding.point
    points = [pt for part in parts for bed in part.beds for pt in bed]
    span_x = 2 * max(abs(pt[0] - x) for pt in points) if points else .1
    span_y = 2 * max(abs(pt[1] - y) for pt in points) if points else .1
    canvas.scale = min((canvas.width()-64)/max(.03, span_x),
                       (canvas.height()-64)/max(.03, span_y), canvas.fit_scale*256)
    canvas.offset = QPointF(canvas.width()/2 - x*canvas.scale, canvas.height()/2 + y*canvas.scale)
    canvas.fitted = False
    marker.setGeometry(canvas.rect())
    marker.finding = finding
    marker.show()
    marker.raise_()
    canvas.update()
