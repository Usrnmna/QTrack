"""Qualify train checks and shunting on Wayland, reopening native copies in fresh processes."""

import os
import subprocess
import sys
import tempfile
from dataclasses import replace
from math import dist, isclose
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox

from tools.gnome.exercise import select_file
from tools.gnome.exercise_editor import save_as
from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, serialize
from trackplanner.flex import Flex
from trackplanner.importer import open_plan
from trackplanner.train_panel import ExtensionDialog

EXAMPLES = Path(__file__).resolve().parents[2] / "docs/examples"
YARD = EXAMPLES / "switching-yard.trackplan"


def capture(widget, directory, name):
    """Capture the exposed controls with their actual Wayland window scale."""
    if directory:
        QTest.qWait(150)
        assert widget.grab().save(str(directory / name))


def pick_siding(dock):
    dock.tabs.setCurrentIndex(0)
    dock.start.setCurrentText("Track 8 · 1 → 0")
    dock.train.setCurrentText("Long freight")
    assert dock.start.currentData() == (8, 1, 0)


def stage(root, name, images):
    app = QApplication([])
    assert (
        app.platformName() == "wayland" and "GNOME" in os.environ["XDG_CURRENT_DESKTOP"]
    )
    w = MainWindow(root / ("library-" + name))
    w.resize(1150, 760)
    w.show()
    assert QTest.qWaitForWindowExposed(w)
    QTest.qWait(200)
    print(
        name,
        os.environ["TRACKPLANNER_CATALOG"],
        app.platformName(),
        w.screen().name(),
        "scale",
        w.windowHandle().devicePixelRatio(),
        flush=True,
    )
    backend_a = root / "sqlite-yard.trackplan"
    backend_b = root / "file-yard.trackplan"
    select_file(w, {"create": YARD, "reverse": backend_a, "verify": backend_b}[name])
    assert w.canvas.plan.trains
    w.trains.action.trigger()
    dock = w.trains
    if name != "create":
        expected = open_plan(YARD)
        plan = w.canvas.plan
        assert len(plan.parts) == 10 and len(plan.joints) == 9
        assert plan.parts[:-1] == expected.parts and plan.joints[:-1] == expected.joints
        added, old = plan.joints[-1].a, plan.joints[-1].b
        assert (added.part_id, added.index, old.part_id, old.index) == (10, 1, 9, 0)
        assert dist(added.point, old.point) < 1e-12 and plan.trains == expected.trains
        assert dock.branch.currentIndex() == 0 and dock.drive.session is None
        pick_siding(dock)
        assert isclose(dock.rows[0].available, 0.381) and isclose(
            dock.rows[0].margin, 0.081
        )
        print(
            "Reopened 10 sections, 9 indexed joints, both profiles, usable 381 mm, spare 81 mm."
        )
        if name == "reverse":
            w.copy_action.trigger()
            save_as(w, backend_b, w.native_action)
        else:
            assert open_plan(backend_a) == plan
        w.close()
        return

    w.copy_action.trigger()
    w.panel.hide()
    w.dock.hide()
    dock.action.trigger()
    dock.start.setCurrentText("Track 8 · 1 → 0")
    assert isclose(dock.rows[0].margin, 0.054)
    dock.train.setFocus()
    QTest.keyClick(dock.train, Qt.Key.Key_End)
    assert isclose(dock.rows[0].margin, -0.046)
    dock.locate.setFocus()
    QTest.keyClick(dock.locate, Qt.Key.Key_Space)
    assert dock.marker.isVisible() and w.canvas.selected == 8
    capture(w, images, "train-siding.png")
    original = w.editor.plan
    for accept in (False, True):
        dock.repair.click()
        dialog = next(d for d in w.findChildren(ExtensionDialog) if d.isVisible())
        assert QTest.qWaitForWindowExposed(dialog)
        assert "81 mm spare" in dialog.summary.text()
        if accept:
            capture(dialog, images, "train-extension.png")
            dialog.buttons.button(QDialogButtonBox.StandardButton.Ok).click()
        else:
            QTest.keyClick(dialog, Qt.Key.Key_Escape)
            assert w.editor.plan is original and not w.editor.can_undo
        QTest.qWait(60)
    assert isclose(dock.rows[0].margin, 0.081)
    w.undo_action.trigger()
    assert w.editor.plan is original and isclose(dock.rows[0].margin, -0.046)
    w.redo_action.trigger()
    assert isclose(dock.rows[0].available, 0.381)
    dock.branch.setCurrentIndex(1)
    save_as(w, backend_a, w.native_action)
    w.save_action.trigger()
    # Drive the original two-section siding so the hand-calculated car location stays fixed.
    select_file(w, YARD)
    dock.action.trigger()
    dock.tabs.setCurrentIndex(1)
    drive = dock.drive
    drive.start.setCurrentText("Track 7 · 0 → 1")
    drive.place.click()
    drive.speed.setValue(200)
    drive.run.click()
    QTest.qWait(250)
    drive.stop.click()
    assert drive.session.body[0][1] > 0
    for _ in range(8):
        drive.step.click()
    assert drive.session.occupied() == {3, 4}
    dock.branch.setCurrentIndex(1)
    drive.direction.setCurrentIndex(1)
    for _ in range(8):
        drive.step.click()
    assert drive.session.occupied() == {8, 9}
    drive.detach.click()
    drive.direction.setCurrentIndex(0)
    for _ in range(8):
        drive.step.click()
    assert drive.session.occupied() == {4, 9}
    (parked,) = drive.session.parked[1]
    assert parked[0] == (9, 0, 1) and isclose(parked[2] - parked[1], 0.120)
    w.canvas.fit_view()
    capture(w, images, "train-shunting.png")
    print(
        "Clear turnout → siding → uncouple. Locomotive on 4, stationary 120 mm car on 9."
    )
    # Add the independently specified freehand fixture beside the unmodified Garden geometry.
    garden = EXAMPLES / "garden-overpass.trackplan"
    select_file(w, garden)
    w.copy_action.trigger()
    assert w.editor is not None and not w.editor.plan.trains
    ed = Editor(open_plan(garden))
    ed.place_flex(
        "g-piko.35208", (1.0, 0.4), 0, Flex("freehand", (0.1, 0, 0.2, 0.05, 0.3, 0.15))
    )
    variant = root / "garden-with-test-trains.trackplan"
    variant.write_bytes(serialize(replace(ed.plan, trains=original.trains)))
    select_file(w, variant)
    dock.action.trigger()
    dock.tabs.setCurrentIndex(0)
    for train_name, margin, rad in (
        ("Short local", 0.005, 0.05),
        ("Long freight", -0.005, -0.05),
    ):
        dock.train.setCurrentText(train_name)
        for kind, expected in (("Flex radius", rad), ("Under bridge", margin)):
            index = next(i for i, r in enumerate(dock.rows) if r.kind == kind)
            dock.results.setCurrentRow(index)
            dock.locate.click()
            assert dock.marker.isVisible() and isclose(
                dock.rows[index].margin, expected
            )
    capture(w, images, "train-overpass.png")
    print("Freehand minimum 300 mm. Bridge clearance 90 mm with margins +5 and −5 mm.")
    w.close()


def main():
    if len(sys.argv) == 4:
        root, name, images = sys.argv[1:]
        stage(Path(root), name, Path(images) if images else None)
        return
    images = sys.argv[1] if len(sys.argv) == 2 else ""
    with tempfile.TemporaryDirectory() as root:
        for name, backend in (
            ("create", "sqlite"),
            ("reverse", "file"),
            ("verify", "sqlite"),
        ):
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "tools.gnome.exercise_trains",
                    root,
                    name,
                    images,
                ],
                env={**os.environ, "TRACKPLANNER_CATALOG": backend},
                check=True,
            )


if __name__ == "__main__":
    main()
