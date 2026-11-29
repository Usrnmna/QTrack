"""Geometry oracles derived from fixture dimensions, in metres, independent of the checker."""
from dataclasses import replace
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from PySide6.QtWidgets import QApplication

from trackplanner.editing import Editor, empty_layout
from trackplanner.flex import Flex
from trackplanner.model import Joint, RailPath
from trackplanner.precision_geometry import Footprint, PrecisionOptions, precision_findings


STRAIGHT = "n-atlas-c80.S-127"
CURVE = "n-atlas-c80.C-248-30"


def findings(editor, radius=None, *footprints):
    return list(precision_findings(editor.plan, PrecisionOptions(radius, footprints)))


class PrecisionGeometryTests(unittest.TestCase):
    def test_curvature_at_saved_joint_is_direction_independent(self):
        editor = Editor(empty_layout())
        editor.place(CURVE, (0, 0))
        # A second 0→1 follows the same clockwise curvature. 1→0 reverses hand.
        editor.attach(CURVE, 1, (1, 1))
        expected_point = (.24765 * (1 - math.cos(math.radians(15))),
                          .24765 * math.sin(math.radians(15)))
        row, = findings(editor)
        self.assertEqual((row.kind, row.ends), ("s-curve", ((1, 1), (2, 1))))
        self.assertLess(math.dist(row.point, expected_point), 1e-12)
        parts = []
        for part in reversed(editor.plan.parts):
            reverse = tuple(RailPath(path.end, path.start,
                            tuple((path.samples[-1][0] - s, xy) for s, xy in reversed(path.samples)))
                            for path in part.paths)
            parts.append(replace(part, paths=reverse))
        joint, = editor.plan.joints
        reversed_plan = replace(editor.plan, parts=tuple(parts), joints=(Joint(joint.b, joint.a),))
        self.assertEqual(list(precision_findings(reversed_plan)), [row])
        self.assertEqual(list(precision_findings(replace(editor.plan, joints=()))), [])

    def test_same_hand_intervening_straight_and_turnout_straight_lead(self):
        for middle in (None, STRAIGHT, "n-atlas-c80.T-4L"):
            with self.subTest(middle=middle):
                editor = Editor(empty_layout())
                editor.place(CURVE, (0, 0))
                if middle is None:
                    editor.attach(CURVE, 0, (1, 1))
                elif middle == STRAIGHT:
                    editor.attach(middle, 0, (1, 1))
                    editor.attach(CURVE, 1, (2, 1))
                else:
                    editor.attach(middle, 0, (1, 1))
                self.assertEqual(findings(editor), [])

    def test_cubic_inflection_inside_one_section(self):
        # Cubic controls symmetric around (.15, 0); signed curvature flips at t=.5.
        ed = Editor(empty_layout())
        ed.place_flex(STRAIGHT, (.2, .1), 90, Flex("freehand", (.1,.05, .2,-.05, .3,0)))
        row, = findings(ed)
        self.assertEqual((row.kind, row.parts), ("s-curve", (1,)))
        self.assertLess(math.dist(row.point, (.2, .25)), 1e-12)

    def test_radius_strict_comparison_and_parabola_marker(self):
        ed = Editor(empty_layout())
        ed.place_flex(STRAIGHT, (.1,.05), 90, Flex("freehand", (.1,0, .2,.05, .3,.15)))
        self.assertEqual(findings(ed, .300), [])
        row, = findings(ed, .300000001)
        self.assertEqual((row.kind, row.parts, row.point), ("flex-radius", (1,), (.1,.05)))
        reading, = row.measurements
        self.assertAlmostEqual(reading.value, .3, places=14)
        self.assertEqual(reading.limit, .300000001)
        for radius in (math.nextafter(.3, 0), .3, math.nextafter(.3, 1)):
            ed.edit_flex(1, Flex("arc", (radius, 90)))
            result = findings(ed, .3)
            self.assertEqual(len(result), int(radius < .3))
        self.assertEqual(findings(ed), [])

    def test_rectangular_backdrop_track_gap_rotation_and_unknown(self):
        ed = Editor(empty_layout())
        ed.place(STRAIGHT, (0,0))
        # Model Railway Solutions 1 ft × 6 mm. Atlas bed edge at y=8 mm.
        panel = Footprint("Backdrop", "North panel", (0,.030), .3048, .006, clearance=.020)
        row, = findings(ed, None, panel)
        self.assertEqual((row.kind, row.parts), ("footprint-clearance", (1,)))
        self.assertAlmostEqual(row.measurements[0].value, .019)
        self.assertEqual(row.measurements[0].limit, .020)
        self.assertAlmostEqual(row.point[1], .008)
        self.assertEqual(findings(ed, None, replace(panel, center=(0,.035))), [])
        row, = findings(ed, None, replace(panel, center=(0,.05), degrees=90, clearance=0))
        self.assertEqual(row.kind, "footprint-overlap")
        row, = findings(ed, None, replace(panel, depth=None, clearance=None))
        self.assertIn("thickness", row.description)
        self.assertIn("track clearance", row.description)

    def test_fixed_turntable_envelope_obstruction_and_board(self):
        ed = Editor(empty_layout())
        ed.place(STRAIGHT, (0, .27))
        # FLEISCHMANN 665201 outer diameter including connections = 465 mm.
        table = Footprint("Fixed turntable", "Pit", (0,0), .465, clearance=.030)
        row, = findings(ed, None, table)
        self.assertEqual(row.kind, "footprint-clearance")
        self.assertAlmostEqual(row.measurements[0].value, .0295)
        self.assertEqual(findings(ed, None, replace(table, clearance=.029)), [])
        row, = findings(ed, None, replace(table, size=None))
        self.assertIn("diameter", row.description)
        row, = findings(ed, None, replace(table, center=(.40,0)))
        self.assertEqual((row.kind, row.parts), ("footprint-edge", ()))
        ed.set_board(ed.plan.boundary, [((-.04,-.04),(.04,-.04),(.04,.04),(-.04,.04))])
        row, = findings(ed, None, replace(table, clearance=0))
        self.assertEqual(row.kind, "footprint-opening")

    def test_dialog_preserves_optional_dimensions_and_units(self):
        from trackplanner.precision_dialog import PrecisionDialog
        app = QApplication.instance() or QApplication([])
        dialog = PrecisionDialog(None, PrecisionOptions(), "in")
        dialog.minimum.setText("4 1/64")
        dialog.add_footprint("Backdrop")
        dialog.table.item(0, 2).setText("-1/64")
        dialog.table.item(0, 4).setText("1 ft")
        dialog.table.item(0, 6).setText("22.5")
        dialog.accept()
        self.assertEqual(dialog.result(), dialog.DialogCode.Accepted)
        result = dialog.options()
        self.assertEqual(result.minimum_radius, (4+1/64)*.0254)
        panel, = result.footprints
        self.assertEqual((panel.center[0], panel.size, panel.depth, panel.degrees),
                         (-.0254/64, .3048, None, 22.5))
        dialog.deleteLater()
        app.processEvents()

    def test_diagonal_straight_cubic_has_zero_hand_at_both_ends(self):
        # Three collinear controls entered independently can differ by a few float ulps.
        d = complex(math.cos(.7), math.sin(.7))
        points = [d*t for t in (.1, .2, .3)]
        shape = Flex("freehand", tuple(v for p in points for v in (p.real,p.imag)))
        self.assertEqual(shape.cubic_bends(), (0, 0, []))

    def test_touching_footprints_and_mutual_obstruction(self):
        ed = Editor(empty_layout())
        a = Footprint("Fixed turntable", "A", (0,0), .125, clearance=0)
        b = replace(a, name="B", center=(.125,0))
        self.assertEqual(findings(ed, None, a, b), [])
        row, = findings(ed, None, a, replace(b, center=(.1,0)))
        self.assertEqual((row.kind, row.feature), ("footprint-overlap", "A / B"))
        block = Footprint("Backdrop", "C", (.125,0), .125, .125, clearance=0)
        self.assertEqual(findings(ed, None, a, block), [])
        row, = findings(ed, None, block, replace(a, center=(.01,0)))
        self.assertEqual(row.kind, "footprint-overlap")

    def test_desktop_enter_limit_locate_and_ignore_through_shared_controls(self):
        from trackplanner.desktop import MainWindow
        from trackplanner.editing import serialize
        from trackplanner.precision_dialog import PrecisionDialog
        app = QApplication.instance() or QApplication([])
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            ed = Editor(empty_layout())
            ed.place_flex(STRAIGHT, (0,0), 0, Flex("arc", (.0254 * (4+1/64), 30)))
            snapshot = root / "arc.trackplan"
            snapshot.write_bytes(serialize(ed.plan))
            window = MainWindow(root)
            window.show()
            try:
                window.open_file(str(snapshot))
                window.copy_action.trigger()
                window.units.setCurrentIndex(window.units.findData("in"))
                before = (window.editor.dirty, window.editor.can_undo, window.editor.can_redo)
                plan = window.canvas.plan
                dock = window.inspection
                dock.check_action.trigger()
                dock.precision.click()
                form = next(f for f in dock.findChildren(PrecisionDialog) if f.isVisible())
                form.minimum.setText("4 1/32")
                form.add_footprint("Fixed turntable")
                form.accept()
                app.processEvents()
                self.assertEqual(dock.results.count(), 2)
                self.assertIn("4 1/64 in", dock.results.item(0).text())
                self.assertIn("4 1/32 in", dock.results.item(0).text())
                dock.locate.click()
                self.assertTrue(dock.marker.isVisible())
                self.assertEqual(dock.marker.finding.kind, "flex-radius")
                dock.ignore.click()
                dock.locate.click()
                self.assertEqual(dock.marker.finding.kind, "footprint-unknown")
                self.assertTrue(dock.marker.isVisible())
                self.assertIs(plan, window.canvas.plan)
                self.assertEqual(before, (window.editor.dirty, window.editor.can_undo, window.editor.can_redo))
            finally:
                window.hide()
                window.deleteLater()
                app.processEvents()
