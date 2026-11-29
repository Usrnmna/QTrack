"""Offline collection browser and native reference-plan editor."""
from dataclasses import replace

from PySide6.QtCore import QPointF, QRectF, Qt, QSignalBlocker
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFormLayout,
    QGraphicsScene, QGraphicsView, QHBoxLayout, QLabel, QPushButton, QTabWidget,
    QTextBrowser, QVBoxLayout, QWidget,
)

from .editing import EditFailure
from .references import room_report, starter, topology


def text_page():
    """Provide a keyboard-readable record page without external navigation."""
    widget = QTextBrowser()
    widget.setOpenLinks(False)
    return widget


EQUIPMENT = """<h3>Passenger and freight cars · N scale estimates at 1:160</h3>
<p><b>Amfleet I passenger car.</b> Amtrak lists an 85 ft car length in AMT-3,
p. 117. Scale division gives 161.925 mm.</p>
<p><b>Nickel Plate Road automobile boxcar.</b> The Group 2, Sheet 4 drawing for
cars 23700–23715 gives 40 ft 6 in inside and 44 ft 9 in between coupler pulling faces.
The latter scales to 85.249 mm. Actual model couplers can change this length.</p>
<h3>Rhätische Bahn Ge 4/4 II</h3>
<p><b>Prototype length · 12.96 m.</b> Published by Rhätische Bahn, <i>Werbelokomotive</i>,
Ge 4/4 II specifications.</p>
<p><b>Model length over buffers · approximately 570 mm.</b> LGB specifies this
dimension for G gauge article 28437, road number 630, in its 2014 catalogue, pp. 40–41.</p>
<h3>Broadway Limited Imports EMD NW2 · N scale</h3>
<p><b>Bench measurement · 0.48 oz-force.</b> Drawbar pull of the NYO&amp;W 123 review sample.</p>
<p><b>Operating observation · 7 hoppers on a 1% grade.</b> The reviewer ran this consist
on the Milwaukee, Racine &amp; Troy layout. The maximum was not measured.</p>
<p><b>Estimate · 12 freight cars.</b> The reviewer inferred this capacity for free-rolling cars
on straight, level track. Curvature, grade and rolling resistance change the result.</p>
<p><b>Published minimum radius · 9 in (228.6 mm).</b> The review's specifications list
this value for the NW2. The reported layout run did not determine a minimum radius.</p>
<p>Cody Grivno, <i>Model Railroader</i>, September 2025, p. 13, “Broadway Limited N scale EMD NW2”.</p>"""


class RoomView(QGraphicsView):
    """Draw the survey, access envelope and current geometry on the same millimetre scale."""
    def __init__(self):
        super().__init__()
        self.setScene(QGraphicsScene(self))
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setMinimumHeight(160)
        self.setAccessibleName('Room, board, door swing and east aisle plan view')
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

    def draw(self, plan, report):
        """Refit the whole room after changing its envelope or reopening a board."""
        scene = self.scene()
        scene.clear()
        scene.setBackgroundBrush(QColor('#fafaf8'))
        room = plan.references.room
        pen = QPen(QColor('#23353e'), 8)

        def box(bounds, fill):
            x, y, east, north = bounds
            scene.addRect(x, -north, east-x, north-y, pen, QColor(fill))

        def polygon(points, fill):
            shape = QPolygonF([QPointF(x*1000, -y*1000) for x, y in points])
            scene.addPolygon(shape, pen, QColor(fill))

        box(room.walls, '#f4f1e8')
        if report.clearance is not None:
            xmax = max(x*1000 for x, _ in plan.boundary)
            ys = [y*1000 for _, y in plan.boundary]
            box((xmax, min(ys), xmax+room.aisle_mm, max(ys)), '#ffe9a5')
        polygon(plan.boundary, '#bed6c0')
        for opening in plan.openings:
            polygon(opening, '#f4f1e8')
        for part in plan.parts:
            for bed in part.beds:
                polygon(bed, '#394e56')
        box(room.cabinet, '#cd9789')
        x, y = room.shed_anchor
        w, d, _ = report.shed_mm
        box((x, y, x+w, y+d), '#5085ab')
        x, y, r = room.door
        door = QPainterPath(QPointF(x, -y))
        door.lineTo(x+r, -y)
        door.arcTo(QRectF(x-r, -y-r, 2*r, 2*r), 0, 90)
        door.closeSubpath()
        scene.addPath(door, pen, QColor('#b8d8ee'))
        for label, x, y in (
            ('Door', x+r*.12, y+r*.2),
            ('Board', min(pt[0] for pt in plan.boundary)*1000+20, max(pt[1] for pt in plan.boundary)*1000-20),
            ('Cabinet', room.cabinet[0]+20, room.cabinet[3]-20),
        ):
            item = scene.addSimpleText(label)
            item.setScale(8)
            item.setPos(x, -y)
        scene.setSceneRect(scene.itemsBoundingRect().adjusted(-35,-35,35,35))
        self.fitInView(scene.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fitInView(self.sceneRect(), Qt.AspectRatioMode.KeepAspectRatio)


class ReferenceDialog(QDialog):
    """Browse the published example or inspect and edit the current native reference plan."""
    def __init__(self, window):
        super().__init__(window)
        self.window = window
        self.original = window.canvas.plan
        self.active = self.original is not None and self.original.references is not None
        self.editable = bool(self.active and window.editor)
        self.plan = self.original if self.active else starter()
        self.setWindowTitle('Offline reference collections')
        self.resize(720, 620)
        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        self.start_text = text_page()
        self.tabs.addTab(self.start_text, 'Starting layout')
        self.room = QWidget()
        self.tabs.addTab(self.room, 'Room and benchwork')
        room_layout = QVBoxLayout(self.room)
        self.diagram = RoomView()
        room_layout.addWidget(self.diagram, 2)
        self.room_text = text_page()
        room_layout.addWidget(self.room_text, 3)
        form = QFormLayout()
        room_layout.addLayout(form)
        self.aisle = QDoubleSpinBox()
        self.aisle.setRange(.01, 1e12)
        self.aisle.setSuffix(' mm')
        self.aisle.setValue(self.plan.references.room.aisle_mm)
        self.aisle.setEnabled(self.editable)
        form.addRow('Required east aisle', self.aisle)
        self.aisle.valueChanged.connect(self.set_aisle)
        equipment = text_page()
        equipment.setHtml(EQUIPMENT)
        self.tabs.addTab(equipment, 'Equipment')
        wiring = QWidget()
        self.tabs.addTab(wiring, 'Wiring')
        wire_layout = QVBoxLayout(wiring)
        self.wiring_text = text_page()
        wire_layout.addWidget(self.wiring_text)
        row = QHBoxLayout()
        wire_layout.addLayout(row)
        row.addWidget(QLabel('Insulated terminal'))
        self.terminal = QComboBox()
        self.terminal.setAccessibleName('Section and connector for rail insulation')
        row.addWidget(self.terminal)
        for key in self.plan.references.sections:
            for index in (0, 1):
                self.terminal.addItem(f'{key}[{index}]', (key, index))
        self.rail_a, self.rail_b = QCheckBox('Rail A'), QCheckBox('Rail B')
        for check in (self.rail_a, self.rail_b):
            check.setEnabled(self.editable)
            row.addWidget(check)
            check.toggled.connect(self.set_gaps)
        row.addStretch()
        self.terminal.currentIndexChanged.connect(self.show_gaps)
        self.generate = QPushButton('Create example layout')
        self.generate.clicked.connect(self.generate_plan)
        self.apply_changes = QPushButton('Apply changes')
        self.apply_changes.clicked.connect(self.apply)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
        buttons.rejected.connect(self.reject)
        buttons.addButton(self.generate, QDialogButtonBox.ButtonRole.ActionRole)
        buttons.addButton(self.apply_changes, QDialogButtonBox.ButtonRole.ApplyRole)
        layout.addWidget(buttons)
        self.show_gaps()
        self.show_manifest()
        self.show_room()
        self.show_wiring()
        self.apply_changes.setEnabled(False)

    def show_gaps(self):
        """Expose each rail's local insulating end even when its mechanical joint is open."""
        key, index = self.terminal.currentData()
        for rail, check in (('A', self.rail_a), ('B', self.rail_b)):
            with QSignalBlocker(check):
                check.setChecked((key,index,rail) in self.plan.references.gaps)

    def set_gaps(self):
        """Preview both rails at the selected section end without changing the current layout."""
        key, index = self.terminal.currentData()
        notes = self.plan.references
        gaps = {g for g in notes.gaps if g[:2] != (key, index)}
        for rail, check in (('A', self.rail_a), ('B', self.rail_b)):
            if check.isChecked():
                gaps.add((key,index,rail))
        self.plan = replace(self.plan, references=replace(notes, gaps=tuple(sorted(gaps))))
        self.show_wiring()
        self.apply_changes.setEnabled(self.editable and self.plan != self.original)

    def set_aisle(self, value):
        """Preview the survey's working-space requirement using the current board dimensions."""
        notes = self.plan.references
        self.plan = replace(self.plan, references=replace(notes,room=replace(notes.room,aisle_mm=value)))
        self.show_room()
        self.apply_changes.setEnabled(self.editable and self.plan != self.original)

    def show_manifest(self):
        """List current instances and indexed joints alongside the original starter design."""
        plan = self.plan
        manifest = [f'{p.id}   {p.definition_id}' for p in plan.parts]
        joints = [f'{j.a.part_id}[{j.a.index}] ↔ {j.b.part_id}[{j.b.index}]' for j in plan.joints]
        self.start_text.setPlainText(
            'Atlas N workshop loop\n\nOriginal QTrack example. Atlas 2510 has a 247.65 mm '
            'centre radius (9¾ in). The packaged Code 80 definition spans 30°. Twelve sections '
            'complete a 495.3 mm centreline circle. The example board is 1200 × 800 mm. '
            'The room survey specifies a clear working aisle on the east.\n\n'
            f'Current plan · {len(plan.parts)} sections, {len(joints)} indexed joints\n'
            + '\n'.join(manifest) + '\n\nIndexed connections\n' + '\n'.join(joints))

    def show_room(self):
        """Calculate and display the aisle, shed and framing for the current board."""
        room, report = self.plan.references.room, room_report(self.plan)
        self.diagram.draw(self.plan, report)
        left, bottom, right, top = room.walls
        width, depth, height = report.shed_mm
        x, y, radius = room.door
        room_lines = [
            f'Room · {right-left:g} × {top-bottom:g} mm. Door hinge ({x:g}, {y:g}) mm, '
            f'{radius:g} mm leaf with a 90° inward swing from east to north.',
            'Cabinet · west, south, east, north = ' + ', '.join(f'{v:g}' for v in room.cabinet) + ' mm.',
            f'Scenery · shed at ({room.shed_anchor[0]:g}, {room.shed_anchor[1]:g}) mm. '
            + ' × '.join(f'{v:g}' for v in room.shed_prototype) + f' mm prototype at 1:{room.scale:g}'
            + f' gives {width:g} × {depth:g} × {height:g} mm.',
        ]
        if report.clearance is None:
            room_lines.append('East aisle and frame cuts require an axis-aligned rectangular board.')
        else:
            status = 'too narrow' if report.too_narrow else 'meets target'
            room_lines.append(f'East aisle · {report.clearance:g} mm available, {report.required:g} mm required · {status}.')
        room_lines.append('Framing cut list · ' + ' × '.join(f'{v:g}' for v in room.stock) +
                          ' mm actual stock. End rails and braces fit between the full-length sides.')
        if report.cuts:
            room_lines.append('  ·  '.join(f'{count} pieces × {length:g} mm' for count,length in report.cuts))
        room_lines.append('Room, door, cabinet, shed and stock are example design dimensions. '
                          'Cuts are finished lengths before saw allowance.')
        self.room_text.setPlainText('\n\n'.join(room_lines))

    def show_wiring(self):
        """Report calculated continuity and stable terminal IDs for both leads of each feeder."""
        notes = self.plan.references
        circuit = topology(self.plan)

        def name(terminal):
            key, index, rail = terminal
            return f'{key}[{index}] {rail}'

        wiring = [
            'Two-rail block plan',
            'Each listed section carries two independent rails. A is left looking from connector 0 '
            'towards 1. A geometric joint bridges each rail unless either mating terminal is insulated.',
            f'{len(notes.sections)} wired sections · {len(circuit.nets)} continuous rail nets · '
            f'{len(circuit.bridges)} conducting rail bridges at {len(self.plan.joints)} geometric joints.',
            'Insulated terminals · ' + (', '.join(f'{k}[{i}] {r}' for k,i,r in notes.gaps) or 'none'),
        ]
        for feeder, key, index in notes.feeders:
            a, b = circuit.feeds[feeder]
            wiring.append(f'{feeder} at {key}[{index}] · block rail nets {name(a)} and {name(b)}.')
        for net in circuit.nets:
            ids = sorted({t[0] for t in net})
            wiring.append(f'Net {name(min(net))} · sections ' + ', '.join(map(str, ids)))
        wiring.append('Feeders identify supply points on a pair of rails. The original circular plan '
                      'has one double-rail gap. Insulating both rails at 6[1] splits it into two '
                      'separately feedable blocks while preserving every geometric joint.')
        wiring.append('A power district has its own protected supply. A reversing section requires '
                      'isolation at both ends and a switching supply. The circular example uses a '
                      'single district and has no reversing section. Source · Digitrax KB621 and AR1 manual.')
        self.wiring_text.setPlainText('\n\n'.join(wiring))

    def generate_plan(self):
        """Open an independent editable starter after the standard unsaved-changes guard."""
        if self.window.may_leave():
            self.window._display(starter(), 'Atlas N workshop loop', None)
            self.window.start_edit()
            self.accept()

    def apply(self):
        """Publish the room and rail-boundary changes together as one undoable edit."""
        if not self.editable:
            return
        try:
            self.window.editor.apply_proposal(self.original,self.plan)
        except EditFailure as exc:
            self.window.statusBar().showMessage(str(exc))
            return
        self.window.refresh_edit()
        self.accept()


def show_references(window):
    """Open the optional collection independently of current scale and catalog filters."""
    try:
        dialog = ReferenceDialog(window)
    except (ValueError, OSError) as exc:
        window.statusBar().showMessage(f'Reference collection unavailable · {exc}')
        return
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    dialog.open()
