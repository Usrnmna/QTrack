"""Geometry review regressions shared by the offscreen and desktop walkthroughs."""
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, empty_layout, serialize
from trackplanner.plan_inspection import check_geometry

ATLAS = "n-atlas-c80.S-127"


def overhang():
    """A 127 mm straight overhangs the east edge by 13.5 mm. Its neighbor is clear."""
    editor = Editor(empty_layout())
    editor.place(ATLAS, (.45, 0))
    editor.place(ATLAS, (0, -.18))
    return editor


class FindingReviewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_overlap_area_grouping_and_distinct_openings(self):
        ed = overhang()
        ed.place(ATLAS, (.45, 0))
        opening = ((.40,-.002), (.41,-.002), (.41,.002), (.40,.002))
        ed.set_board(ed.plan.boundary, [opening, tuple((x+.03, y) for x,y in opening)])
        findings = check_geometry(ed.plan, ed.definitions)
        self.assertCountEqual([f.kind for f in findings], ['edge','opening','opening','duplicate'])
        for f in findings:
            self.assertEqual(f.parts, (1,3))
            if f.kind == 'opening':
                self.assertAlmostEqual(f.measurements[0].value, .01*.004)
                self.assertEqual(f.measurements[0].limit, 0.0)

    def test_repeated_reports_at_one_duplicated_connector(self):
        ed = Editor(empty_layout())
        ed.place(ATLAS, (0,0))
        ed.place(ATLAS, (0,0))
        ed.place(ATLAS, (.127,0))
        findings = check_geometry(ed.plan, ed.definitions)
        self.assertCountEqual([f.kind for f in findings], ["duplicate", "unjoined"])
        ends = next(f for f in findings if f.kind == "unjoined")
        self.assertEqual(set(ends.ends), {(1,0),(2,0),(3,1)})
        self.assertIn("1[0] ↔ 3[1]", ends.references)
        self.assertIn("2[0] ↔ 3[1]", ends.references)

    def test_near_coincident_end_reports_actual_gap_heading_and_limits(self):
        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        ed.place(ATLAS, (.12700002, 0))
        finding, = check_geometry(ed.plan, ed.definitions)
        self.assertEqual(finding.ends, ((1,0),(2,1)))
        gap, heading = finding.measurements
        self.assertAlmostEqual(gap.value, 2e-8, places=14)
        self.assertEqual((gap.limit, heading.value, heading.limit), (1e-7, 0, 1e-6))
        self.assertIn("2e-05 mm", finding.text("mm"))

    def test_ignore_lifetime_recurrence_keyboard_and_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / "geometry.trackplan"
            path.write_bytes(serialize(overhang().plan))
            w = MainWindow(root)
            self.addCleanup(w.deleteLater)
            self.addCleanup(w.hide)
            w.show()
            w.open_file(str(path))
            w.copy_action.trigger()
            d, ed = w.inspection, w.editor
            # Start clean with a redo step, on a part different from the finding.
            w.command(ed.transform, 2, (0,-.15), 0)
            w.undo_action.trigger()
            saved = ed.plan
            old_selection = ed.selection
            d.check_action.trigger()
            d.results.setFocus()
            QTest.keyClick(d.results, Qt.Key.Key_Return)
            self.assertEqual(w.canvas.selected, 1)
            self.assertTrue(d.marker.isVisible())
            d.ignore.setFocus()
            QTest.keyClick(d.ignore, Qt.Key.Key_Space)
            self.assertEqual(d.results.count(), 0)
            self.assertFalse(d.marker.isVisible())
            self.assertIs(ed.plan, saved)
            self.assertFalse(ed.dirty)
            w.redo_action.trigger()
            w.undo_action.trigger()
            self.assertEqual(ed.selection, old_selection)
            d.check_action.trigger()
            self.assertEqual(d.results.count(), 0)
            # Extend the opposite side of the board. The east-edge fault is identical.
            west = tuple((x - .1 if x < 0 else x, y) for x, y in ed.plan.boundary)
            w.command(ed.set_boundary, west)
            d.again.click()
            self.assertEqual(d.results.count(), 0)
            w.undo_action.trigger()
            w.command(ed.transform, 1, (.46,0), 0)
            d.again.click()
            self.assertEqual(d.results.count(), 1)
            d.ignore.click()
            w.command(ed.transform, 1, (0,0), 0)
            # Recreate the fault before asking for the next scan.
            w.undo_action.trigger()
            d.again.click()
            self.assertEqual(d.results.count(), 1)
            d.ignore.click()
            w.undo_action.trigger()
            w.open_file(str(path))
            d.check_action.trigger()
            self.assertEqual(d.results.count(), 1)
            d.locate.click()
            w.open_file(str(path))
            self.assertFalse(d.marker.isVisible())
