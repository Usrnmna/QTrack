"""Keep the editor, native project and library workflows interoperable in a single window."""
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QFileDialog, QListWidget

from trackplanner.desktop import MainWindow

LEFT = Qt.MouseButton.LeftButton


class ProjectWorkshop(unittest.TestCase):
    def test_practice_siding_to_independent_annotated_project(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)
            w = MainWindow(path)
            self.addCleanup(w.deleteLater)
            self.addCleanup(w.hide)
            w.resize(1320, 820)
            w.show()
            self.assertTrue(QTest.qWaitForWindowExposed(w))
            w.activateWindow()
            self.assertTrue(QTest.qWaitForWindowActive(w))
            QTest.keyClick(w, Qt.Key.Key_F1)
            w.practice.lesson.setCurrentIndex(w.practice.lesson.findData("siding"))
            w.practice.open_button.click()
            w.practice.toggleViewAction().trigger()
            w.save_action.trigger()
            self.assertEqual(len(w.canvas.plan.joints), 3)
            ed = w.editor
            w.catalog_action.setChecked(True)

            def place_at_end(article, key, index, flip=False):
                """Extend the practice plan by dragging the list row onto a specific open end."""
                browser, canvas = w.browser, w.canvas
                browser.search.setText(article.split(".")[1])
                item = browser.items_by_key[article][0]
                tree = browser.tree
                tree.setCurrentItem(item)
                tree.scrollToItem(item)
                browser.end.setCurrentIndex(0)
                app.processEvents()
                viewport = tree.viewport()
                target = canvas.world_to_view().map(QPointF(*ed.part(key).connectors[index])).toPoint()
                end = viewport.mapFromGlobal(canvas.mapToGlobal(target))
                QTest.mousePress(viewport, LEFT, pos=tree.visualItemRect(item).center())
                QTest.mouseMove(viewport, end)
                if flip:
                    QTest.keyClick(tree, Qt.Key.Key_H)
                self.assertEqual(canvas.proposed_joints[0].b.part_id, key)
                QTest.mouseRelease(viewport, LEFT, pos=end)

            place_at_end("n-atlas-c80.S-127", 1, 0)
            place_at_end("n-atlas-c80.2704", 5, 1, flip=True)
            self.assertEqual(ed.part(6).definition_id, "n-atlas-c80.2705")
            w.catalog_action.setChecked(False)
            w.panel.parts.setCurrentIndex(w.panel.parts.findData("5"))
            w.strand_action.trigger()
            self.assertEqual(ed.selection.keys, (5, 1))
            w.lock_action.trigger()
            QTest.keyClick(w, Qt.Key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            self.assertFalse(ed.plan.locked)
            w.redo_action.trigger()
            self.assertEqual(ed.plan.locked, {1, 5})

            w.annotation_action.trigger()
            dialog = app.activeModalWidget()
            dialog.anchor.setCurrentIndex(next(i for i in range(dialog.anchor.count())
                                              if tuple(dialog.anchor.itemData(i)) == (2, 2)))
            dialog.text.setText("Station siding")
            dialog.add.click()
            dialog.accept()
            w.measure_action.trigger()
            dialog = app.activeModalWidget()
            for leg in ((1, 0, 1), (2, 0, 2), (4, 0, 1)):
                dialog.next.setCurrentIndex(next(i for i in range(dialog.next.count())
                                                 if tuple(dialog.next.itemData(i)) == leg))
                dialog.add.click()
            self.assertIn("380.5566 mm", dialog.summary.text())
            dialog.pin_direct.click()
            dialog.pin_along.click()
            dialog.reject()

            image = QImage(140, 80, QImage.Format.Format_RGB32)
            image.fill(QColor("#d7e4da"))
            source = path / "board-survey.png"
            self.assertTrue(image.save(str(source)))
            w.trace_action.trigger()
            dialog = app.activeModalWidget()
            dialog.browse.click()
            picker = app.activeModalWidget()
            self.assertIsInstance(picker, QFileDialog)
            picker.selectFile(str(source))
            picker.accept()
            app.processEvents()
            for xy in ((10, 10), (110, 10)):
                QTest.mouseClick(dialog.preview, LEFT,
                                 pos=dialog.preview.image_to_view(QPointF(*xy)).toPoint())
            dialog.distance.setValue(.2)
            dialog.apply.click()
            self.assertIsNotNone(ed.plan.tracing)
            w.save_action.trigger()
            saved, source_id = ed.plan, w.displayed_id
            self.assertFalse(ed.dirty)
            source.unlink()
            w.dock.show()
            w.dock.duplicate.click()
            w.reopen_button.click()
            self.assertEqual(w.canvas.plan, saved)
            self.assertNotEqual(w.displayed_id, source_id)
            w.edit_action.trigger()
            self.assertFalse(w.undo_action.isEnabled())

            # Paste a movable copy of the two locked sections into the duplicate.
            w.panel.parts.setCurrentIndex(w.panel.parts.findData("5"))
            w.strand_action.trigger()
            w.group_copy_action.trigger()
            dialog = app.activeModalWidget()
            self.assertEqual(sum(dialog.findChild(QListWidget).item(i).checkState() == Qt.CheckState.Checked
                                 for i in range(6)), 2)
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
            w.paste_action.trigger()
            QTest.mouseClick(w.canvas, LEFT, pos=w.canvas.world_to_view().map(QPointF(0, .11)).toPoint())
            self.assertEqual(len(w.editor.plan.parts), 8)
            self.assertEqual(len(w.editor.plan.joints), 6)
            self.assertEqual(w.editor.plan.locked, {1, 5})
            w.save_action.trigger()
            self.assertEqual(w.library.reopen(source_id)[1], saved)
            w.dock.move.click()
            w.dock.kind.setCurrentIndex(w.dock.kind.findData("trash"))
            w.listing.setCurrentItem(w.listing.topLevelItem(0))
            w.dock.move.click()
            w.dock.kind.setCurrentIndex(w.dock.kind.findData("active"))
            w.dock.search.setText("(copy)")
            w.listing.setCurrentItem(w.listing.topLevelItem(0))
            w.reopen_button.click()
            restored = w.canvas.plan
            self.assertEqual((restored.pins, restored.labels, restored.tracing),
                             (saved.pins, saved.labels, saved.tracing))
            self.assertEqual((len(restored.parts), len(restored.joints), restored.locked), (8, 6, {1, 5}))
