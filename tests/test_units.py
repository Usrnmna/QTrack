"""Verify catalog, coordinate and board display conversions without changing saved meter values."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from trackplanner.desktop import MainWindow
from trackplanner.editing import empty_layout
from trackplanner.units import length_text, parse_length


class UnitTests(unittest.TestCase):
    def test_explicit_units_and_precision(self):
        for text in ["457.2 mm", "45.72 cm", ".4572 m", "18 in", "1.5 ft", "1 ft 6 in", "1′ 6″"]:
            self.assertAlmostEqual(parse_length(text, "cm"), .4572, msg=text)
        self.assertAlmostEqual(parse_length("-1' 6 1/2\"", "m"), -.4699)
        self.assertAlmostEqual(parse_length("3/8 in", "ft"), .009525)
        for bad in ["3/0 in", "1 yard", "3 ft -4 in", "nan", "inf"]:
            with self.assertRaises(ValueError):
                parse_length(bad, "m")
        for unit in ["mm","cm","m","in","ft"]:
            for text in ["0","38","38.1"]:
                self.assertEqual(length_text(parse_length(text, unit), unit), text)
            self.assertEqual(length_text(-0., unit), "0")

    def test_workshop_units(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            w = MainWindow(Path(tmp))
            w.show()
            w._display(empty_layout(), "Units", None)
            w.start_edit()
            w.command(w.editor.place, "o-lionel-fastrack.S-254", (.0254, 0), 38)
            w.save()
            saved = w.editor.plan
            w.units.setCurrentIndex(w.units.findData("in"))
            p = w.panel
            self.assertEqual(p.x.text(), "1")
            self.assertEqual(p.y.text(), "0")
            self.assertEqual(p.angle.text(), "38")
            self.assertEqual(w.browser.definitions["o-lionel-fastrack.S-254"].dimensions("in"), "10 in")
            p.angle.setValue(38.1)
            self.assertEqual(p.angle.text(), "38.1")
            p.x.setFocus()
            p.x.selectAll()
            QTest.keyClicks(p.x, "1 ft 6 in")
            QTest.keyClick(p.x, Qt.Key.Key_Return)
            self.assertAlmostEqual(p.x.value(), .4572)
            w.units.setCurrentIndex(w.units.findData("ft"))
            self.assertEqual(p.x.text(), "1.5")  # Pending pose survives the unit switch.
            self.assertIs(w.editor.plan, saved)
            p.pose.click()
            self.assertAlmostEqual(w.editor.part(1).center[0], .4572)
            with patch("trackplanner.editor_panel.QInputDialog.getMultiLineText",
                       return_value=("0, 0\n1 ft 6 in, 0\n18 in, 25.4 cm", True)):
                p.edit_boundary()
            self.assertAlmostEqual(w.editor.plan.boundary[1][0], .4572)
            self.assertAlmostEqual(w.editor.plan.boundary[2][1], .254)
            w.save()
            w.close()
            reopened = MainWindow(Path(tmp))
            self.assertEqual(reopened.units.currentData(), "ft")
            reopened.close()
            app.processEvents()
