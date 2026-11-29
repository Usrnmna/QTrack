"""Repair the tile-seam fixture using only the normal desktop controls."""
import os
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QPushButton

from tools.gnome.exercise import select_file
from trackplanner.desktop import MainWindow
from trackplanner.precision_dialog import PrecisionDialog

FIXTURE = Path(__file__).parent / "fixtures/missing-transition.trackplan"
ADAPTER = "n-kato-unitrack.20-045"
LEFT = Qt.MouseButton.LeftButton


class TransitionWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def capture(self, widget, name):
        """Capture verified controls only when running the native desktop walkthrough."""
        directory = os.getenv("QTRACK_REVIEW_IMAGES")
        if directory:
            self.assertEqual(self.app.platformName(), "wayland")
            self.assertIn("GNOME", os.environ["XDG_CURRENT_DESKTOP"])
            QTest.qWait(150)
            self.assertTrue(widget.grab().save(str(Path(directory) / name)))

    def test_repair_and_tile_same_board(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = MainWindow(Path(tmp))
            self.addCleanup(w.deleteLater)
            self.addCleanup(w.hide)
            w.resize(1190, 780)
            w.show()
            self.assertTrue(QTest.qWaitForWindowExposed(w))
            select_file(w, FIXTURE.resolve())
            w.copy_action.trigger()
            dock, browser, panel = w.inspection, w.browser, w.panel
            dock.check_action.trigger()
            finding, = dock.findings
            self.assertEqual((finding.kind, finding.ends), ("transition", ((1, 0), (2, 1))))
            dock.results.setFocus()
            QTest.keyClick(dock.results, Qt.Key.Key_Return)
            self.assertTrue(dock.marker.isVisible())
            self.capture(w, "transition-finding.png")
            dock.ignore.click()
            # A lock edit leaves both mate positions and the ignored cause intact.
            w.lock_action.trigger()
            dock.again.click()
            self.assertEqual(dock.results.count(), 0)
            w.undo_action.trigger()
            dock.hide()
            panel.parts.setCurrentIndex(panel.parts.findData("2"))
            panel.x.setValue(.277)
            panel.pose.click()
            panel.parts.setCurrentIndex(panel.parts.findData("1"))
            panel.moving.setCurrentIndex(panel.moving.findData(0))
            w.fit_action.trigger()
            w.catalog_action.setChecked(True)
            browser.search.setText("20-045")
            self.assertIn(ADAPTER, browser.items_by_key)
            item = browser.items_by_key[ADAPTER][0]
            browser.tree.setCurrentItem(item)
            browser.tree.scrollToItem(item)
            self.app.processEvents()
            view = browser.tree.viewport()
            target = w.canvas.world_to_view().map(QPointF(.190, .130)).toPoint()
            destination = view.mapFromGlobal(w.canvas.mapToGlobal(target))
            QTest.mousePress(view, LEFT, pos=browser.tree.visualItemRect(item).center())
            QTest.mouseMove(view, destination)
            self.app.processEvents()
            proposed, = w.canvas.proposed_joints
            self.assertEqual({(e.part_id, e.index) for e in (proposed.a, proposed.b)},
                             {(1,0), (3,0)})
            QTest.mouseRelease(view, LEFT, pos=destination)
            self.assertEqual(len(w.canvas.plan.joints), 1)
            w.catalog_action.setChecked(False)
            dock.again.click()
            finding, = dock.findings
            self.assertEqual(finding.kind, "unjoined")
            self.assertEqual(set(finding.ends), {(3,1),(2,1)})
            dock.locate.click()
            idx = next(i for i in range(panel.fixed.count()) if panel.fixed.itemData(i) == ("3",1))
            panel.fixed.setCurrentIndex(idx)
            panel.connect_button.click()
            dock.again.click()
            self.assertEqual(dock.findings, [])
            self.assertEqual(len(w.editor.plan.joints), 2)
            self.assertEqual([p.definition_id for p in w.editor.plan.parts],
                             ["n-kato-unitrack.S-62","n-minitrix.14907",ADAPTER])
            before = w.editor.plan
            w.fit_action.trigger()
            w.inspection.pdf_action.trigger()
            picker = next(d for d in w.findChildren(QFileDialog) if d.isVisible())
            target_pdf = Path(tmp) / "repair-template.pdf"
            picker.selectFile(str(target_pdf))
            picker.accept()
            self.app.processEvents()
            self.assertTrue(target_pdf.read_bytes().startswith(b"%PDF"))
            self.assertIs(w.editor.plan, before)
            # Reserve the 6 mm panel beside the fixture straight. Require 20 mm clear.
            dock.precision.click()
            form = next(d for d in w.findChildren(PrecisionDialog) if d.isVisible())
            add_panel = next(b for b in form.findChildren(QPushButton) if "backdrop" in b.text())
            add_panel.click()
            for column, text in ((1,"North panel"), (2,"159 mm"), (3,"153 mm"),
                                 (4,"100 mm"), (5,"6 mm"), (7,"20 mm")):
                form.table.item(0,column).setText(text)
            self.capture(form, "precision-settings.png")
            form.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            row = next(i for i, f in enumerate(dock.findings) if f.parts == (1,))
            dock.results.setCurrentRow(row)
            dock.locate.click()
            self.assertAlmostEqual(dock.marker.finding.measurements[0].value, .0075)
            self.assertEqual(dock.marker.finding.measurements[0].limit, .02)
            self.assertIs(w.editor.plan, before)
            w.fit_action.trigger()
            self.capture(w, "footprint-clearance.png")
            if os.getenv("QTRACK_REVIEW_IMAGES"):
                print(f"Wayland {w.screen().name()} ×{w.windowHandle().devicePixelRatio():.6g}: "
                      "located, ignored, repaired and exported two joined A4 tiles.")
