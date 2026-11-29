"""Milestone 1 acceptance through the v3 importer, serializer and Qt controls."""

from decimal import Decimal
import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPoint, QPointF, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QFileDialog, QLineEdit, QMessageBox, QPushButton

from trackplanner import editing, elevation
from trackplanner.desktop import MainWindow
from trackplanner.importer import open_plan, parse_plan
from trackplanner.units import length_text

ATLAS = "n-atlas-c80."
STRAIGHT = ATLAS + "S-127"
ROUTE = ((2, 0, 1), (3, 1, 0))


def curved_siding():
    """Assemble the turnout, curved siding and approach using the editor's indexed joins."""
    editor = editing.Editor(editing.empty_layout())
    editor.place(ATLAS + "T-4L", (0, 0))
    editor.attach(ATLAS + "C-248-30", 0, (1, 2))
    editor.attach(STRAIGHT, 1, (2, 1))
    editor.attach(STRAIGHT, 0, (1, 0))
    return editor.plan


def write_fixture(directory, name, gap, angle, joined=True, second_joint=False):
    """Write v3 directly. Offset the rotated second straight from the first connector."""
    theta = math.radians(angle)
    x = .0635 * (1 + math.cos(theta))
    y = .0635 * math.sin(theta) + gap
    parts = [[1, STRAIGHT, 0, 0, 0], [2, STRAIGHT, x, y, angle], [3, STRAIGHT, 0, .20, 0]]
    joints = [[1, 0, 2, 1]] if joined else []
    if second_joint:
        joints.append([2, 0, 3, 1])
    record = dict(version=3, libraries=["n-atlas-c80"], boundary=editing.empty_layout().boundary,
                  parts=parts, connections=joints)
    path = directory / (name + ".trackapp")
    path.write_text(json.dumps(record))
    return path


class InspectionTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def test_siding_length_and_reversal(self):
        plan = curved_siding()
        paths = elevation.directed_paths(plan)
        radius, angle, straight = .24765, math.pi / 6, .127
        along = radius * angle + straight
        chord = math.hypot(radius * math.sin(angle) + straight * math.cos(angle),
                           radius * (1 - math.cos(angle)) + straight * math.sin(angle))
        for legs in (ROUTE, ((3, 0, 1), (2, 1, 0))):
            run, direct = elevation.route_distances(plan, legs, paths)
            self.assertAlmostEqual(run, along, delta=1e-9)
            self.assertAlmostEqual(direct, chord, delta=1e-9)
        with self.assertRaises(ValueError):
            elevation.route_distances(plan, (), paths)

    def test_turnout_and_diamond_choices(self):
        plan = curved_siding()
        self.assertEqual(set(elevation.continuations(plan, [(4, 1, 0)], elevation.directed_paths(plan))),
                         {(1, 0, 1), (1, 0, 2)})
        editor = editing.Editor(editing.empty_layout())
        editor.place(STRAIGHT, (0, 0))
        editor.attach(ATLAS + "X-90", 2, (1, 0))
        plan = editor.plan
        self.assertEqual(elevation.continuations(plan, [(1, 1, 0)], elevation.directed_paths(plan)),
                         [(2, 2, 3)])

    def test_joint_error_components_and_first_failure(self):
        for gap, heading in ((.002, 0), (0, 1), (.002, 1), (1.001e-7, 0), (0, -1.001e-6)):
            with self.subTest(gap=gap, heading=heading):
                plan = open_plan(write_fixture(self.root, "broken", gap, heading, second_joint=True))
                with self.assertRaises(editing.JointAlignmentError) as caught:
                    editing.serialize(plan)
                error = caught.exception
                self.assertIs(error.joint, plan.joints[0])
                self.assertAlmostEqual(error.gap_m, gap, delta=1e-14)
                self.assertAlmostEqual(error.heading_deg, abs(heading), delta=1e-12)
                for ref in ("1[0]", "2[1]"):
                    self.assertIn(ref, str(error))
                self.assertEqual(" mm" in str(error), gap > 1e-7)
                self.assertEqual("°" in str(error), abs(heading) > 1e-6)

    def test_configurable_warning_limits(self):
        plan = open_plan(write_fixture(self.root, "both", .002, 1))
        for gap, heading, expected in ((.003, .5, "heading error"), (.001, 2, "gap")):
            with self.assertRaises(editing.JointAlignmentError) as caught:
                editing.serialize(plan, limits=editing.JointLimits(gap, heading))
            message = str(caught.exception)
            self.assertEqual("heading error" in message, expected == "heading error")
            self.assertEqual("gap " in message, expected == "gap")
        self.assertEqual(parse_plan(editing.serialize(plan, limits=editing.JointLimits(.002,1))),plan)

    def test_gap_just_above_limit_remains_visible_in_mm(self):
        gap = math.nextafter(1e-7, math.inf)
        self.assertEqual(length_text(gap, "in"), "≈0")
        plan = open_plan(write_fixture(self.root, "barely-outside", gap, 0))
        with self.assertRaises(editing.JointAlignmentError) as caught:
            editing.serialize(plan)
        displayed = str(caught.exception).split("gap ")[1].split(" mm")[0]
        self.assertGreater(Decimal(displayed), Decimal("0.0001"))

    def test_within_limits_and_open_ends_round_trip(self):
        for name, gap, angle, joined in (("at-gap-limit", 1e-7, 0, True),
                                         ("within", .999e-7, -.999e-6, True),
                                         ("open", .002, 1, False)):
            plan = open_plan(write_fixture(self.root, name, gap, angle, joined))
            self.assertEqual(parse_plan(editing.serialize(plan)), plan)

    def test_alignment_scan_only_at_serialization(self):
        path = write_fixture(self.root, "combined", .002, 1)
        with patch.object(editing, "_validate_joints", wraps=editing._validate_joints) as scan:
            editor = editing.Editor(open_plan(path))
            plan = editor.plan
            elevation.route_distances(plan, [(1, 0, 1)], elevation.directed_paths(plan))
            editor.transform(3, (.02, .20), 0)
            editor.undo()
            editor.redo()
            self.assertEqual(editor.plan.joints, plan.joints)
            self.assertEqual(scan.call_count, 0)
            with self.assertRaises(editing.EditFailure):
                editing.serialize(editor.plan)
            self.assertEqual(scan.call_count, 1)


class InspectionDesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.w = MainWindow(self.root)
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.show()
        self.app.processEvents()

    def pick_file(self, action, path, *, discard_edits=False):
        """Exercise the in-process chooser, including confirmation of an existing output."""
        action.trigger()
        self.app.processEvents()
        picker = next(d for d in self.w.findChildren(QFileDialog) if d.isVisible())
        self.assertTrue(QTest.qWaitForWindowExposed(picker))
        picker.setDirectory(str(path.parent))
        field = picker.findChild(QLineEdit, "fileNameEdit")
        field.setText(path.name)
        self.assertEqual(picker.selectedFiles(), [str(path)])
        overwrite = picker.acceptMode() == QFileDialog.AcceptMode.AcceptSave and path.exists()
        if overwrite or discard_edits:
            def confirm():
                prompt = self.app.activeModalWidget()
                choice = QMessageBox.StandardButton.Discard if discard_edits else QMessageBox.StandardButton.Yes
                prompt.button(choice).click()
            QTimer.singleShot(100, confirm)
        picker.accept()
        self.assertFalse(picker.isVisible())
        self.app.processEvents()

    def import_and_move(self, path):
        """Enable Save by applying the specified unrelated part 3 edit through the dock."""
        w = self.w
        self.pick_file(w.import_action, path)
        w.edit_action.trigger()
        panel = w.panel
        self.assertFalse(w.save_action.isEnabled())
        panel.parts.setCurrentIndex(panel.parts.findData("3"))
        panel.x.setValue(.02)
        panel.pose.click()
        self.assertEqual(w.editor.part(3).center, (.02, .20))
        self.assertEqual(w.editor.plan.joints, w.editor.saved.joints)
        self.assertTrue(w.save_action.isEnabled())

    def test_tolerance_preferences_apply_to_save_and_both_exports(self):
        w = self.w
        self.import_and_move(write_fixture(self.root, "custom limits", .002, 1))
        self.assertFalse(w.save())
        w.preferences_action.trigger()
        dialog = self.app.activeModalWidget()
        self.assertEqual(dialog.gap.value(), 1e-7)
        self.assertEqual(dialog.heading.value(), 1e-6)
        dialog.gap_unit.setCurrentText("in")
        self.assertAlmostEqual(float(dialog.gap.text()), .0001 / 25.4, places=15)
        dialog.gap.setFocus()
        dialog.gap.selectAll()
        QTest.keyClicks(dialog.gap, "0.125 in")
        QTest.keyClick(dialog.gap, Qt.Key.Key_Return)
        self.assertAlmostEqual(w.joint_limits().gap_m, .003175)
        dialog.heading.setFocus()
        dialog.heading.selectAll()
        QTest.keyClicks(dialog.heading, "1.5")
        QTest.keyClick(dialog.heading, Qt.Key.Key_Return)
        self.assertEqual(w.joint_limits().heading_deg, 1.5)
        dialog.accept()
        self.assertTrue(w.save())
        for native, suffix in ((True,"trackplan"),(False,"trackapp")):
            path = self.root / ("relaxed." + suffix)
            w.export_file(path, native=native)
            self.assertEqual(open_plan(path),w.editor.plan)
        other = MainWindow(self.root)
        self.addCleanup(other.close)
        self.assertAlmostEqual(other.joint_limits().gap_m, .003175)
        self.assertEqual(other.joint_limits().heading_deg,1.5)
        other.preferences_action.trigger()
        pref = self.app.activeModalWidget()
        reset, = [button for button in pref.findChildren(QPushButton) if "default joint" in button.text()]
        reset.click()
        self.assertEqual(other.joint_limits(),editing.JointLimits())
        pref.accept()

    def test_measure_from_view_in_both_modes(self):
        w = self.w
        path = self.root / "siding.trackapp"
        path.write_bytes(editing.serialize(curved_siding()))
        self.pick_file(w.open_action, path)
        view = next(a.menu() for a in w.menuBar().actions() if a.text() == "&View")
        actions = [a for a in view.actions() if a.text() == "Measure track…"]
        self.assertEqual(len(actions), 1)
        for unit, expected in (("mm", ("256.6692 mm", "253.0099 mm")),
                               ("in", ("≈10 7/64 in", "≈9 31/32 in"))):
            if unit == "in":
                w.copy_action.trigger()
                w.panel.x.setValue(.030)
                w.panel.pose.click()
                w.undo_action.trigger()
                self.assertTrue(w.redo_action.isEnabled())
            before = w.canvas.plan
            w.units.setCurrentIndex(w.units.findData(unit))
            actions[0].trigger()
            dialog = next(d for d in w.findChildren(QDialog) if d.isVisible())
            self.assertIn("first section", dialog.summary.text())
            for leg in ROUTE:
                index = next(i for i in range(dialog.next.count()) if tuple(dialog.next.itemData(i)) == leg)
                dialog.next.setCurrentIndex(index)
                dialog.add.click()
            self.assertFalse(dialog.add.isEnabled())
            for distance in expected:
                self.assertIn(distance, dialog.summary.text())
            dialog.back.click()
            self.assertTrue(dialog.add.isEnabled())
            dialog.reject()
            self.assertIs(w.canvas.plan, before)
            if w.editor:
                self.assertIs(w.editor.saved, before)
                self.assertFalse(w.undo_action.isEnabled())
                self.assertTrue(w.redo_action.isEnabled())
                self.assertEqual(w.library.reopen(w.displayed_id)[1], before)

    def locate(self, gap, heading):
        """Activate Locate by keyboard and check that both markers paint inside the viewport."""
        w = self.w
        canvas = w.canvas
        buttons = [b for b in w.findChildren(QPushButton) if b.text() == "Locate joint" and b.isVisible()]
        self.assertEqual(len(buttons), 1)
        button = buttons[0]
        self.assertIs(w.focusWidget(), button)
        text = w.joint_message.text()
        for ref in ("1[0]", "2[1]"):
            self.assertIn(ref, text)
        self.assertEqual("2 mm" in text, gap)
        self.assertEqual("1°" in text, heading)
        QTest.keyClick(button, Qt.Key.Key_Space)
        self.app.processEvents()
        self.assertIs(w.pages.currentWidget(), canvas)
        joint = canvas.plan.joints[0]
        points = [canvas.world_to_view().map(QPointF(*end.point)) for end in (joint.a, joint.b)]
        for point in points:
            self.assertTrue(canvas.rect().adjusted(20, 20, -20, -20).contains(point.toPoint()))
        if heading and not gap:
            self.assertEqual(points[0].toPoint(), points[1].toPoint())
        image = canvas.grab().toImage()
        ratio = image.devicePixelRatio()
        # Sample two distinct outlines centered on the endpoints in logical pixels.
        for point, radius, color in zip(points, (11, 6), (canvas.colors.marker_a, canvas.colors.marker_b), strict=True):
            x = round((point.x() + radius) * ratio)
            y = round(point.y() * ratio)
            self.assertIn(color, {image.pixelColor(i, y).name() for i in range(x-2, x+3)})

    def repair(self):
        """Disconnect the recorded pair and snap the original indexed connectors together."""
        w = self.w
        panel = w.panel
        panel.parts.setCurrentIndex(panel.parts.findData("2"))
        panel.moving.setCurrentIndex(1)
        panel.disconnect_button.click()
        self.assertEqual(w.canvas.plan.joints, ())
        self.assertIsNone(w.canvas.located_joint)
        self.assertFalse(w.locate_button.isVisible())
        panel.moving.setCurrentIndex(1)
        index = next(i for i in range(panel.fixed.count()) if tuple(panel.fixed.itemData(i)) == ("1", 0))
        panel.fixed.setCurrentIndex(index)
        panel.connect_button.click()
        self.assert_repaired(w.canvas.plan)

    def assert_repaired(self, plan):
        joint, = plan.joints
        self.assertEqual({(end.part_id, end.index) for end in (joint.a, joint.b)}, {(1, 0), (2, 1)})
        self.assertLess(math.dist(joint.a.point, joint.b.point), 1e-12)
        self.assertEqual(plan.parts[2].center, (.02, .20))
        editing.serialize(plan)

    def pan_away(self):
        """Pan from empty canvas with the mouse to put the faulty pair off screen."""
        c = self.w.canvas
        start = QPoint(10, 10)
        QTest.mousePress(c, Qt.MouseButton.LeftButton, pos=start)
        QTest.mouseMove(c, start + QPoint(c.width()*2, 0))
        QTest.mouseRelease(c, Qt.MouseButton.LeftButton, pos=start)
        self.assertFalse(c.rect().contains(c.world_to_view().map(QPointF(*c.plan.joints[0].a.point)).toPoint()))

    def test_blocked_save_locate_repair_and_reopen(self):
        w = self.w
        self.import_and_move(write_fixture(self.root, "gap", .002, 0))
        before = w.editor.plan
        self.pan_away()
        w.catalog_action.setChecked(True)
        w.save_action.trigger()
        self.assertIs(w.editor.plan, before)
        self.assertTrue(w.save_action.isEnabled())
        self.assertEqual(w.library.reopen(w.displayed_id)[1], w.editor.saved)
        self.locate(True, False)
        w.save_action.trigger()
        self.assertIsNone(w.canvas.located_joint)
        self.locate(True, False)
        self.repair()
        w.save_action.trigger()
        self.assertFalse(w.save_action.isEnabled())
        w.reopen_button.click()
        self.assertIsNone(w.editor)
        self.assert_repaired(w.canvas.plan)

    def test_blocked_trackapp_export(self):
        self.exercise_export(False)

    def test_blocked_native_export(self):
        self.exercise_export(True)

    def exercise_export(self, native):
        """Retry the original export through its picker, then open the repaired result."""
        w = self.w
        self.import_and_move(write_fixture(self.root, f"heading-{native}", 0, 1))
        dest = self.root / ("result.trackplan" if native else "result.trackapp")
        dest.write_bytes(b"previous export")
        self.pan_away()
        action = w.native_action if native else w.export_action
        self.pick_file(action, dest)
        self.assertEqual(dest.read_bytes(), b"previous export")
        self.locate(False, True)
        self.repair()
        self.pick_file(action, dest)
        self.assertTrue(w.save_action.isEnabled())
        w.save_action.trigger()
        self.pick_file(w.open_action, dest)
        self.assertIsNone(w.editor)
        self.assert_repaired(w.canvas.plan)

    def test_open_control_and_diagnostic_clears_on_switch(self):
        w = self.w
        path = write_fixture(self.root, "open", .002, 1, joined=False)
        self.import_and_move(path)
        w.save_action.trigger()
        self.assertFalse(w.save_action.isEnabled())
        dest = self.root / "open-export.trackapp"
        self.pick_file(w.export_action, dest)
        self.assertEqual(open_plan(dest), w.library.reopen(w.displayed_id)[1])
        malformed = write_fixture(self.root, "combined", .002, 1)
        self.import_and_move(malformed)
        self.pick_file(w.export_action, self.root / "failed.trackapp")
        self.locate(True, True)
        recovered = self.root / "original.trackapp"
        self.pick_file(w.backup_action, recovered)
        self.assertEqual(recovered.read_bytes(), malformed.read_bytes())
        self.pick_file(w.open_action, dest, discard_edits=True)
        self.assertEqual(w.canvas.plan.joints, ())
        self.assertIsNone(w.canvas.located_joint)
        self.assertFalse(w.locate_button.isVisible())
