"""Use the optional collection, save, reopen and inspect through desktop controls."""
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from trackplanner.desktop import MainWindow
from trackplanner.reference_panel import ReferenceDialog
from trackplanner.references import topology


class ReferenceDialogTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_generate_save_reopen_edit_and_undo(self):
        with tempfile.TemporaryDirectory() as directory:
            window = MainWindow(Path(directory))
            window.show()
            self.addCleanup(window.close)

            def open_dialog():
                window.references_action.trigger()
                self.app.processEvents()
                return next(d for d in window.findChildren(ReferenceDialog) if d.isVisible())

            dialog = open_dialog()
            self.assertEqual(dialog.tabs.count(), 4)
            QTest.mouseClick(dialog.generate, Qt.MouseButton.LeftButton)
            self.assertEqual(len(window.editor.plan.parts),12)
            self.assertEqual(len(window.editor.plan.joints),12)
            window.save_action.trigger()
            self.assertIsNotNone(window.displayed_id)
            window.reopen_button.click()
            self.assertIsNone(window.editor)
            dialog = open_dialog()
            dialog.tabs.setCurrentIndex(1)
            self.assertIn('600 mm', dialog.room_text.toPlainText())
            self.assertIn('762 mm', dialog.room_text.toPlainText())
            dialog.tabs.setCurrentIndex(3)
            self.assertIn('F2', dialog.wiring_text.toPlainText())
            self.assertFalse(dialog.apply_changes.isEnabled())
            dialog.reject()
            window.edit_action.trigger()
            dialog = open_dialog()
            dialog.tabs.setCurrentIndex(3)
            dialog.terminal.setCurrentIndex(dialog.terminal.findText('6[1]'))
            dialog.rail_a.click()
            dialog.rail_b.click()
            dialog.apply_changes.click()
            self.assertEqual(len(topology(window.editor.plan).nets),4)
            self.assertEqual(len(window.editor.plan.joints),12)
            window.undo_action.trigger()
            self.assertEqual(len(topology(window.editor.plan).nets),2)
