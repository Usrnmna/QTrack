"""Optional offline layouts with guided exercises using the normal editor commands."""
import json
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDockWidget, QFormLayout, QLabel,
    QPushButton, QScrollArea, QVBoxLayout, QWidget,
)

from .editor_help import editor_text as tr
from .importer import parse_plan
from .units import length_text


# Instance numbers refer to the packaged snapshots. Distances are in canonical meters.
LESSONS = {
    "oval": ("Oval", "Measure one curve on the closed oval.",
             ((2,0,1),), .12966923677691877),
    "station": ("Station", "Measure the two straight sections beside the station platform.",
                ((1,0,1),(2,0,1)), .254),
    "siding": ("Board with a siding", "Follow the turnout’s diverging exit onto the siding.",
               ((1,0,1),(2,0,2),(4,0,1)), .38055657052124386),
}


def command_label(action):
    """Include the command's currently bound native shortcut when one is available."""
    key = action.shortcut().toString(QKeySequence.SequenceFormat.NativeText)
    return f"{action.text()} ({key})" if key else action.text()


class PracticeDock(QDockWidget):
    """Offer independent practice layouts and keep their instructions visible while editing."""

    def __init__(self, window):
        super().__init__(tr("Guided practice"), window)
        self.window = window
        panel = QWidget()
        layout = QVBoxLayout(panel)
        self.lesson = QComboBox()
        self.lesson.setAccessibleName(tr("Guided practice"))
        for key, (name, *_) in LESSONS.items():
            self.lesson.addItem(tr(name), key)
        self.open_button = QPushButton(tr("Open exercise"))
        self.instructions = QLabel()
        self.instructions.setWordWrap(True)
        self.instructions.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.instructions.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.instructions.setMinimumWidth(210)
        layout.addWidget(self.lesson)
        layout.addWidget(self.open_button)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(self.instructions)
        layout.addWidget(scroll, 1)
        self.setWidget(panel)
        self.lesson.currentIndexChanged.connect(self.refresh)
        window.units.currentIndexChanged.connect(self.refresh)
        self.open_button.clicked.connect(self.load)
        self.refresh()

    def refresh(self):
        """Build the exercise from actual action labels, shortcuts and preferred length units."""
        window = self.window
        _, goal, legs, meters = LESSONS[self.lesson.currentData()]
        unit = window.units.currentData()
        route = "\n".join(f"#{part}    {entry} → {exit_}" for part, entry, exit_ in legs)
        steps = [
            tr(goal),
            tr("1. Choose {open}, then {fit}.").format(open=self.open_button.text(),
                                                       fit=command_label(window.fit_action)),
            tr("2. Open {measure} in {view}. For each section below, select its number and direction, then choose {add}.").format(
                measure=window.measure_action.text(), view=tr("&View").replace("&",""), add=tr("Add section")),
            route,
            tr("3. Check {along} against {distance}. Choose {close}, then {save} to keep your own copy.").format(
                along=tr("Along track"), distance=f"{length_text(meters, unit)} {unit}", close=tr("Close"),
                save=command_label(window.save_action)),
        ]
        self.instructions.setText("\n\n".join(steps))

    def load(self):
        """Open a fresh editable example, guarding current edits before replacing the active layout."""
        key = self.lesson.currentData()
        try:
            examples = json.loads(Path(__file__).with_name("practice-layouts.json").read_bytes())
            plan = parse_plan(json.dumps(examples[key]).encode())
        except (OSError, KeyError, ValueError) as exc:
            self.window.statusBar().showMessage(str(exc))
            return
        if self.window.may_leave():
            self.window._display(plan, self.lesson.currentText(), None)
            self.window.start_edit()

def show_editor_help(window):
    """Display localized gesture guidance and the shortcuts actually bound in this session."""
    dialog = QDialog(window)
    dialog.setWindowTitle(tr("Editor commands"))
    dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
    layout = QVBoxLayout(dialog)
    gestures = QLabel(tr("Drag a catalog article onto the board. Hold Shift while dropping to bypass connector snapping."))
    gestures.setWordWrap(True)
    layout.addWidget(gestures)
    commands = QFormLayout()
    layout.addLayout(commands)
    for action, purpose in (
        (window.fit_action, "Frame the board and all placed track."),
        (window.measure_action, "Select directed sections to measure a route through a turnout."),
        (window.undo_action, "Step back through edits and selections."),
        (window.redo_action, "Replay an undone step."),
        (window.save_action, "Keep the current working layout in the local library."),
    ):
        description = QLabel(tr(purpose))
        description.setWordWrap(True)
        commands.addRow(command_label(action), description)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close)
    buttons.button(QDialogButtonBox.StandardButton.Close).setText(tr("Close"))
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.resize(480, 265)
    dialog.open()
