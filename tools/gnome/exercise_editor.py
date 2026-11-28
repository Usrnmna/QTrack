"""Exercise the production editor with real Qt controls in two isolated GNOME launches."""

from contextlib import closing
from hashlib import sha256
import json
from math import cos, dist, radians, sin
import os
from pathlib import Path
import platform
import runpy
import sqlite3
import sys
import traceback

from PySide6 import __version__ as pyside
from PySide6.QtCore import QPoint, QPointF, Qt, QTimer, qVersion
from PySide6.QtGui import QAction
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialogButtonBox,
    QFileDialog,
    QInputDialog,
    QLineEdit,
    QMessageBox,
)

from tools.gnome.exercise import select_file
from tools.gnome.exercise_library import LEFT, MIXED, check_frame
from trackplanner.desktop import MainWindow

CROSS = "n-atlas-c80.X-90"
STRAIGHT = "n-kato-unitrack.S-62"
BOARD = [[-0.25, -0.15], [0.25, -0.15], [0.25, 0.08], [0.18, 0.15], [-0.25, 0.15]]
NAME = "Crossing exchange"
EXPORT = "crossing-exchange.trackapp"


def world(pt, center, degrees):
    """Compute the expected location independently of native geometry and camera code."""
    t = radians(degrees)
    return (
        center[0] + pt[0] * cos(t) - pt[1] * sin(t),
        center[1] + pt[0] * sin(t) + pt[1] * cos(t),
    )


def expected():
    """Construct a dimension-based oracle for every rail route and all indexed endpoints."""
    center = (0.025, 0.015)
    cross = [
        world((x * 0.0449, y * 0.0449), center, 30) for x, y in [(-1, 1), (1, -1), (-1, -1), (1, 1)]
    ]
    other = world((0.031, 0), cross[3], 75)
    parts = [[1, CROSS, *center, 30], [2, STRAIGHT, *other, 75], [3, STRAIGHT, -0.13, 0.065, 340]]
    oracle = {1: dict(endpoints=cross, segments=[dict(points=cross[:2]), dict(points=cross[2:])])}
    for key, _, x, y, deg in parts[1:]:
        ends = [world((u, 0), (x, y), deg) for u in (0.031, -0.031)]
        oracle[key] = dict(endpoints=ends, segments=[dict(points=ends)])
    return dict(
        version=3,
        libraries=["n-atlas-c80", "n-kato-unitrack"],
        parts=parts,
        boundary=BOARD,
        connections=[[2, 1, 1, 3]],
    ), oracle


def assert_layout(window):
    """Check native values and visible quantities before comparing the actual canvas pixels."""
    plan = window.canvas.plan
    design, oracle = expected()
    assert list(map(list, plan.boundary)) == BOARD
    assert list(plan.libraries) == design["libraries"]
    for p, (key, definition, x, y, degrees) in zip(plan.parts, design["parts"], strict=True):
        assert (p.id, p.definition_id) == (key, definition)
        assert dist(p.center, (x, y)) < 1e-12 and abs(p.degrees - degrees) < 1e-10
        for a, b in zip(p.connectors, oracle[key]["endpoints"], strict=True):
            assert dist(a, b) < 1e-12
    (j,) = plan.joints
    assert [j.a.part_id, j.a.index, j.b.part_id, j.b.index] == design["connections"][0]
    assert dist(j.a.point, j.b.point) < 1e-12
    counts = {
        (window.bill.topLevelItem(i).data(0, Qt.ItemDataRole.UserRole) or window.bill.topLevelItem(i).text(0)): int(window.bill.topLevelItem(i).text(1))
        for i in range(window.bill.topLevelItemCount())
    }
    assert counts == {CROSS: 1, STRAIGHT: 2, "Total": 3}
    return dict(
        boundary=plan.boundary,
        parts=[[p.id, p.definition_id, *p.center, p.degrees] for p in plan.parts],
        joint=[[e.part_id, e.index, e.point] for e in (j.a, j.b)],
        quantities=counts,
    )


def navigate(window, out):
    """Verify an actual compositor resize and sample both rails and the marker at each camera pose."""
    design, oracle = expected()
    c = window.canvas

    def fit():
        return QPointF(c.width() / 2, c.height() / 2), min(
            (c.width() - 48) / 0.5, (c.height() - 48) / 0.3
        )

    def check(origin, scale, stage):
        check_frame(c, origin, scale, oracle, stage, design)

    QTest.keyClick(window, Qt.Key.Key_F)
    initial = c.size()
    check(*fit(), "fit")
    window.showMaximized()
    for _ in range(100):
        QTest.qWait(30)
        if c.size() != initial:
            break
    assert c.size() != initial
    origin, scale = fit()
    check(origin, scale, "resize")
    start, end = QPoint(40, 40), QPoint(54, 48)
    QTest.mousePress(c, LEFT, pos=start)
    QTest.mouseMove(c, end)
    QTest.mouseRelease(c, LEFT, pos=end)
    origin += QPointF(end - start)
    check(origin, scale, "pan")
    next(a for a in window.findChildren(QAction) if a.text() == "Zoom in").trigger()
    anchor = QPointF(c.width() / 2, c.height() / 2)
    check(anchor + (origin - anchor) * 1.25, scale * 1.25, "zoom")
    QTest.keyClick(window, Qt.Key.Key_F)
    check(*fit(), "fit")
    assert window.grab().save(str(out / "editor.png"))
    return [initial.toTuple(), c.size().toTuple()]


def dialog_text(callback, value, multiline=False):
    """Fill the active Qt input dialog while the actual action's nested event loop runs."""

    def enter():
        d = QApplication.activeModalWidget()
        assert isinstance(d, QInputDialog)
        if multiline:
            d.setTextValue(value)
        else:
            QTest.keyClicks(d.findChild(QLineEdit), value)
        d.accept()

    QTimer.singleShot(90, enter)
    callback()


def answer(choice):
    def choose():
        d = QApplication.activeModalWidget()
        assert isinstance(d, QMessageBox), d
        d.button(choice).click()

    QTimer.singleShot(100, choose)


def save_as(window, path, action, *, cancel=False):
    """Select a destination through Save As and confirm overwrite when requested."""
    action.trigger()
    dialog = window.findChild(QFileDialog)
    assert QTest.qWaitForWindowExposed(dialog)
    dialog.setDirectory(str(path.parent))
    edit = dialog.findChild(QLineEdit, "fileNameEdit")
    edit.selectAll()
    QTest.keyClicks(edit, path.name)
    QTest.qWait(120)
    buttons = dialog.findChild(QDialogButtonBox)
    if path.is_file() and not cancel:
        answer(QMessageBox.StandardButton.Yes)
    QTest.mouseClick(
        buttons.button(
            QDialogButtonBox.StandardButton.Cancel
            if cancel
            else QDialogButtonBox.StandardButton.Save
        ),
        LEFT,
    )
    QTest.qWait(100)
    assert not window.findChildren(QFileDialog)


def place(window, definition, x, y):
    p = window.panel
    p.catalog.setCurrentIndex(p.catalog.findData(definition))
    p.place.click()
    pt = window.canvas.world_to_view().map(QPointF(x, y)).toPoint()
    QTest.mouseClick(window.canvas, LEFT, pos=pt)


def pose(panel, key, x, y, degrees):
    panel.parts.setCurrentIndex(panel.parts.findData(str(key)))
    panel.x.setValue(x)
    panel.y.setValue(y)
    panel.angle.setValue(degrees)
    panel.pose.click()


def reopen(window, name):
    (item,) = window.listing.findItems(name, Qt.MatchFlag.MatchExactly)
    window.listing.setCurrentItem(item)
    window.reopen_button.click()


def edit(window, out):
    """Create the oracle layout and exercise undo grouping, modal guards, and atomic failures."""
    w, p = window, window.panel
    assert not w.library.entries()
    if hasattr(w, "units"):
        w.units.setCurrentIndex(w.units.findData("m"))
    dialog_text(w.new_action.trigger, NAME)
    QTest.qWait(150)
    dialog_text(p.boundary.click, "\n".join(f"{x}, {y}" for x, y in BOARD), True)
    w.undo_action.trigger()
    assert len(w.canvas.plan.boundary) == 4
    w.redo_action.trigger()
    assert len(w.canvas.plan.boundary) == 5
    w.canvas.fit_view()
    for name, x, y in [(CROSS, 0, 0), (STRAIGHT, 0.12, 0), (STRAIGHT, -0.12, 0.07)]:
        place(w, name, x, y)
    pose(p, 1, 0, 0, 0)
    pose(p, 3, -0.13, 0.065, -20)
    p.parts.setCurrentIndex(p.parts.findData("2"))
    p.moving.setCurrentIndex(1)
    p.fixed.setCurrentIndex(next(i for i in range(p.fixed.count()) if p.fixed.itemData(i) == ("1", 3)))
    p.connect_button.click()
    joined = w.canvas.plan
    assert len(joined.joints) == 1
    p.moving.setCurrentIndex(1)
    p.disconnect_button.click()
    assert not w.canvas.plan.joints
    w.undo_action.trigger()
    assert w.canvas.plan == joined
    w.redo_action.trigger()
    assert not w.canvas.plan.joints
    w.undo_action.trigger()
    # Drag the crossing once, including intermediate pointer events. One Undo restores both tracks.
    c = w.canvas
    start = c.world_to_view().map(QPointF(0, 0)).toPoint()
    QTest.mousePress(c, LEFT, pos=start)
    for d in (QPoint(8, 4), QPoint(16, 9)):
        QTest.mouseMove(c, start + d)
    QTest.mouseRelease(c, LEFT, pos=start + d)
    assert w.canvas.plan != joined and w.canvas.plan.parts[1] != joined.parts[1]
    w.undo_action.trigger()
    assert w.canvas.plan == joined
    pose(p, 1, 0.025, 0.015, 30)
    assert_layout(w)
    w.save_action.trigger()
    assert not w.editor.dirty and w.library.reopen(w.displayed_id)[1] == w.canvas.plan
    saved = w.canvas.plan
    pose(p, 1, 0.035, 0.025, 40)
    w.undo_action.trigger()
    assert not w.editor.dirty and not w.save_action.isEnabled()
    w.redo_action.trigger()
    unsaved = w.canvas.plan
    answer(QMessageBox.StandardButton.Cancel)
    assert not w.close() and w.canvas.plan == unsaved and w.editor.dirty
    # A real shared reader lock makes the writer's eventual commit fail.
    with closing(sqlite3.connect(w.library.path)) as reader:
        reader.execute("BEGIN")
        reader.execute("SELECT * FROM plans").fetchall()
        answer(QMessageBox.StandardButton.Save)
        assert not w.close() and "locked" in w.statusBar().currentMessage()
        assert w.library.reopen(w.displayed_id)[1] == saved and w.canvas.plan == unsaved
    w.save_action.trigger()
    assert not w.editor.dirty and w.library.reopen(w.displayed_id)[1] == unsaved
    w.undo_action.trigger()
    w.save_action.trigger()
    assert w.canvas.plan == saved and not w.editor.dirty
    p.parts.setCurrentIndex(p.parts.findData("2"))
    p.moving.setCurrentIndex(1)
    p.connect_button.click()
    assert not p.connect_button.isEnabled() and w.canvas.plan == saved
    prior = out / "prior.trackapp"
    prior.write_bytes(b"pre-existing destination")
    save_as(w, prior, w.export_action, cancel=True)
    locked = out / "read-only"
    locked.mkdir()
    target = locked / prior.name
    target.write_bytes(prior.read_bytes())
    locked.chmod(0o555)
    try:
        save_as(w, target, w.export_action)
        assert "Cannot export" in w.statusBar().currentMessage() and w.canvas.plan == saved
        assert target.read_bytes() == prior.read_bytes() == b"pre-existing destination"
    finally:
        locked.chmod(0o755)
    export = out / EXPORT
    save_as(w, export, w.export_action)
    observations = assert_layout(w)
    sizes = navigate(w, out)
    select_file(w, export)
    assert w.editor is None and w.copy_action.isEnabled()
    assert_layout(w)
    source = out / MIXED.name
    source.write_bytes(MIXED.read_bytes())
    select_file(w, source)
    w.copy_action.trigger()
    assert w.editor and w.displayed_id is not None
    pose(p, 3, 0.09, -0.04, 28)
    w.save_action.trigger()
    assert not w.editor.dirty and w.canvas.plan.parts[2].degrees == 28
    save_as(w, out / "recovered.trackapp", w.backup_action)
    assert source.read_bytes() == MIXED.read_bytes() == (out / "recovered.trackapp").read_bytes()
    # Discard a final uncommitted move on close. Restart must see the earlier commit.
    pose(p, 3, 0.15, -0.04, 37)
    assert w.editor.dirty
    answer(QMessageBox.StandardButton.Discard)
    assert w.close()
    return observations, sizes


def run(window, out, mode):
    """Verify restart and backup independently of first-process editor objects."""
    if mode == "edit":
        return edit(window, out)
    first = out.parent / "edit"
    assert len(window.library.entries()) == 2
    reopen(window, MIXED.stem)
    assert window.canvas.plan.parts[2].degrees == 28
    assert (
        window.library.original(window.displayed_id)
        == (first / MIXED.name).read_bytes()
        == MIXED.read_bytes()
    )
    reopen(window, NAME)
    window.edit_action.trigger()
    observed = assert_layout(window)
    sizes = navigate(window, out)
    select_file(window, first / EXPORT)
    assert observed == assert_layout(window) and window.editor is None
    window.close()
    return observed, sizes


def main():
    """Enter the real module entry point, preserve audit failures in the process exit status."""
    assert __debug__
    out, mode = Path(sys.argv[1]).resolve(), sys.argv[2]
    app = QApplication(["TrackPlanner"])

    def exercise():
        try:
            (w,) = [v for v in app.topLevelWidgets() if isinstance(v, MainWindow)]
            assert QTest.qWaitForWindowExposed(w)
            assert app.platformName() in ("wayland", "xcb") and "GNOME" in os.getenv(
                "XDG_CURRENT_DESKTOP", ""
            )
            assert w.library.path.is_relative_to(out.parent / "data")
            report = dict(
                mode=mode,
                pid=os.getpid(),
                session=os.getenv("XDG_SESSION_TYPE"),
                backend=app.platformName(),
                monitor=w.screen().name(),
                window_scale=w.devicePixelRatioF(),
                screen_scale=w.screen().devicePixelRatio(),
                python=platform.python_version(),
                qt=qVersion(),
                pyside=pyside,
                sqlite=sqlite3.sqlite_version,
            )
            result, sizes = run(w, out, mode)
            report.update(
                observed=result,
                expected=expected()[0],
                canvas_sizes=sizes,
                export_sha256=sha256((out.parent / "edit" / EXPORT).read_bytes()).hexdigest(),
            )
            (out / "result.json").write_text(json.dumps(report, indent=2) + "\n")
        except BaseException:
            traceback.print_exc()
            app.exit(1)

    QTimer.singleShot(300, exercise)
    runpy.run_module("trackplanner", run_name="__main__")


if __name__ == "__main__":
    main()
