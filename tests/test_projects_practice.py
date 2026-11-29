"""Local project isolation and guided practice through production Qt commands."""
import math
import os
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QLocale, Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QFileDialog, QLabel, QMessageBox

from trackplanner.desktop import MainWindow
from trackplanner.library import LibraryFailure
from trackplanner.profile_panel import MeasureDialog

SOURCE = Path(__file__).parent / 'fixtures/atlas-pair.trackapp'
LEFT = Qt.MouseButton.LeftButton
ROLE = Qt.ItemDataRole.UserRole


class ProjectsPractice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def window(self, locale):
        """Use a private profile, restore the process locale and discard test-only unsaved work."""
        previous = QLocale()
        self.addCleanup(QLocale.setDefault, previous)
        QLocale.setDefault(QLocale(locale))
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        window = MainWindow(Path(tmp.name))
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.hide)
        window.show()
        self.assertTrue(QTest.qWaitForWindowExposed(window))
        return window

    def snapshot(self, widget, name):
        """Optionally capture the exercised widget to an explicitly selected evidence folder."""
        out = os.getenv('QTRACK_PROJECT_SCREENSHOTS')
        if out:
            self.assertTrue(widget.grab().save(str(Path(out) / (name + '.png'))))

    def test_saved_copy_trash_restore(self):
        window = self.window('en_US')
        library, dock = window.library, window.dock
        # Import a real source and use the normal editor to change its working revision.
        window.import_action.trigger()
        picker = window.findChild(QFileDialog)
        picker.selectFile(str(SOURCE.resolve()))
        picker.accept()
        self.app.processEvents()
        source_id = window.displayed_id
        self.assertIsNotNone(source_id)
        window.edit_action.trigger()
        window.panel.x.setValue(.25)
        window.panel.pose.click()
        window.save_action.trigger()
        revision = window.canvas.plan
        self.assertEqual(revision.parts[1].center[0], .25)
        self.assertEqual(library.original(source_id), SOURCE.read_bytes())
        # Duplicate must ignore newer unsaved edits. Browsing the library keeps the canvas intact.
        window.panel.x.setValue(.33)
        window.panel.pose.click()
        dock.duplicate.click()
        copy_id = window.listing.currentItem().data(0, ROLE)
        self.assertNotEqual(source_id, copy_id)
        self.assertEqual(library.reopen(copy_id)[1], revision)
        self.assertEqual(window.canvas.plan.parts[1].center[0], .33)
        # Discard the newer edit after verifying that duplication ignored it.
        def answer(button):
            dialog = self.app.activeModalWidget()
            dialog.button(button).click()

        QTimer.singleShot(100, lambda: answer(QMessageBox.StandardButton.Discard))
        window.reopen_button.click()
        self.assertEqual(window.displayed_id, copy_id)
        window.edit_action.trigger()
        window.panel.x.setValue(.4)
        window.panel.pose.click()
        source_item, = window.listing.findItems(SOURCE.stem, Qt.MatchFlag.MatchExactly)
        window.listing.setCurrentItem(source_item)
        # Saving refreshes the listing while Reopen is handling the chosen source row.
        QTimer.singleShot(100, lambda: answer(QMessageBox.StandardButton.Save))
        window.reopen_button.click()
        self.assertEqual(window.displayed_id, source_id)
        self.assertEqual(library.reopen(copy_id)[1].parts[1].center[0], .4)
        self.assertEqual(library.reopen(source_id)[1], revision)

        dock.kind.setCurrentIndex(dock.kind.findData('local'))
        self.assertEqual(window.listing.topLevelItemCount(), 1)
        self.assertEqual(window.listing.topLevelItem(0).data(0, ROLE), copy_id)
        dock.kind.setCurrentIndex(dock.kind.findData('active'))
        dock.order.setCurrentIndex(dock.order.findData('newest'))
        self.assertEqual(window.listing.topLevelItem(0).data(0, ROLE), copy_id)
        dock.search.setText('PaIr')
        self.assertEqual(window.listing.topLevelItemCount(), 2)
        dock.search.setText('unmatched')
        self.assertEqual(window.listing.topLevelItemCount(), 0)
        dock.search.clear()
        dock.kind.setCurrentIndex(dock.kind.findData('imported'))
        window.listing.setCurrentItem(window.listing.topLevelItem(0))
        self.assertEqual(window.listing.currentItem().data(0, ROLE), source_id)
        dock.move.click()
        self.assertEqual([e.id for e in library.entries()], [copy_id])
        with self.assertRaises(LibraryFailure):
            library.save(source_id, 'lost', revision, revision)
        dock.kind.setCurrentIndex(dock.kind.findData('trash'))
        window.listing.setCurrentItem(window.listing.topLevelItem(0))
        self.snapshot(dock, 'library-trash')
        self.assertTrue(dock.move.isEnabled())
        self.assertFalse(window.reopen_button.isEnabled())
        dock.move.click()
        dock.kind.setCurrentIndex(dock.kind.findData('active'))
        item, = window.listing.findItems(SOURCE.stem, Qt.MatchFlag.MatchExactly)
        window.listing.setCurrentItem(item)
        window.reopen_button.click()
        self.assertEqual(window.canvas.plan, revision)
        self.assertEqual(library.original(source_id), SOURCE.read_bytes())
        recovered = library.path.parent / "recovered.trackapp"
        window.backup_action.trigger()
        picker = next(d for d in window.findChildren(QFileDialog) if d.isVisible())
        picker.selectFile(str(recovered))
        picker.accept()
        self.app.processEvents()
        self.assertEqual(recovered.read_bytes(), SOURCE.read_bytes())

    def test_english_practice(self):
        self.exercise('en_US', 'mm', 'Guided practice', 'Measure track…', 'Add section', 'Along track')

    def test_french_practice(self):
        self.exercise('fr_FR', 'in', 'Exercices guidés', 'Mesurer la voie…', 'Ajouter un tronçon',
                      'Le long de la voie')

    def exercise(self, locale, unit, title, measure, add, along):
        """Follow every named practice instruction in each locale using live unit and shortcut labels."""
        w = self.window(locale)
        self.assertFalse(w.practice.isVisible())
        self.assertFalse(w.library.path.exists())
        w.units.setCurrentIndex(w.units.findData(unit))
        w.editor_help_action.trigger()
        general = next(d for d in w.findChildren(QDialog) if d.isVisible())
        labels = [label.text() for label in general.findChildren(QLabel)]
        for action in (w.fit_action, w.undo_action, w.redo_action, w.save_action):
            self.assertIn(f"{action.text()} ({action.shortcut().toString()})", labels)
        general.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Close).click()
        self.app.processEvents()
        w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(w))
        QTest.keyClick(w, Qt.Key.Key_F1)
        self.assertTrue(w.practice.isVisible())
        self.assertEqual(w.practice.windowTitle(), title)
        self.assertEqual(w.measure_action.text(), measure)
        ruler = {"oval": "≈5 7/64 in", "station": "10 in", "siding": "≈14 63/64 in"}
        # Surveyed Atlas dimensions give the expected along-track lengths independently.
        # The Atlas drawing rounds the beginning of the exit tangent. Include the
        # short distance from the mathematical end of the arc to that measured point.
        end_arc = (-.0455 + .34588*math.sin(math.pi/12), .34588*(1-math.cos(math.pi/12)))
        branch = (.018 + .34588*math.pi/12 + math.dist(end_arc, (.04402,.01179))
                  + math.hypot(.06141-.04402,.01644-.01179))
        cases = (
            ('oval', 14, 14, [(2,0,1)], .24765*math.pi/6),
            ('station', 3, 2, [(1,0,1),(2,0,1)], .254),
            ('siding', 4, 3, [(1,0,1),(2,0,2),(4,0,1)], .254 + branch),
        )
        for key, parts, joints, route, meters in cases:
            reading = ruler[key] if unit == 'in' else f'{meters*1000:.7g} mm'
            panel = w.practice
            panel.lesson.setCurrentIndex(panel.lesson.findData(key))
            self.assertIn(measure, panel.instructions.text())
            self.assertIn(add, panel.instructions.text())
            self.assertIn(w.fit_action.text(), panel.instructions.text())
            self.assertIn(w.fit_action.shortcut().toString(), panel.instructions.text())
            self.assertIn(w.save_action.shortcut().toString(), panel.instructions.text())
            self.assertIn(reading, panel.instructions.text())
            QTest.mouseClick(panel.open_button, LEFT)
            self.assertEqual((len(w.canvas.plan.parts), len(w.canvas.plan.joints)), (parts,joints))
            if key == 'station':
                self.assertEqual(w.canvas.plan.profiles[0].structures[0].kind,'Station platform')
            QTest.keyClick(w, Qt.Key.Key_F)
            self.assertTrue(w.canvas.fitted)
            w.measure_action.trigger()
            dialog = w.findChild(MeasureDialog)
            self.assertEqual(dialog.add.text(), add)
            for leg in route:
                index = next(i for i in range(dialog.next.count())
                             if tuple(dialog.next.itemData(i)) == leg)
                dialog.next.setCurrentIndex(index)
                QTest.mouseClick(dialog.add, LEFT)
            self.assertIn(along, dialog.summary.text())
            self.assertIn(reading, dialog.summary.text().splitlines()[0])
            if locale == 'fr_FR' and key == 'siding':
                self.snapshot(dialog,'practice-siding-measure')
            buttons = dialog.findChild(QDialogButtonBox)
            QTest.mouseClick(buttons.button(QDialogButtonBox.StandardButton.Close), LEFT)
            self.app.processEvents()
            w.activateWindow()
            self.assertTrue(QTest.qWaitForWindowActive(w))
            QTest.keyClick(w, Qt.Key.Key_S, Qt.KeyboardModifier.ControlModifier)
            self.assertIsNotNone(w.displayed_id)
            self.assertFalse(w.editor.dirty)
            if locale == 'fr_FR' and key == 'oval':
                self.snapshot(w, 'practice-oval')
        self.assertEqual(len(w.library.entries()), 3)
