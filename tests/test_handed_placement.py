"""Catalog mirror mappings and a normal row drag onto a Hornby straight."""
import math
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from trackplanner.catalog import load_catalog
from trackplanner.desktop import MainWindow
from tools.gnome.exercise_editor import reopen

LEFT, RIGHT = ("ho-hornby.T-C2-" + hand for hand in ("L", "R"))
STRAIGHT = "ho-hornby.S-168"


class HandedPlacement(unittest.TestCase):
    def test_catalog_pairs_are_reciprocal_and_preserve_indexed_routes(self):
        for system in load_catalog().values():
            for key, track in system.items():
                if track.mirror is None:
                    continue
                with self.subTest(key=key):
                    other, mapping = track.mirror
                    back, reverse = system[other].mirror
                    self.assertEqual(back, key)
                    self.assertEqual(tuple(reverse[i] for i in mapping), tuple(range(len(track.connectors))))
                    self.assertEqual({(mapping[r.start], mapping[r.end]) for r in track.paths},
                                     {(r.start, r.end) for r in system[other].paths})
        hornby = load_catalog()["ho-hornby"]
        self.assertEqual(hornby[LEFT].mirror, (RIGHT, (0, 1, 2, 3)))
        self.assertEqual(hornby[LEFT].connectors[0], hornby[LEFT].connectors[2])
        self.assertIsNone(hornby[STRAIGHT].mirror)

    def test_drag_flip_cancel_drop_undo_save_and_reopen(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as directory:
            window = MainWindow(Path(directory))
            self.addCleanup(window.deleteLater)
            self.addCleanup(window.hide)
            window.resize(1280, 850)
            window.show()
            self.assertTrue(QTest.qWaitForWindowExposed(window))
            window.activateWindow()
            self.assertTrue(QTest.qWaitForWindowActive(window))
            browser, canvas = window.browser, window.canvas
            tree, key, button = browser.tree, Qt.Key, Qt.MouseButton.LeftButton

            def drag(article, number, end, destination):
                """Use the visible article row and numbered connector chooser."""
                browser.search.setText(number)
                item = browser.items_by_key[article][0]
                tree.setCurrentItem(item)
                tree.scrollToItem(item)
                app.processEvents()
                self.assertTrue(browser.end.isVisible())
                browser.end.setCurrentIndex(end)
                source = tree.visualItemRect(item).intersected(tree.viewport().rect()).center()
                target = tree.viewport().mapFromGlobal(canvas.mapToGlobal(destination))
                QTest.mousePress(tree.viewport(), button, pos=source)
                QTest.mouseMove(tree.viewport(), target)
                self.assertIsNotNone(canvas.drop_preview)
                return target

            target = drag(STRAIGHT, "R600", 0, canvas.rect().center())
            QTest.mouseRelease(tree.viewport(), button, pos=target)
            self.assertTrue(window.save())
            base = canvas.plan
            dest = canvas.world_to_view().map(QPointF(*base.parts[0].connectors[1])).toPoint()

            for cancel in (True, False):
                target = drag(LEFT, "R8074", 3, dest)
                original = canvas.drop_preview[0]
                self.assertEqual(original.definition_id, LEFT)
                QTest.keyClick(tree, key.Key_H)
                turned = canvas.drop_preview[0]
                self.assertEqual(turned.definition_id, RIGHT)
                self.assertIn("R8075", window.statusBar().currentMessage())
                self.assertEqual(canvas.preview_group, (turned,))
                joint, = canvas.proposed_joints
                self.assertEqual((joint.a.index, joint.b.part_id, joint.b.index), (3, 1, 1))
                self.assertLess(math.dist(turned.connectors[3], base.parts[0].connectors[1]), 1e-10)
                # Looking from the throat along its local +y tangent, the right-hand
                # inside road bends toward +x by R(1-cos(33.75 degrees)).
                angle = math.radians(-turned.degrees)
                dx = turned.connectors[3][0] - turned.connectors[0][0]
                dy = turned.connectors[3][1] - turned.connectors[0][1]
                self.assertAlmostEqual(dx * math.cos(angle) - dy * math.sin(angle),
                                       .438 * (1 - math.cos(math.radians(33.75))))
                self.assertNotEqual(original.beds, turned.beds)
                QTest.keyClick(tree, key.Key_H)
                self.assertEqual(canvas.drop_preview[0], original)
                QTest.keyClick(tree, key.Key_H)
                # Another motion and release must retain the flipped choice.
                QTest.mouseMove(tree.viewport(), target + QPoint(1, 0))
                if cancel:
                    QTest.keyClick(tree, key.Key_Escape)
                QTest.mouseRelease(tree.viewport(), button, pos=target)
                if cancel:
                    self.assertIs(canvas.plan, base)
                    self.assertFalse(window.editor.dirty)
                    QTest.keyClick(tree, key.Key_Z, Qt.KeyboardModifier.ControlModifier)
                    self.assertFalse(canvas.plan.parts)
                    window.redo_action.trigger()
                    self.assertIs(canvas.plan, base)

            committed = canvas.plan
            self.assertEqual(committed.parts[-1], turned)
            self.assertEqual(committed.joints, (joint,))
            QTest.keyClick(tree, key.Key_Z, Qt.KeyboardModifier.ControlModifier)
            self.assertIs(canvas.plan, base)
            self.assertFalse(window.editor.dirty)
            window.redo_action.trigger()
            self.assertEqual(canvas.plan, committed)
            self.assertTrue(window.save())
            reopen(window, "Untitled layout")
            self.assertIsNone(window.editor)
            self.assertEqual(canvas.plan, committed)
            window.close()
