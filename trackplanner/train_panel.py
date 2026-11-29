"""Optional dock for checking rolling stock against connected track."""

from dataclasses import replace

from PySide6.QtCore import QSignalBlocker, Qt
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
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .canvas import LayoutCanvas
from .editing import EditFailure
from .plan_inspection import Finding, FindingMarker, locate_on_canvas
from .train_checks import check_train, extend_siding
from .train_routes import Railway
from .trains import Train, default_train
from .units import editable_length_text, length_text, parse_length


def leg_text(leg):
    key, a, b = leg
    return f"Track {key} · {a} → {b}"


def fill(combo, items, preferred=None):
    """Repopulate a selector without recursive signals, retaining an available previous choice."""
    with QSignalBlocker(combo):
        combo.clear()
        for text, value in items:
            combo.addItem(text, value)
            if value == preferred:
                combo.setCurrentIndex(combo.count() - 1)


class TrainDock(QDockWidget):
    """Build operating indexes on demand and keep the open checker synchronized with edits."""

    def __init__(self, window):
        super().__init__("Train workshop", window)
        self.window = window
        self.rail = None
        self.rows = []
        self.marker = FindingMarker(window.canvas)
        body = QWidget()
        layout = QVBoxLayout(body)
        form = QFormLayout()
        layout.addLayout(form)
        self.train, self.turnout, self.branch = QComboBox(), QComboBox(), QComboBox()
        train_row = QHBoxLayout()
        train_row.addWidget(self.train, 1)
        self.edit_train = QPushButton("Profile…")
        self.edit_train.clicked.connect(self.profile_dialog)
        train_row.addWidget(self.edit_train)
        form.addRow("&Train", train_row)
        form.addRow("Turn&out", self.turnout)
        form.addRow("&Points", self.branch)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)
        page = QWidget()
        self.check_layout = QVBoxLayout(page)
        interval = QFormLayout()
        self.start, self.end = QComboBox(), QComboBox()
        interval.addRow("Usable &from", self.start)
        interval.addRow("Usable &through", self.end)
        self.check_layout.addLayout(interval)
        self.results = QListWidget()
        self.results.setWordWrap(True)
        self.results.setAccessibleName("Train check results")
        self.check_layout.addWidget(self.results)
        self.locate = QPushButton("&Locate")
        self.check_layout.addWidget(self.locate)
        self.repair = QPushButton("Preview e&xtension…")
        self.repair.clicked.connect(self.preview_extension)
        self.check_layout.addWidget(self.repair)
        self.tabs.addTab(page, "Checks")
        self.drive = DrivePage(self)
        self.tabs.addTab(self.drive, "Shunting")
        self.tabs.currentChanged.connect(lambda _: self.drive.timer.stop())
        self.setWidget(body)
        window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, self)
        self.hide()
        self.action = window.measure_action.parent().addAction(
            "Train workshop…", self.open
        )
        self.train.currentIndexChanged.connect(self.drive.clear)
        self.train.currentIndexChanged.connect(self.refresh)
        self.turnout.currentIndexChanged.connect(self.show_points)
        self.branch.currentIndexChanged.connect(self.set_points)
        self.start.currentIndexChanged.connect(self.set_interval)
        self.end.currentIndexChanged.connect(self.refresh)
        self.locate.clicked.connect(self.locate_row)
        self.results.itemActivated.connect(self.locate_row)
        self.results.currentRowChanged.connect(self.select_result)
        self.visibilityChanged.connect(self.visibility)

    def visibility(self, visible):
        if visible:
            self.sync()
        else:
            self.drive.timer.stop()
            self.marker.hide()

    def open(self):
        self.window.catalog_action.setChecked(False)
        self.show()
        self.raise_()
        self.sync()
        self.train.setFocus()

    def reset(self):
        """Discard session choices when a different document is opened, even with reused IDs."""
        self.rail = None
        self.drive.clear()
        self.marker.hide()

    def sync(self):
        """Preserve choices across revisions of the current plan. Defer hidden checks until opened."""
        plan = self.window.canvas.plan
        self.action.setEnabled(plan is not None)
        if self.drive.session and self.drive.session.rail.plan is not plan:
            self.drive.clear()
        if not self.isVisible() or plan is None:
            return
        self.edit_train.setEnabled(self.window.editor is not None)
        if self.rail and self.rail.plan is plan:
            self.select_result_enabled()
            return
        self.drive.clear()
        previous = self.rail
        self.rail = Railway(plan)
        if previous:
            for key, pos in previous.points.items():
                if self.rail.turnouts.get(key) == previous.turnouts[key]:
                    self.rail.set_points(key, pos)
        defs = self.window.browser.definitions
        gauge = (
            defs[plan.parts[0].definition_id].system.gauge_m if plan.parts else 0.009
        )
        self.roster = plan.trains or (default_train(gauge),)
        fill(
            self.train,
            ((t.name, t.name) for t in self.roster),
            self.train.currentData() if previous else None,
        )
        fill(
            self.turnout,
            ((f"Track {key}", key) for key in self.rail.turnouts),
            self.turnout.currentData() if previous else None,
        )
        self.show_points()
        self.set_starts(previous is not None)

    def show_points(self):
        key = self.turnout.currentData()
        options = self.rail.turnouts.get(key, ())
        labels = []
        for i, leg in enumerate(options):
            part = self.rail.parts[key]
            shape = self.window.browser.definitions[part.definition_id].shape
            name = leg_text(leg)
            if shape in ("sectional_turnout", "traced_turnout", "left_turnout"):
                name = ("Through" if i == 0 else "Diverging") + " · " + name
            labels.append((name, i))
        fill(self.branch, labels, self.rail.points.get(key))
        self.branch.setEnabled(bool(options))

    def set_points(self):
        key = self.turnout.currentData()
        if key is not None:
            try:
                if self.drive.session:
                    self.drive.session.throw(key, self.branch.currentIndex())
                else:
                    self.rail.set_points(key, self.branch.currentIndex())
            except ValueError as exc:
                self.window.statusBar().showMessage(str(exc))
                self.show_points()
                return
            self.set_starts(True)

    def set_starts(self, preserve):
        active = [leg for leg in self.rail.paths if self.rail.active(leg)]
        fill(
            self.start,
            ((leg_text(leg), leg) for leg in active),
            self.start.currentData() if preserve else None,
        )
        fill(
            self.drive.start,
            ((leg_text(leg), leg) for leg in active),
            self.drive.start.currentData() if preserve else None,
        )
        self.drive.place.setEnabled(bool(active))
        self.set_interval()

    def set_interval(self):
        """Offer only reachable ends. The open-end choice tracks a newly added extension."""
        self.route = self.rail.walk(self.start.currentData())
        choices = [("End of route", None)] + [
            (leg_text(leg), leg) for leg in self.route
        ]
        fill(self.end, choices, self.end.currentData())
        self.refresh()

    def refresh(self):
        if not self.rail or self.train.currentIndex() < 0:
            return
        end = self.end.currentData()
        route = (
            self.route[: self.route.index(end) + 1] if end in self.route else self.route
        )
        train = self.roster[self.train.currentIndex()]
        self.rows = check_train(
            self.rail, route, train, self.window.browser.definitions
        )
        current = self.results.currentRow()
        self.results.clear()
        for result in self.rows:
            self.results.addItem(result.describe(train, self.window.canvas.unit))
        self.results.setCurrentRow(max(0, min(current, len(self.rows) - 1)))
        self.locate.setEnabled(bool(self.rows))
        self.select_result(self.results.currentRow())

    def locate_row(self, *_):
        row = self.results.currentRow()
        if row >= 0:
            result = self.rows[row]
            finding = Finding(
                result.kind, self.results.item(row).text(), result.parts, result.point
            )
            locate_on_canvas(self.window, finding, self.marker)

    def select_result(self, index):
        self.marker.hide()
        self.select_result_enabled()

    def select_result_enabled(self):
        self.repair.setEnabled(
            bool(
                self.window.editor
                and self.results.currentRow() == 0
                and self.rows
                and self.rows[0].kind == "Usable length"
                and self.rows[0].failed
            )
        )

    def profile_dialog(self):
        dialog = TrainDialog(self)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()

    def preview_extension(self):
        """Validate the candidate separately before opening its Apply/Cancel preview."""
        last = self.end.currentData()
        route = (
            self.route[: self.route.index(last) + 1]
            if last in self.route
            else self.route
        )
        try:
            proposal = extend_siding(self.window.editor, route)
        except EditFailure as exc:
            self.window.statusBar().showMessage(str(exc))
            return
        dialog = ExtensionDialog(self, proposal)
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        dialog.open()


class ExtensionDialog(QDialog):
    """Show added geometry and fit margin. Cancel discards the detached snapshot."""

    def __init__(self, dock, proposal):
        super().__init__(dock.window)
        self.setWindowTitle("Preview siding extension")
        self.resize(620, 400)
        window = dock.window
        original = window.editor.plan
        part = proposal.parts[-1]
        joint = proposal.joints[-1]
        view = LayoutCanvas()
        view.set_plan(proposal)
        view.drop_preview = (part, (joint.a.point,))
        view.preview_group = (part,)
        reading = dock.rows[0]
        run = part.paths[0].samples[-1][0]
        unit = window.canvas.unit

        def length(value):
            return f"{length_text(value, unit)} {unit}"

        gap = reading.margin + run
        margin = f"{length(abs(gap))} {'spare' if gap >= 0 else 'shortfall'}"
        self.summary = QLabel(
            f"Add {part.definition_id} ({length(run)}) · "
            f"{joint.a.part_id}[{joint.a.index}] ↔ {joint.b.part_id}[{joint.b.index}]"
            f"\nUsable {length(reading.available + run)} · "
            f"{length(-reading.margin)} shortfall → {margin}"
        )
        self.summary.setWordWrap(True)
        self.buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        self.buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Apply")
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)

        def apply():
            window.command(window.editor.apply_proposal, original, proposal)
            if window.editor.plan is proposal:
                dock.end.setCurrentIndex(0)

        self.accepted.connect(apply)
        layout = QVBoxLayout(self)
        layout.addWidget(view)
        layout.addWidget(self.summary)
        layout.addWidget(self.buttons)


class TrainDialog(QDialog):
    """Update the matching named profile or add one to the native plan under a new name."""

    def __init__(self, dock):
        super().__init__(dock.window)
        self.setWindowTitle("Train profile")
        self.dock = dock
        self.original = dock.window.editor.plan
        train = dock.roster[dock.train.currentIndex()]
        self.unit = dock.window.canvas.unit
        layout = QVBoxLayout(self)
        form = QFormLayout()
        layout.addLayout(form)
        self.name = QLineEdit(train.name)
        form.addRow("Train name", self.name)
        self.lengths = QLineEdit(
            ", ".join(editable_length_text(v, self.unit) for v in train.vehicles)
        )
        form.addRow(f"Coupled lengths ({self.unit})", self.lengths)
        self.lengths.setToolTip("Locomotive first, then cars, separated by commas")
        for field, label in (
            ("radius", "Minimum radius"),
            ("height", "Vehicle height"),
            ("width", "Vehicle width"),
            ("wheelbase", "Design vehicle pivot spacing"),
        ):
            value = getattr(train, field)
            widget = QLineEdit(
                editable_length_text(value, self.unit) if value is not None else ""
            )
            widget.setPlaceholderText("Unknown")
            setattr(self, field, widget)
            form.addRow(f"{label} ({self.unit})", widget)
        self.source = QLineEdit(train.source)
        form.addRow("Dimension source", self.source)
        self.message = QLabel("Enter a new name to add another profile.")
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save
            | QDialogButtonBox.StandardButton.Cancel
        )
        self.save = buttons.button(QDialogButtonBox.StandardButton.Save)
        buttons.accepted.connect(self.store)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def store(self):
        """Parse exact editable dimensions and publish one validated roster edit."""
        try:
            limits = [
                parse_length(field.text(), self.unit) if field.text().strip() else None
                for field in (self.radius, self.height, self.width, self.wheelbase)
            ]
            vehicles = tuple(
                parse_length(text, self.unit) for text in self.lengths.text().split(",")
            )
            train = Train(
                self.name.text().strip(), vehicles, *limits, self.source.text().strip()
            )
            by_name = {entry.name: entry for entry in self.original.trains}
            by_name[train.name] = train
            editor = self.dock.window.editor
            editor.apply_proposal(
                self.original, replace(self.original, trains=tuple(by_name.values()))
            )
        except ValueError as exc:
            self.message.setText(str(exc))
            return
        self.dock.window.refresh_edit()
        self.dock.train.setCurrentText(train.name)
        self.accept()


class DrivePage(QWidget):
    """Operate a disposable shunting session with elapsed-time running or exact joint steps."""

    def __init__(self, dock):
        super().__init__()
        from PySide6.QtCore import QElapsedTimer, QTimer
        from PySide6.QtWidgets import QSpinBox

        self.dock = dock
        self.session = None
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.clock = QElapsedTimer()
        self.timer.timeout.connect(self.tick)
        form = QFormLayout()
        self.start = QComboBox()
        self.direction = QComboBox()
        self.direction.addItems(["Forward", "Reverse"])
        self.speed = QSpinBox()
        self.speed.setRange(1, 1000)
        self.speed.setSuffix(" mm/s")
        self.speed.setValue(100)
        form.addRow("Place rear &at", self.start)
        form.addRow("&Direction", self.direction)
        form.addRow("&Speed", self.speed)
        self.place = QPushButton("Place train at start")
        self.run, self.stop = QPushButton("Run"), QPushButton("Stop")
        self.step = QPushButton("Move to next joint")
        self.attach, self.detach = (
            QPushButton("Couple"),
            QPushButton("Uncouple last car"),
        )
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(self.place)
        controls = QHBoxLayout()
        controls.addWidget(self.run)
        controls.addWidget(self.stop)
        layout.addLayout(controls)
        layout.addWidget(self.step)
        controls = QHBoxLayout()
        controls.addWidget(self.attach)
        controls.addWidget(self.detach)
        layout.addLayout(controls)
        layout.addWidget(self.status)
        layout.addStretch()
        self.place.clicked.connect(self.begin)
        self.step.clicked.connect(self.next_joint)
        self.run.clicked.connect(self.running)
        self.stop.clicked.connect(self.timer.stop)
        self.attach.clicked.connect(lambda: self.change_coupler(True))
        self.detach.clicked.connect(lambda: self.change_coupler(False))
        self.direction.currentIndexChanged.connect(self.timer.stop)
        self.clear()

    def clear(self):
        self.timer.stop()
        self.session = None
        self.draw()

    def begin(self):
        """Start only if the entire coupled train fits on the active track ahead."""
        from .shunting import Session

        self.timer.stop()
        try:
            session = Session(
                self.dock.rail,
                self.dock.roster[self.dock.train.currentIndex()],
                self.start.currentData(),
            )
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        self.session = session
        self.direction.setCurrentIndex(0)
        self.draw()

    def running(self):
        self.clock.start()
        self.timer.start()

    def tick(self):
        """Use elapsed wall time so speed does not depend on repaint or timer frequency."""
        seconds = self.clock.restart() / 1000
        if seconds:
            self.advance(seconds * self.speed.value() / 1000)

    def advance(self, distance):
        forward = self.direction.currentIndex() == 0
        moved = self.session.move(distance if forward else -distance)
        self.draw()
        if moved + 1e-12 < distance:
            self.timer.stop()
            self.status.setText(
                self.status.text() + "\nStopped at route limit or parked car."
            )

    def next_joint(self):
        self.timer.stop()
        spans = (
            self.session.body
            if self.direction.currentIndex() == 0
            else self.session.flipped(self.session.body)
        )
        leg, _, hi = spans[-1]
        distance = self.dock.rail.paths[leg][-1][0] - hi
        if distance < 1e-12:
            leg = self.dock.rail.next(leg)
            distance = self.dock.rail.paths[leg][-1][0] if leg else 0.001
        self.advance(distance)

    def change_coupler(self, attach):
        self.timer.stop()
        try:
            if attach:
                self.session.couple()
            else:
                self.session.uncouple()
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        self.draw()

    def draw(self):
        """Update the canvas and accessible per-vehicle occupancy, including detached cars."""
        canvas = self.dock.window.canvas
        session = self.session
        for button in (self.run, self.stop, self.step, self.attach, self.detach):
            button.setEnabled(session is not None)
        if session is None:
            self.status.setText("Choose a start and place the train.")
            canvas.vehicle_traces = {}
        else:
            lines = []
            for index, spans in sorted(session.vehicles().items()):
                label = "Locomotive" if index == 0 else f"Car {index}"
                state = "parked" if index in session.parked else "coupled"
                tracks = ", ".join(map(str, sorted(session.sections(spans))))
                lines.append(f"{label} · {state} · track {tracks}")
            self.status.setText("\n".join(lines))
            canvas.vehicle_traces = session.traces()
        canvas.update()
