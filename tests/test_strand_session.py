"""Exercise the saved five-piece strand fixture through the desktop editor."""
import json
import os
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QListWidget

from trackplanner.desktop import MainWindow
from trackplanner.editing import EditFailure, Editor, empty_layout, serialize
from trackplanner.importer import ImportFailure, parse_plan
from tools.gnome.exercise_editor import reopen

FIXTURE = Path(__file__).parent / 'fixtures/strand-junction.trackapp'
LEFT = Qt.MouseButton.LeftButton


class StrandTraversal(unittest.TestCase):
    def test_each_diamond_road_and_both_directions_of_a_loop(self):
        editor = Editor(empty_layout())
        crossing = editor.place("n-atlas-c80.X-90", (0, 0))
        for index in range(4):
            editor.attach("n-atlas-c80.S-127", 0, (crossing, index))
        for entry, expected in ((0, {1, 2, 3}), (2, {1, 4, 5})):
            editor.select((crossing,), entry)
            editor.select_strand()
            self.assertEqual(set(editor.selection.keys), expected)
        loop = Editor(empty_layout())
        first = loop.place("n-atlas-c80.C-248-30", (0, 0))
        last = first
        for _ in range(11):
            last = loop.attach("n-atlas-c80.C-248-30", 0, (last, 1))
        loop.join_aligned((last, 1), (first, 0))
        loop.mark_saved()
        for entry in (0, 1):
            loop.select((first,), entry)
            loop.select_strand()
            self.assertEqual(set(loop.selection.keys), set(range(1, 13)))
            self.assertFalse(loop.dirty)


class StrandSession(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.directory = Path(root.name)
        self.w = MainWindow(self.directory)
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.resize(1280, 820)
        self.w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))
        self.w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowActive(self.w))
        self.w.import_file(FIXTURE)
        self.w.edit_action.trigger()
        self.c = self.w.canvas
        self.ed = self.w.editor
        self.start = self.ed.plan

    def click_part(self, key):
        point = self.c.world_to_view().map(QPointF(*self.ed.part(key).center)).toPoint()
        QTest.mouseClick(self.c, LEFT, pos=point)

    def shortcut(self, command):
        QTest.keySequence(self.w, QKeySequence(command))
        self.app.processEvents()

    def test_selection_lock_history_and_saved_restart(self):
        w, ed = self.w, self.ed
        self.click_part(1)
        self.assertFalse(ed.dirty)
        w.strand_action.trigger()
        self.assertEqual(ed.selection.keys, (1, 2))
        self.assertFalse(w.save_action.isEnabled())
        w.lock_action.trigger()
        self.assertEqual(ed.plan.locked, {1, 2})
        self.shortcut('Ctrl+Z')
        self.assertEqual((ed.selection.keys, ed.plan.locked), ((1, 2), set()))
        self.shortcut('Ctrl+Z')
        self.assertEqual(ed.selection.keys, (1,))
        self.shortcut(w.redo_action.shortcut())
        self.assertEqual((ed.selection.keys, ed.plan.locked), ((1, 2), set()))
        w.redo_action.trigger()
        self.assertEqual((ed.selection.keys, ed.plan.locked), ((1, 2), {1, 2}))
        capture = os.getenv("QTRACK_STRAND_SCREENSHOT")
        if capture:
            self.assertEqual(self.app.platformName(), "wayland")
            self.assertTrue(w.grab().save(capture))
        self.shortcut('Ctrl+S')
        self.assertFalse(ed.dirty)
        with self.assertRaises(EditFailure):
            serialize(ed.plan, flat=True)
        w.close()
        other = MainWindow(self.directory)
        self.addCleanup(other.deleteLater)
        self.addCleanup(other.hide)
        reopen(other, FIXTURE.stem)
        other.edit_action.trigger()
        self.assertEqual(other.editor.plan.locked, {1, 2})
        self.assertFalse(other.undo_action.isEnabled())
        self.assertFalse(other.redo_action.isEnabled())
        for invalid in ([2, 2], [True], [900], "1"):
            record = json.loads(serialize(ed.plan))
            record['locked'] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ImportFailure):
                parse_plan(json.dumps(record).encode())

    def check_copy(self):
        self.w.group_copy_action.trigger()
        dialog = self.app.activeModalWidget()
        rows = dialog.findChild(QListWidget)
        self.assertEqual([rows.item(i).text().split(' · ')[0] for i in range(rows.count())
                          if rows.item(i).checkState() == Qt.CheckState.Checked], ['1', '2'])
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        self.assertEqual(len(self.w.track_group.joints), 1)

    def test_strand_operations_and_indirect_move(self):
        w, ed = self.w, self.ed
        self.click_part(1)
        w.strand_action.trigger()
        w.lock_action.trigger()
        locked = ed.plan
        self.check_copy()
        start = self.c.world_to_view().map(QPointF(*ed.part(2).center)).toPoint()
        QTest.mousePress(self.c, LEFT, pos=start)
        QTest.mouseMove(self.c, start + QPoint(18, 5))
        QTest.mouseRelease(self.c, LEFT, pos=start + QPoint(18, 5))
        self.assertIs(ed.plan, locked)
        self.assertEqual(ed.selection.keys, (1, 2))
        w.delete_action.trigger()
        w.panel.x.setValue(.02)
        w.panel.pose.click()
        self.assertIs(ed.plan, locked)
        self.assertEqual(ed.selection.keys, (1, 2))
        self.click_part(4)
        w.panel.y.setValue(.25)
        w.panel.pose.click()
        self.assertIs(ed.plan, locked)
        self.assertIn("lock", w.statusBar().currentMessage().lower())
        self.click_part(5)
        w.panel.y.setValue(.21)
        w.panel.pose.click()
        self.assertNotEqual(ed.plan.parts[-1], locked.parts[-1])
        self.assertEqual(ed.plan.parts[:-1], locked.parts[:-1])
        w.undo_action.trigger()
        self.click_part(1)
        w.strand_action.trigger()
        w.lock_action.trigger()
        self.check_copy()
        w.panel.x.setValue(.02)
        w.panel.pose.click()
        self.assertEqual(ed.part(1).center[0], .02)
        self.assertAlmostEqual(ed.part(4).center[0], self.start.parts[3].center[0] + .02)
        self.assertEqual(ed.part(5), self.start.parts[4])
        w.delete_action.trigger()
        self.assertEqual([p.id for p in ed.plan.parts], [3, 4, 5])
        self.assertEqual(ed.selection.keys, ())
        self.assertEqual(len(ed.plan.joints), 1)
        self.assertEqual(ed.plan.joints[0].b.part_id, 3)
        w.undo_action.trigger()
        self.assertEqual((ed.selection.keys, len(ed.plan.joints)), ((1, 2), 3))

    def test_drop_and_automatic_selection_share_one_step(self):
        w, ed = self.w, self.ed
        self.click_part(1)
        w.strand_action.trigger()
        w.catalog_action.setChecked(True)
        b = w.browser
        b.search.setText("S-127")
        key = 'n-atlas-c80.S-127'
        for cancel in (False, True):
            item = b.items_by_key[key][0]
            viewport = b.tree.viewport()
            b.tree.scrollToItem(item)
            self.app.processEvents()
            target = self.c.world_to_view().map(QPointF(*ed.part(1).connectors[0])).toPoint()
            end = viewport.mapFromGlobal(self.c.mapToGlobal(target))
            QTest.mousePress(viewport, LEFT, pos=b.tree.visualItemRect(item).center())
            QTest.mouseMove(viewport, end)
            self.assertTrue(self.c.drop_preview)
            if cancel:
                QTest.keyClick(b.tree, Qt.Key.Key_Escape)
            QTest.mouseRelease(viewport, LEFT, pos=end)
            if not cancel:
                self.assertEqual((ed.selection.keys, len(ed.plan.joints)), ((6,), 4))
                w.undo_action.trigger()
                self.assertIs(ed.plan, self.start)
                self.assertEqual(ed.selection.keys, (1, 2))
        self.assertTrue(ed.can_redo)
        w.redo_action.trigger()
        self.assertEqual((ed.selection.keys, len(ed.plan.joints)), ((6,), 4))
