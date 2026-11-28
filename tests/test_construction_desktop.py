"""Walk the construction controls on offscreen Qt or a real desktop, including a fresh process."""

import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from PySide6.QtCore import QPoint, QPointF, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (
    QApplication,
    QDialogButtonBox,
    QLineEdit,
    QPushButton,
)

from tools.gnome.exercise import select_file
from tools.gnome.exercise_editor import dialog_text, reopen
from trackplanner import elevation
from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, empty_layout, serialize

OK = QDialogButtonBox.StandardButton.Ok
LEFT = Qt.MouseButton.LeftButton
ATLAS = "n-atlas-c80.S-127"


def assert_build(check, plan):
    """Compare reopened geometry with independent drawing dimensions, in metres and degrees."""
    (hole,) = plan.openings
    xs, ys = zip(*hole)
    check.assertAlmostEqual(max(xs) - min(xs), 0.3, delta=1e-6)
    check.assertAlmostEqual(max(ys) - min(ys), 0.2, delta=1e-6)
    check.assertEqual(plan.libraries, ("n-atlas-c80",))
    check.assertEqual(len(plan.parts), 9)
    check.assertEqual(len(plan.joints), 8)
    check.assertEqual(
        {frozenset(((j.a.part_id, j.a.index), (j.b.part_id, j.b.index))) for j in plan.joints},
        {frozenset(((i, 1), (i + 1, 0))) for i in range(1, 9)},
    )
    upper = plan.profiles[1]
    paths = elevation.directed_paths(plan)
    run = elevation.stations(upper.legs, paths)[-1][0]
    check.assertAlmostEqual(run, math.pi, delta=1e-6)
    check.assertAlmostEqual(upper.grade(run), 3.1831, delta=0.0001)
    check.assertEqual([(p.start_z, p.end_z) for p in plan.profiles], [(0, 0.1), (0.1, 0.2)])
    overlaps = [
        r for r in elevation.crossings(plan, upper, upper.structures[0], paths) if r[1][0] <= 4
    ]
    check.assertEqual(len(overlaps), 4)
    for _, _, _, gap in overlaps:
        check.assertAlmostEqual(gap, 0.085, delta=1e-6)
    p = plan.parts[-1]
    check.assertAlmostEqual(p.paths[0].samples[-1][0], math.pi / 4, delta=1e-6)
    check.assertEqual(p.headings, (180, 270))
    check.assertAlmostEqual(p.connectors[1][0], 0.5, delta=1e-6)
    check.assertAlmostEqual(p.connectors[1][1], -0.5, delta=1e-6)


def reopen_process(directory):
    """Launch QTrack with the other catalog and reopen both the library and the native file."""
    app = QApplication([])
    w = MainWindow(directory)
    w.show()
    assert QTest.qWaitForWindowExposed(w)
    check = unittest.TestCase()
    check.assertIn(os.environ["TRACKPLANNER_CATALOG"], w.catalog_status.text())
    reopen(w, "Construction")
    assert_build(check, w.canvas.plan)
    select_file(w, directory / "combined.trackplan")
    assert_build(check, w.canvas.plan)
    w.copy_action.trigger()
    w.panel.parts.setCurrentIndex(w.panel.parts.findData("9"))
    w.reshape_action.trigger()
    form = app.activeModalWidget()
    form.sweep.setText("-60")
    form.buttons.button(OK).click()
    check.assertAlmostEqual(w.editor.part(9).paths[0].samples[-1][0], math.pi / 6, delta=1e-6)
    w.undo_action.trigger()
    assert_build(check, w.canvas.plan)
    w.close()


class ConstructionDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.w = MainWindow(self.root)
        self.w.resize(1140, 790)
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))

    def form(self, action):
        action.trigger()
        dialog = self.app.activeModalWidget()
        self.assertTrue(QTest.qWaitForWindowExposed(dialog))
        return dialog

    def capture(self, widget, name):
        target = os.environ.get("QTRACK_CONSTRUCTION_CAPTURES")
        if target:
            QTest.qWait(180)
            self.assertGreaterEqual(
                widget.summary.height(), widget.summary.heightForWidth(widget.summary.width())
            )
            self.assertEqual(self.app.platformName(), "wayland")
            self.assertGreater(widget.devicePixelRatioF(), 1)
            print(
                f"{name}: {widget.screen().name()}, Qt buffer scale {widget.devicePixelRatioF():g}"
            )
            self.assertTrue(widget.grab().save(str(Path(target) / f"{name}.png")))

    def apply(self, dialog):
        button = dialog.buttons.button(OK)
        button.setFocus()
        QTest.keyClick(button, Qt.Key.Key_Space)
        self.app.processEvents()
        if self.app.activeModalWidget() is not None:
            self.fail(dialog.summary.text())

    def test_build_save_restart_and_cross_catalog(self):
        w = self.w
        dialog_text(w.new_action.trigger, "Construction")
        w.elevation_action.trigger()
        w.elevation.helix.click()
        h = self.app.activeModalWidget()
        # Choose by library identity, independently of the display brand/localization.
        h.system.setCurrentIndex(
            next(
                i
                for i in range(h.system.count())
                if h.system.itemData(i).startswith("n-atlas-c80.")
            )
        )
        self.assertIn("Adjacent clearance unknown", h.summary.text())
        h.deck.setText("15 mm")
        h.preview.click()
        self.assertIn("margin unknown", h.summary.text())
        h.envelope.setText("80 mm")
        h.preview.click()
        self.assertIn("85 mm", h.summary.text())
        self.capture(h, "helix-design")
        self.apply(h)
        self.assertEqual(len(w.canvas.plan.parts), 8)
        w.elevation.profiles.setCurrentIndex(1)
        self.assertIn("Per revolution", w.elevation.summary.text())
        self.assertIn("85 mm", w.elevation.assets.item(0).text())
        w.elevation_action.trigger()

        f = self.form(w.flex_action)
        f.system.setCurrentIndex(
            next(
                i
                for i in range(f.system.count())
                if f.system.itemData(i).startswith("n-atlas-c80.")
            )
        )
        f.mode.setCurrentIndex(1)
        f.sweep.setText("-90")
        self.apply(f)
        p = w.panel
        p.moving.setCurrentIndex(0)
        ix = next(i for i in range(p.fixed.count()) if tuple(p.fixed.itemData(i)) == ("8", 1))
        p.fixed.setCurrentIndex(ix)
        p.connect_button.click()
        self.assertEqual(len(w.canvas.plan.joints), 8)

        b = self.form(w.board_action)
        generate = next(
            btn for btn in b.findChildren(QPushButton) if btn.text() == "Generate outline"
        )
        b.style.setCurrentIndex(1)
        generate.click()
        next(btn for btn in b.findChildren(QPushButton) if btn.text() == "Add opening").click()
        b.points.setPlainText("-150, 400\n150, 400\n150, 600\n-150, 600")
        b.preview.click()
        self.assertIn("300 mm × 200 mm", b.summary.text())
        # Move an opening handle with the pointer, then restore the measured rectangle by keyboard.
        pt = b.canvas.world_to_view().map(QPointF(-0.15, 0.4)).toPoint()
        QTest.mousePress(b.canvas, LEFT, pos=pt)
        QTest.mouseMove(b.canvas, pt + QPoint(10, 0))
        QTest.mouseRelease(b.canvas, LEFT, pos=pt + QPoint(10, 0))
        self.assertNotAlmostEqual(b.rings[1][0][0], -0.15)
        b.points.setPlainText("-150, 400\n150, 400\n150, 600\n-150, 600")
        b.preview.click()
        generate.click()
        b.contour.setCurrentIndex(1)
        self.assertIn("300 mm × 200 mm", b.summary.text())
        self.assertIn("300 mm", b.edge_length.text())
        QTest.keyClick(b.points, Qt.Key.Key_Down)
        self.assertIn("200 mm", b.edge_length.text())
        self.capture(b, "board-opening")
        self.apply(b)
        assert_build(self, w.canvas.plan)
        before = w.canvas.plan
        b = self.form(w.board_action)
        b.margin.setText("-3")
        next(btn for btn in b.findChildren(QPushButton) if btn.text() == "Generate outline").click()
        self.assertIn("nonnegative", b.summary.text())
        QTest.keyClick(b, Qt.Key.Key_Escape)
        self.assertIs(w.canvas.plan, before)
        w.undo_action.trigger()
        self.assertEqual(w.canvas.plan.openings, ())
        w.redo_action.trigger()
        assert_build(self, w.canvas.plan)
        w.save_action.trigger()
        self.assertFalse(w.editor.dirty)
        chooser = self.form(w.native_action)
        chooser.setDirectory(str(self.root))
        chooser.findChild(QLineEdit, "fileNameEdit").setText("combined.trackplan")
        chooser.accept()
        self.app.processEvents()
        self.assertTrue((self.root / "combined.trackplan").is_file())
        evidence = os.environ.get("QTRACK_CONSTRUCTION_EXAMPLE")
        if evidence:
            Path(evidence).write_bytes((self.root / "combined.trackplan").read_bytes())
        dest = self.root / "existing.trackapp"
        dest.write_bytes(b"previous export")
        w.export_action.trigger()
        self.assertIn("native", w.statusBar().currentMessage())
        w.export_file(dest)
        self.assertEqual(dest.read_bytes(), b"previous export")
        self.assertIs(w.editor.saved, before)
        backend = "file" if "sqlite" in w.catalog_status.text() else "sqlite"
        proc = subprocess.run(
            [sys.executable, "-m", "tests.test_construction_desktop", str(self.root)],
            env=dict(os.environ, TRACKPLANNER_CATALOG=backend),
            capture_output=True,
            check=False,
            text=True,
            timeout=45,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_follow_trackbeds_and_reshape_outer_contour(self):
        w = self.w
        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        for x in (-0.0635, 0.0635):
            ed.place(ATLAS, (x, 0), 90)
        path = self.root / "narrow.trackapp"
        path.write_bytes(serialize(ed.plan))
        select_file(w, path, w.import_action)
        w.edit_action.trigger()
        original = w.editor.plan
        dialog = self.form(w.board_action)
        dialog.margin.setText("10 mm")
        next(
            btn for btn in dialog.findChildren(QPushButton) if btn.text() == "Generate outline"
        ).click()
        self.assertGreater(len(dialog.rings[0]), 4)
        generated = dialog.rings[0]
        self.apply(dialog)
        self.assertEqual(w.canvas.plan.boundary, generated)
        dialog = self.form(w.board_action)
        # Expand the complete generated contour by 10% about the origin using the
        # keyboard coordinate editor, keeping all the narrow-neck vertices intact.
        dialog.points.setPlainText(
            "\n".join(f"{1100 * x:.12g}, {1100 * y:.12g}" for x, y in generated)
        )
        self.apply(dialog)
        self.assertAlmostEqual(w.canvas.plan.boundary[0][0], generated[0][0] * 1.1, delta=1e-9)
        w.undo_action.trigger()
        self.assertEqual(w.canvas.plan.boundary, generated)
        w.undo_action.trigger()
        self.assertIs(w.canvas.plan, original)
        self.assertIs(w.editor.saved, original)

    def test_ramp_garden_and_sectional_compatibility(self):
        w = self.w
        root = Path(__file__).resolve().parents[1]
        select_file(w, root / "docs/examples/garden-overpass.trackplan")
        w.elevation_action.trigger()
        w.elevation.profiles.setCurrentText("Bridge deck")
        self.assertIn("clearance 90 mm", w.elevation.assets.item(0).text())
        select_file(w, root / "tests/fixtures/atlas-pair.trackapp")
        w.copy_action.trigger()
        if not w.elevation.isVisible():
            w.elevation_action.trigger()

        def ramp():
            form = self.app.activeModalWidget()
            form.name.setText("Ramp")
            form.add.click()
            form.z[1].setValue(0.00254)
            form.commit()

        QTimer.singleShot(80, ramp)
        w.elevation.new.click()
        self.assertIn("+2%", w.elevation.summary.text())
        self.assertEqual(w.canvas.plan.profiles[-1].name, "Ramp")
        w.undo_action.trigger()
        self.assertEqual(w.canvas.plan.profiles, ())
        w.redo_action.trigger()
        w.save_action.trigger()
        self.assertFalse(w.editor.dirty)

    def test_gap_previews_and_freehand_handles(self):
        w = self.w
        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        ed.place(ATLAS, (0.381, 0))
        path = self.root / "gap.trackapp"
        path.write_bytes(serialize(ed.plan))
        select_file(w, path, w.import_action)
        w.edit_action.trigger()
        before = w.editor.saved
        g = self.form(w.gap_action)
        g.preview.click()
        self.assertIn("1[0]", g.summary.text())
        self.assertIs(w.editor.plan, before)
        self.capture(g, "sectional-closure")
        QTest.keyClick(g, Qt.Key.Key_Escape)
        self.assertFalse(w.undo_action.isEnabled())
        g = self.form(w.gap_action)
        g.preview.click()
        self.apply(g)
        self.assertEqual(len(w.canvas.plan.parts), 4)
        w.undo_action.trigger()
        self.assertIs(w.canvas.plan, before)
        w.redo_action.trigger()
        self.assertEqual(len(w.canvas.plan.joints), 3)
        w.undo_action.trigger()
        w.panel.parts.setCurrentIndex(w.panel.parts.findData("2"))
        w.panel.y.setValue(0.01)
        w.panel.pose.click()
        before = w.canvas.plan
        g = self.form(w.gap_action)
        g.preview.click()
        self.assertFalse(g.buttons.button(OK).isEnabled())
        self.assertIs(w.editor.plan, before)
        self.assertEqual(len(w.editor.saved.parts), 2)
        g.flex.click()
        g.preview.click()
        self.assertIn("minimum radius", g.summary.text())
        self.apply(g)
        self.assertEqual(len(w.canvas.plan.joints), 2)
        w.undo_action.trigger()
        self.assertIs(w.canvas.plan, before)
        f = self.form(w.flex_action)
        f.mode.setCurrentIndex(2)
        f.preview.click()
        self.assertTrue(f.canvas.handles)
        pt = f.canvas.world_to_view().map(QPointF(*f.canvas.handles[1])).toPoint()
        QTest.mousePress(f.canvas, LEFT, pos=pt)
        QTest.mouseMove(f.canvas, pt + QPoint(0, -12))
        QTest.mouseRelease(f.canvas, LEFT, pos=pt + QPoint(0, -12))
        self.assertNotEqual(f.controls[0].text(), "100, 0")
        self.capture(f, "freehand-flex")
        self.apply(f)
        self.assertEqual(w.canvas.plan.parts[-1].flex.kind, "freehand")


if __name__ == "__main__":
    reopen_process(Path(sys.argv[1]))
