"""Phase 6 fixtures for finding positions, on-demand repair, and whole-plan images."""
import json
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog

from trackplanner import editing
from trackplanner.desktop import MainWindow
from trackplanner.plan_inspection import check_geometry, PngDialog

STRAIGHT = "n-atlas-c80.S-127"
CURVE = "g-piko.35213"
HOLE = ((-.12, .05), (.12, .05), (.12, .14), (-.12, .14))
LEFT = Qt.MouseButton.LeftButton


def base_board():
    editor = editing.Editor(editing.empty_layout())
    editor.set_board(editor.plan.boundary, [HOLE])
    return editor


def issue_fixture(kind):
    """Build one positive case and return the command that independently repairs it."""
    ed = base_board()
    if kind == "edge":
        ed.place(STRAIGHT, (.45, 0))
        repair = lambda: ed.transform(1, (0, 0), 0)
    elif kind == "opening":
        # The centerline is outside the opening. Only a narrow strip of trackbed enters it.
        ed.place(STRAIGHT, (0, .049))
        repair = lambda: ed.transform(1, (0, 0), 0)
    elif kind == "duplicate":
        ed.place(STRAIGHT, (0, 0))
        ed.place(STRAIGHT, (0, 0), 360)
        repair = lambda: ed.transform(2, (0, -.1), 0)
    elif kind == "unjoined":
        ed.place(STRAIGHT, (0, 0))
        ed.place(STRAIGHT, (.127, 0))
        repair = lambda: ed.join_aligned((1, 0), (2, 1))
    elif kind == "transition":
        ed.place(STRAIGHT, (0, 0))
        other = "n-tomix-finetrack.1801"
        ed.place(other, (.0635 + .07, 0))
        repair = lambda: ed.transform(2, (.2, -.1), 0)
    return ed, repair


def export_fixture():
    """Board spans x ±0.5 m, opening y 0.05–0.14 m, outlying straight ends at x 0.8635 m."""
    editor = base_board()
    editor.place(STRAIGHT, (.8, 0))
    editor.place(STRAIGHT, (-.3, -.1))
    return editor


class PlanGeometryTests(unittest.TestCase):
    def test_each_finding_locates_ids_and_clears_after_repair(self):
        for kind in ("edge", "opening", "duplicate", "unjoined", "transition"):
            with self.subTest(kind=kind):
                editor, repair = issue_fixture(kind)
                snapshot = editor.plan
                findings = check_geometry(snapshot, editor.definitions)
                self.assertEqual([f.kind for f in findings], [kind])
                finding = findings[0]
                if kind == "edge":
                    self.assertGreaterEqual(finding.point[0], .5)
                if kind == "opening":
                    self.assertTrue(.05 <= finding.point[1] <= .14)
                if kind in ("unjoined", "transition"):
                    self.assertEqual(finding.ends, ((1, 0), (2, 1)))
                    self.assertAlmostEqual(finding.point[0], .0635)
                self.assertIs(snapshot, editor.plan)
                self.assertEqual(len(snapshot.joints), 0)
                repair()
                self.assertEqual(check_geometry(editor.plan, editor.definitions), [])

    def test_enclosed_opening_tangent_and_concave_outer_edges(self):
        ed = editing.Editor(editing.empty_layout())
        ed.place(STRAIGHT, (0, 0))
        edge = max(y for x, y in ed.part(1).beds[0])
        hole = ((-.001, -.001), (.001, -.001), (.001, .001), (-.001, .001))
        ed.set_board(ed.plan.boundary, [hole])
        self.assertEqual([f.kind for f in check_geometry(ed.plan, ed.definitions)], ["opening"])
        ed.set_board(((-.2, -.1), (.2, -.1), (.2, edge), (-.2, edge)), [])
        self.assertEqual(check_geometry(ed.plan, ed.definitions), [])
        ed.set_board(((-.2,-.1), (.2,-.1), (.2,.1), (.01,.1), (.01,0),
                      (-.01,0), (-.01,.1), (-.2,.1)), [])
        self.assertEqual([f.kind for f in check_geometry(ed.plan, ed.definitions)], ["edge"])

    def test_closed_loop_open_siding_and_diamond_controls(self):
        ed = editing.Editor(editing.empty_layout())
        ed.set_board(((-4,-4), (4,-4), (4,4), (-4,4)), [])
        ed.place(CURVE, (0, 0))
        for i in range(1, 12):
            ed.attach(CURVE, 0, (i,1))
        ed.join_aligned((12,1),(1,0))
        self.assertEqual(len(ed.plan.joints), 12)
        self.assertEqual(check_geometry(ed.plan, ed.definitions), [])
        ed = editing.Editor(editing.empty_layout())
        ed.place("n-atlas-c80.T-4L", (0, 0))
        ed.attach(STRAIGHT, 0, (1,2))
        self.assertEqual(check_geometry(ed.plan, ed.definitions), [])
        ed.attach("n-atlas-c80.X-90", 0, (1,0))
        self.assertEqual(check_geometry(ed.plan, ed.definitions), [])


class InspectionControlsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.window = MainWindow(self.root)
        self.addCleanup(self.window.deleteLater)
        self.addCleanup(self.window.hide)
        self.window.show()
        self.assertTrue(QTest.qWaitForWindowExposed(self.window))
        QTest.qWait(120)

    def load(self, editor, editing_enabled):
        """Open a native fixture via the normal file reader and optionally start a local copy."""
        path = self.root / "fixture.trackplan"
        path.write_bytes(editing.serialize(editor.plan))
        self.window.open_file(str(path))
        if editing_enabled:
            self.window.copy_action.trigger()
        QTest.qWait(100)

    def test_geometry_dock_locate_repair_and_rerun(self):
        w = self.window
        dock = w.inspection
        for kind in ("edge", "opening", "duplicate", "unjoined", "transition"):
            with self.subTest(kind=kind):
                ed, _ = issue_fixture(kind)
                self.load(ed, True)
                snapshot = w.editor.plan
                before = (w.editor.can_undo, w.editor.can_redo)
                dock.check_action.trigger()
                self.app.processEvents()
                self.assertEqual(dock.results.count(), 1)
                QTest.mouseClick(dock.locate, LEFT)
                self.assertTrue(dock.marker.isVisible())
                self.assertEqual(dock.marker.finding.kind, kind)
                self.assertIs(w.editor.plan, snapshot)
                self.assertEqual(before, (w.editor.can_undo, w.editor.can_redo))
                if kind == "unjoined":
                    self.assertEqual(w.panel.selected_id(), 1)
                    other = next(i for i in range(w.panel.fixed.count())
                                 if w.panel.fixed.itemData(i) == ("2", 1))
                    w.panel.fixed.setCurrentIndex(other)
                    QTest.mouseClick(w.panel.connect_button, LEFT)
                    self.assertEqual(len(w.editor.plan.joints), 1)
                else:
                    w.panel.x.setValue(0)
                    w.panel.y.setValue(-.15)
                    QTest.mouseClick(w.panel.pose, LEFT)
                self.assertFalse(dock.marker.isVisible())
                QTest.mouseClick(dock.again, LEFT)
                self.assertEqual(dock.results.count(), 0)
                self.assertIn("No findings", dock.summary.text())
                w.undo_action.trigger()

    def test_read_only_png_survives_failed_destination_and_picker_cancellation(self):
        # A read-only file may contain a recorded gap. Both open ends remain inspectable.
        record = json.loads(Path("tests/fixtures/atlas-pair.trackapp").read_bytes())
        record["parts"][1][2] += .01
        src = self.root / "original.trackapp"
        raw = json.dumps(record).encode()
        src.write_bytes(raw)
        self.window.open_file(str(src))
        dock = self.window.inspection
        self.assertTrue(dock.png_action.isEnabled())
        self.assertTrue(dock.check_action.isEnabled())
        self.assertIsNone(self.window.editor)
        snapshot = self.window.canvas.plan
        dock.png_action.trigger()
        dialog = next(d for d in self.window.findChildren(PngDialog) if d.isVisible())
        dialog.write(str(src))
        self.assertIn("original source", dialog.info.text())
        self.assertEqual(src.read_bytes(), raw)
        QTest.mouseClick(dialog.buttons.button(QDialogButtonBox.StandardButton.Save), LEFT)
        picker = next(d for d in dialog.findChildren(QFileDialog) if d.isVisible())
        picker.reject()
        self.assertTrue(dialog.isVisible())
        dest = self.root / "inspection.png"
        dialog.write(str(dest))
        self.assertFalse(QImage(str(dest)).isNull())
        self.assertIs(self.window.canvas.plan, snapshot)
        with self.assertRaises(editing.JointAlignmentError):
            editing.serialize(snapshot)

    def test_export_dimensions_extent_pixels_and_camera_in_both_modes(self):
        self.load(export_fixture(), False)
        w = self.window
        for editable in (False, True):
            with self.subTest(editable=editable):
                if editable:
                    w.copy_action.trigger()
                c = w.canvas
                c.zoom(5, QPointF(50,50))
                QTest.mousePress(c, LEFT, pos=QPoint(10,10))
                QTest.mouseMove(c, QPoint(30,25))
                QTest.mouseRelease(c, LEFT, pos=QPoint(30,25))
                self.assertFalse(c.rect().contains(c.world_to_view().map(QPointF(.8,0)).toPoint()))
                pose = (c.scale, QPointF(c.offset), c.fitted)
                snapshot = c.plan
                history = (w.undo_action.isEnabled(), w.redo_action.isEnabled())
                for cancel in (True, False):
                    w.inspection.png_action.trigger()
                    dialog = next(d for d in w.findChildren(PngDialog) if d.isVisible())
                    dialog.width_px.setValue(800)
                    dialog.height_px.setValue(400)
                    if cancel:
                        dialog.reject()
                    else:
                        QTest.mouseClick(dialog.buttons.button(QDialogButtonBox.StandardButton.Save), LEFT)
                        picker = next(d for d in dialog.findChildren(QFileDialog) if d.isVisible())
                        path = self.root / f"plan-{editable}.png"
                        picker.selectFile(str(path))
                        picker.accept()
                        self.app.processEvents()
                        image = QImage(str(path))
                        self.assertEqual(image.size().toTuple(), (800,400))
                        # Image x covers [-.5, .8635] m fitted to [24, 776] px.
                        scale = 752 / 1.3635
                        def color(x, y):
                            return image.pixelColor(round(24 + (x+.5)*scale), round(200-y*scale)).name()
                        self.assertEqual(color(.8,0), "#c6d1cf")
                        self.assertEqual(color(-.3,-.1), "#c6d1cf")
                        self.assertNotEqual(color(0,.1), "#ffffff")
                        self.assertEqual(color(.2,.1), "#ffffff")
                        self.assertEqual(image.pixelColor(5,200).name(), "#ffffff")
                        self.assertEqual(image.pixelColor(790,200).name(), "#ffffff")
                    self.assertIs(c.plan, snapshot)
                    self.assertEqual(pose, (c.scale,c.offset,c.fitted))
                    self.assertEqual(history, (w.undo_action.isEnabled(), w.redo_action.isEnabled()))
