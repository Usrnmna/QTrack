"""Phase 6 pointer gestures on the normal catalog and canvas controls."""
import math
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog

from trackplanner import elevation
from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, empty_layout
from trackplanner.plan_inspection import PngDialog
from trackplanner.catalog import active_catalog
from tools.gnome.exercise_editor import reopen

LEFT = Qt.MouseButton.LeftButton
KEY = Qt.Key
PIKO = "g-piko.35213"
STRAIGHT = "n-atlas-c80.S-127"


class MagneticWorkshop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name)
        self.launch()

    def launch(self):
        self.w = MainWindow(self.root)
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.resize(1220, 800)
        self.w.show()
        self.w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))
        self.b, self.c = self.w.browser, self.w.canvas

    def begin(self, destination, key=None):
        """Drag an actual leaf row or product tile across the splitter."""
        grid = self.b.tabs.currentIndex()
        source = self.b.gallery if grid else self.b.tree
        item = self.b.items_by_key[key or self.b.selected_key()][grid]
        source.scrollToItem(item)
        self.app.processEvents()
        viewport = source.viewport()
        self.source = source
        self.release_pos = viewport.mapFromGlobal(self.c.mapToGlobal(destination))
        QTest.mousePress(viewport, LEFT, pos=source.visualItemRect(item).center())
        QTest.mouseMove(viewport, self.release_pos)
        self.app.processEvents()
        self.assertIsNotNone(self.c.drop_preview)

    def release(self, shift=False):
        QTest.mouseRelease(self.source.viewport(), LEFT,
                           Qt.KeyboardModifier.ShiftModifier if shift else Qt.KeyboardModifier.NoModifier,
                           pos=self.release_pos)
        self.app.processEvents()
        self.assertIsNone(self.c.drop_preview)

    def screen(self, point):
        self.app.processEvents()
        return self.c.world_to_view().map(QPointF(*point)).toPoint()

    def counts(self, parts, joints):
        self.assertEqual((len(self.c.plan.parts), len(self.c.plan.joints)), (parts, joints))

    def capture(self, name, widget=None):
        directory = os.environ.get("QTRACK_PHASE6_IMAGES")
        if directory:
            self.assertEqual(self.app.platformName(), "wayland")
            self.assertTrue((widget or self.w).grab().save(str(Path(directory) / (name + ".png"))))

    def test_01_first_launch_two_drops_and_undo(self):
        self.assertTrue(self.w.editor and self.b.tree.isVisible() and self.c.isVisible())
        self.assertEqual(self.b.tabs.currentIndex(), 0)
        self.assertFalse(self.w.editor.dirty)
        self.assertNotIn("*", self.w.windowTitle())
        for repeat in (False, True):
            if repeat:
                self.w.grid.setChecked(True)
                self.w.grid.click()
                self.assertFalse(self.c.show_grid)
            self.begin(self.c.rect().center())
            self.release()
            self.counts(1, 0)
            target = self.c.plan.parts[0].connectors[1]
            self.begin(self.screen(target))
            self.assertEqual(self.c.drop_preview[1][0], target)
            self.capture("first-drag")
            self.release()
            self.counts(2, 1)
            self.w.undo_action.trigger()
            self.counts(1, 0)
            self.w.undo_action.trigger()
            self.counts(0, 0)

    def test_indexed_transition_and_toy_catalog_drops(self):
        """Preview each numbered connector on the real canvas, release, then undo the drop."""
        adapter, toy = "n-kato-unitrack.20-045", "toy-brio.33341"
        for base, article, matches in (
            ("n-kato-unitrack.S-62", adapter, {(0, 0), (0, 1)}),
            ("n-minitrix.14907", adapter, {(1, 0), (1, 1)}),
            (toy, toy, {(0, 1), (1, 0)}),
        ):
            self.w._display(empty_layout(), "Mating fixture", None)
            self.w.start_edit()
            self.w.command(self.w.editor.place, base, (0, 0))
            self.w.clear_track_selection()
            self.b.search.setText(article)
            for index in (0, 1):
                for fixed in (0, 1):
                    with self.subTest(base=base, index=index, fixed=fixed):
                        self.b.end.setCurrentIndex(self.b.end.findData(index))
                        self.begin(self.screen(self.c.plan.parts[0].connectors[fixed]), article)
                        expected = (index, fixed) in matches
                        self.assertEqual(bool(self.c.proposed_joints), expected)
                        self.release()
                        self.counts(2, int(expected))
                        if expected:
                            joint, = self.c.plan.joints
                            self.assertEqual((joint.a.index, joint.b.index), (index, fixed))
                        self.w.undo_action.trigger()

    def test_list_click_to_place_retains_catalog(self):
        key = self.b.selected_key()
        point = self.c.rect().center()
        world = self.c.world_to_view().inverted()[0].map(point.toPointF())
        self.b.place.click()
        QTest.mouseClick(self.c, LEFT, pos=point)
        self.counts(1, 0)
        part, = self.c.plan.parts
        self.assertEqual((part.definition_id, part.center), (key, world.toTuple()))
        self.assertTrue(self.b.tree.isVisible())
        self.w.undo_action.trigger()
        self.counts(0, 0)

    def test_shift_toggle_sensitivity_grid_restart(self):
        self.b.search.setText("S-127")
        self.begin(self.c.rect().center(), STRAIGHT)
        self.release()
        part, = self.c.plan.parts
        target = self.screen(part.connectors[1])
        destination = target + QPoint(-9, 0)
        self.begin(destination, STRAIGHT)
        self.assertTrue(self.c.drop_preview[1])
        QTest.keyPress(self.source, KEY.Key_Shift)
        free = self.c.drop_preview[0]
        self.assertFalse(self.c.drop_preview[1])
        self.release(shift=True)
        QTest.keyRelease(self.source, KEY.Key_Shift)
        self.counts(2, 0)
        self.assertEqual(self.c.plan.parts[-1], free)
        visible_gap = math.dist(free.connectors[0], part.connectors[1]) * self.c.scale
        self.assertGreater(visible_gap, 1)
        self.assertLess(visible_gap, 14)
        self.w.undo_action.trigger()
        self.begin(destination, STRAIGHT)
        QTest.keyPress(self.source, KEY.Key_Shift)
        QTest.keyRelease(self.source, KEY.Key_Shift)
        self.assertTrue(self.c.drop_preview[1])
        self.release()
        self.counts(2, 1)
        self.w.undo_action.trigger()
        self.w.snap.setFocus()
        QTest.keyClick(self.w.snap, KEY.Key_Space)
        self.assertFalse(self.w.snap.isChecked())
        self.begin(target, STRAIGHT)
        self.assertFalse(self.c.drop_preview[1])
        self.release()
        self.counts(2, 0)
        self.w.preferences_action.trigger()
        prefs = self.app.activeModalWidget()
        prefs.spacing.setCurrentText("Fixed")
        prefs.metric_grid.setValue(10)
        prefs.imperial_grid.setValue(.25)
        prefs.sensitivity.setCurrentText("Low")
        self.assertAlmostEqual(.127/self.c.grid_step(), 12.7)
        self.w.units.setCurrentIndex(self.w.units.findData("in"))
        self.c.zoom(1.25)
        self.assertAlmostEqual(.127/self.c.grid_step(), 20)
        self.capture("grid-preferences", prefs)
        prefs.accept()
        self.assertTrue(self.w.save())
        self.w.close()
        self.launch()
        self.assertFalse(self.w.snap.isChecked())
        reopen(self.w, "Untitled layout")
        self.counts(2, 0)
        self.assertAlmostEqual(.127/self.c.grid_step(), 20)
        self.assertEqual(self.w.sensitivity, "Low")
        self.w.snap.click()
        self.counts(2, 0)

    def test_atlas_reverse_curve_branch(self):
        """Join the No. 5 branch, reverse curve and straight using the startup list."""
        from tests.test_catalog_qualification import ATLAS, ATLAS_POINTS_MM, BRANCH_MM, EXIT_DEG
        from tests.test_hornby_oval import indexed_joints

        self.b.scale.setCurrentText("N")
        self.b.series.setCurrentIndex(self.b.series.findData("n-atlas-code55"))
        self.counts(0, 0)
        for i, (key, fixed_end) in enumerate(zip(ATLAS, (None, 2, 1), strict=True)):
            target = (-.24, -.025) if fixed_end is None else self.c.plan.parts[-1].connectors[fixed_end]
            self.begin(self.screen(target), key)
            if i:
                self.assertEqual(indexed_joints(self.c.proposed_joints), [(i+1, 0, i, fixed_end)])
            self.release()
            if i == 1:
                before_straight = self.c.plan
        self.counts(3, 2)
        plan = self.c.plan
        self.assertNotIn((1, 1), self.w.editor.occupied())
        self.w.undo_action.trigger()
        self.assertEqual(self.c.plan, before_straight)
        self.w.redo_action.trigger()
        self.assertEqual(self.c.plan, plan)
        a, b, c = plan.parts
        origin = a.connectors[0]
        for point, expected in zip((a.connectors[2], b.connectors[1], c.connectors[1]), ATLAS_POINTS_MM):
            local = tuple((v-o)*1000 for v, o in zip(point, origin))
            self.assertLess(math.dist(local, expected), 1e-6)
        self.assertAlmostEqual(math.remainder(c.headings[1]-EXIT_DEG, 360), 0, delta=1e-9)
        self.w.measure_action.trigger()
        dialog = self.app.activeModalWidget()
        dialog.next.setCurrentIndex(next(i for i in range(dialog.next.count())
                                         if tuple(dialog.next.itemData(i)) == (1, 0, 2)))
        for _ in ATLAS:
            dialog.add.click()
        self.assertEqual(dialog.legs, [(1, 0, 2), (2, 0, 1), (3, 0, 1)])
        run, _ = elevation.route_distances(plan, dialog.legs, dialog.paths)
        self.assertAlmostEqual(run*1000, BRANCH_MM, delta=1e-6)
        self.assertIn("458.8301 mm", dialog.summary.text())
        dialog.reject()

    def test_hornby_tt_oval(self):
        """Build the R1 oval on the startup board and measure it through the View menu."""
        from tests.test_hornby_oval import ARTICLES, CIRCUIT_MM, TOL_MM, indexed_joints

        self.counts(0, 0)
        self.assertTrue(self.w.snap.isChecked())
        self.assertEqual(self.w.sensitivity, "Standard")
        self.b.scale.setCurrentText("TT")
        self.b.series.setCurrentIndex(self.b.series.findData("tt-hornby"))
        self.assertEqual(self.b.series.currentData(), "tt-hornby")
        # At zero rotation the straight's dragged end 0 lies 83 mm east of its midpoint.
        for i, article in enumerate(ARTICLES):
            target = self.c.plan.parts[-1].connectors[1] if i else (.083, -.267)
            self.assertIn(article, self.b.items_by_key)
            self.begin(self.screen(target), article)
            if i == 13:
                before = self.c.plan
                self.assertEqual(indexed_joints(self.c.proposed_joints),
                                 [(14, 0, 13, 1), (14, 1, 1, 0)])
            self.release()
        self.counts(14, 14)
        self.assertEqual(len(self.w.editor.occupied()), 28)
        closed = self.c.plan
        self.w.undo_action.trigger()
        self.assertEqual(self.c.plan, before)
        self.counts(13, 12)
        self.w.redo_action.trigger()
        self.assertEqual(self.c.plan, closed)
        self.w.measure_action.trigger()
        dialog = self.app.activeModalWidget()
        dialog.next.setCurrentIndex(next(i for i in range(dialog.next.count())
                                         if tuple(dialog.next.itemData(i)) == (1, 0, 1)))
        for _ in ARTICLES:
            self.assertTrue(dialog.add.isEnabled())
            dialog.add.click()
        self.assertFalse(dialog.add.isEnabled())
        self.assertEqual(dialog.legs, [(i, 0, 1) for i in range(1, 15)])
        run, direct = elevation.route_distances(dialog.plan, dialog.legs, dialog.paths)
        self.assertAlmostEqual(run * 1000, CIRCUIT_MM, delta=TOL_MM)
        self.assertAlmostEqual(direct * 1000, 0, delta=TOL_MM)
        self.assertIn("2009.61 mm", dialog.summary.text())
        dialog.reject()

    def test_piko_loop_preview_history_and_controls(self):
        self.w.preferences_action.trigger()
        prefs = self.app.activeModalWidget()
        prefs.spacing.setCurrentText("Fixed")
        prefs.metric_grid.setValue(50)
        prefs.accept()
        self.w.grid.setChecked(True)
        self.b.search.setText("35213")
        self.begin(self.c.rect().center(), PIKO)
        self.release()
        for i in range(1, 12):
            self.begin(self.screen(self.c.plan.parts[-1].connectors[1]), PIKO)
            if i == 11:
                self.assertEqual(len(self.c.proposed_joints), 2)
                self.capture("loop-preview")
            self.release()
        self.counts(12, 12)
        self.assertEqual(len(self.w.editor.occupied()), 24)
        self.w.undo_action.trigger()
        self.counts(11, 10)
        self.w.redo_action.trigger()
        self.assertTrue(self.w.save())
        reopen(self.w, "Untitled layout")
        self.counts(12, 12)
        plan = self.c.plan
        paths = elevation.directed_paths(plan)
        legs = [(1, 0, 1)]
        while steps := elevation.continuations(plan, legs, paths):
            self.assertEqual(len(steps), 1)
            legs.extend(steps)
        self.assertEqual([leg[0] for leg in legs], list(range(1, 13)))
        last = plan.parts[-1]
        self.assertEqual(elevation.joint_map(plan)[last.id, last.connectors[1]],
                         (1, plan.parts[0].connectors[0]))
        # Inspect and export this same catalog-built loop through the ordinary menus.
        self.w.inspection.check_action.trigger()
        self.assertTrue(self.w.inspection.findings)
        self.assertEqual({f.kind for f in self.w.inspection.findings}, {"edge"})
        self.w.inspection.locate.click()
        self.w.inspection.png_action.trigger()
        dialog = next(d for d in self.w.findChildren(PngDialog) if d.isVisible())
        dialog.width_px.setValue(640)
        dialog.height_px.setValue(480)
        dialog.buttons.button(QDialogButtonBox.StandardButton.Save).click()
        picker = next(d for d in dialog.findChildren(QFileDialog) if d.isVisible())
        dest = self.root / "loop.png"
        picker.selectFile(str(dest))
        picker.accept()
        self.app.processEvents()
        self.assertEqual(QImage(str(dest)).size().toTuple(), (640, 480))
        other = "file" if active_catalog().backend == "sqlite" else "sqlite"
        subprocess.run([sys.executable, "-m", "tests.test_magnetic_workshop", str(self.root)],
                       env=dict(os.environ, TRACKPLANNER_CATALOG=other), check=True, timeout=30)
        self.w.inspection.hide()
        self.w.edit_action.trigger()
        self.w.catalog_action.setChecked(True)
        # Recreate the eleven-piece stage using its immutable geometry for each control.
        partial = Editor(empty_layout("g-piko"))
        partial.place(PIKO, (0, 0))
        for i in range(1, 11):
            partial.attach(PIKO, 0, (i, 1))
        for mode in ("shift", "off", "short"):
            self.w._display(partial.plan, "Control", None)
            self.w.start_edit()
            self.w.catalog_action.setChecked(True)
            self.w.clear_track_selection()
            key = "g-piko.35214" if mode == "short" else PIKO
            self.b.search.setText(key.split(".")[1])
            self.w.snap.setChecked(mode != "off")
            self.begin(self.screen(self.c.plan.parts[-1].connectors[1]), key)
            if mode == "shift":
                QTest.keyPress(self.source, KEY.Key_Shift)
            self.release(mode == "shift")
            QTest.keyRelease(self.source, KEY.Key_Shift)
            self.counts(12, 11 if mode == "short" else 10)

    def test_capture_distances_filters_and_cancellation(self):
        """The same logical pixel offset at two zoom levels distinguishes Low from High."""
        self.b.search.setText("S-127")
        self.begin(self.c.rect().center(), STRAIGHT)
        self.release()
        for zoom in (1, 1.8):
            self.c.zoom(zoom)
            for sensitivity, joins in (("Low", False), ("Standard", True), ("High", True)):
                self.w.preferences_action.trigger()
                dialog = self.app.activeModalWidget()
                dialog.sensitivity.setCurrentText(sensitivity)
                dialog.accept()
                target = self.screen(self.c.plan.parts[0].connectors[1]) + QPoint(0, 10)
                snapshot = self.c.plan
                self.begin(target, STRAIGHT)
                self.assertEqual(bool(self.c.proposed_joints), joins)
                QTest.keyClick(self.source, KEY.Key_Escape)
                self.release()
                self.assertIs(self.c.plan, snapshot)
                self.assertFalse(self.w.redo_action.isEnabled())
        # Releasing back over the source after visiting a valid target cancels as well.
        target = self.screen(self.c.plan.parts[0].connectors[1])
        selected = self.b.tree.currentItem()
        scroll = self.b.tree.verticalScrollBar().value()
        self.begin(target, STRAIGHT)
        self.release_pos = self.source.visualItemRect(selected).center()
        QTest.mouseMove(self.source.viewport(), self.release_pos)
        self.release()
        self.assertIs(self.c.plan, snapshot)
        self.assertIs(self.b.tree.currentItem(), selected)
        self.assertEqual(scroll, self.b.tree.verticalScrollBar().value())
        self.assertIs(self.w.focusWidget(), self.b.tree)
        self.begin(target, STRAIGHT)
        self.release()
        joined = self.c.plan
        for sensitivity in ("Low", "Standard", "High"):
            self.w.preferences_action.trigger()
            dialog = self.app.activeModalWidget()
            dialog.sensitivity.setCurrentText(sensitivity)
            dialog.accept()
            self.begin(self.screen(joined.joints[0].a.point), STRAIGHT)
            self.assertFalse(self.c.proposed_joints)
            QTest.keyClick(self.source, KEY.Key_Escape)
            self.release()
            self.b.search.setText("35213")
            self.begin(self.screen(joined.parts[0].connectors[0]), PIKO)
            self.assertFalse(self.c.proposed_joints)
            QTest.keyClick(self.source, KEY.Key_Escape)
            self.release()
            self.b.search.setText("S-127")

    def test_coincident_open_ends_persist_and_new_drag_can_join(self):
        """Put the target on an exact camera pixel to exercise a zero-gap unjoined drop."""
        self.b.search.setText("S-127")
        ed = self.w.editor
        ed.place(STRAIGHT, (.0635, 0))
        self.w.refresh_edit()
        self.app.processEvents()
        self.c.offset = QPointF(self.c.rect().center())
        self.c.fitted = False
        self.w.snap.setFocus()
        QTest.keyClick(self.w.snap, KEY.Key_Space)
        self.begin(self.screen((0, 0)), STRAIGHT)
        self.release()
        self.counts(2, 0)
        self.assertEqual(self.c.plan.parts[1].connectors[0], self.c.plan.parts[0].connectors[1])
        self.assertTrue(self.w.save())
        self.w.close()
        self.launch()
        self.assertFalse(self.w.snap.isChecked())
        reopen(self.w, "Untitled layout")
        restored = self.c.plan
        self.assertEqual(restored.parts[1].connectors[0], restored.parts[0].connectors[1])
        self.w.edit_action.trigger()
        self.w.catalog_action.setChecked(True)
        self.w.clear_track_selection()
        self.w.snap.click()
        self.counts(2, 0)
        self.b.search.setText("S-127")
        self.begin(self.screen(restored.parts[0].connectors[0]), STRAIGHT)
        self.release()
        self.counts(3, 1)

    def test_list_and_grid_submit_identical_free_and_tied_target_poses(self):
        """Two colocated targets have the same distance. The smaller instance ID must win."""
        ed = self.w.editor
        for _ in range(2):
            ed.place(STRAIGHT, (0, 0))
        self.w.refresh_edit()
        self.b.search.setText("S-127")
        self.b.series.setCurrentText("Atlas N Code 80")
        self.b.type_buttons["Straights"].click()
        expected = []
        for grid in (0, 1):
            self.b.tabs.setCurrentIndex(grid)
            if grid:
                for _ in range(3):
                    if self.b.selected_key():
                        break
                    self.b.gallery.setCurrentRow(0)
                    QTest.keyClick(self.b.gallery, KEY.Key_Return)
                    self.app.processEvents()
                self.assertEqual(self.b.selected_key(), STRAIGHT)
            for i, point in enumerate(((.23, .12), ed.part(1).connectors[1])):
                self.begin(self.screen(point), STRAIGHT)
                if i:
                    joint, = self.c.proposed_joints
                    self.assertEqual((joint.b.part_id, joint.b.index), (1, 1))
                else:
                    self.assertFalse(self.c.proposed_joints)
                self.release()
                if grid:
                    self.assertEqual(ed.plan, expected[i])
                else:
                    expected.append(ed.plan)
                self.w.undo_action.trigger()
                self.counts(2, 0)

    def test_turnout_choice_and_rigid_connector_drag(self):
        """Join a selected turnout exit, then rotate an entire adjoining pair onto its approach."""
        ed = self.w.editor
        ed.place("n-atlas-c80.T-4L", (0, 0))
        ed.place(STRAIGHT, (.25, .13), 35)
        ed.attach(STRAIGHT, 0, (2, 1))
        self.w.refresh_edit()
        self.b.search.setText("S-127")
        self.begin(self.screen(ed.part(1).connectors[2]), STRAIGHT)
        self.release()
        self.assertEqual((ed.plan.joints[-1].b.part_id, ed.plan.joints[-1].b.index), (1, 2))
        before = ed.plan
        src = self.screen(ed.part(3).connectors[1])
        target = self.screen(ed.part(1).connectors[0])
        QTest.mousePress(self.c, LEFT, pos=src)
        QTest.mouseMove(self.c, target)
        self.assertEqual([p.id for p in self.c.preview_group], [2, 3])
        self.assertEqual(len(self.c.proposed_joints), 1)
        expected = self.c.preview_group
        QTest.mouseRelease(self.c, LEFT, pos=target)
        self.assertEqual(tuple(ed.part(i) for i in (2, 3)), expected)
        self.assertEqual(ed.plan.joints[0].a.index, before.joints[0].a.index)
        self.assertEqual(ed.plan.joints[0].b.index, before.joints[0].b.index)
        self.assertLess(math.dist(ed.plan.joints[0].a.point, ed.plan.joints[0].b.point), 1e-12)
        self.counts(4, 3)
        self.w.undo_action.trigger()
        self.assertIs(ed.plan, before)

def reopen_loop(directory):
    """Independently reopen the saved loop using the other backend's GUI and indexed routes."""
    app = QApplication([])
    window = MainWindow(directory)
    window.show()
    assert QTest.qWaitForWindowExposed(window)
    assert active_catalog().backend == os.environ["TRACKPLANNER_CATALOG"]
    reopen(window, "Untitled layout")
    plan = window.canvas.plan
    assert [part.definition_id for part in plan.parts] == [PIKO] * 12
    assert len(plan.joints) == 12
    ends = elevation.joint_map(plan)
    for i, part in enumerate(plan.parts):
        successor = plan.parts[(i + 1) % 12]
        assert ends[part.id, part.connectors[1]] == (successor.id, successor.connectors[0])
    window.close()
    app.processEvents()


if __name__ == "__main__":
    reopen_loop(Path(sys.argv[1]))
