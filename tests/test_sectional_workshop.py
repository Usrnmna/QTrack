"""Exercise Milestone 2 with Qt input on either the offscreen or Wayland platform."""
import os
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QApplication, QCheckBox, QDialogButtonBox, QFileDialog, QLineEdit,
                               QListWidget, QTabWidget)

from tools.gnome.exercise_editor import dialog_text, reopen
from trackplanner.catalog_browser import ROLE
from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, empty_layout, serialize
from tests.test_milestone_two import SLAB, STRAIGHT, turnout

LEFT = Qt.MouseButton.LeftButton
KEY = Qt.Key


class WorkshopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.launch()

    def launch(self):
        self.w = MainWindow(self.root)
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.resize(1160, 800)
        self.w.show()
        self.w.activateWindow()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))
        QTest.qWait(40)

    def capture(self, widget, name):
        """Write documentation captures only for an explicitly requested desktop walkthrough."""
        path = os.environ.get("QTRACK_WALKTHROUGH_IMAGES")
        if path:
            self.assertEqual(self.app.platformName(), "wayland")
            self.assertTrue(widget.grab().save(str(Path(path) / (name + ".png"))))

    def import_editor(self, name, plan):
        """Exercise the file chooser and the saved plan's Edit action."""
        path = self.root / (name+".trackplan")
        path.write_bytes(serialize(plan))
        self.w.import_action.trigger()
        picker = self.app.activeModalWidget()
        self.assertIsInstance(picker,QFileDialog)
        picker.selectFile(str(path))
        picker.accept()
        self.app.processEvents()
        self.w.edit_action.trigger()
        self.assertIsNotNone(self.w.editor)

    def tile(self, name):
        gallery = self.w.browser.gallery
        item, = gallery.findItems(name,Qt.MatchFlag.MatchExactly)
        gallery.setCurrentItem(item)
        gallery.setFocus()
        QTest.keyClick(gallery,KEY.Key_Return)
        self.app.processEvents()

    def drag(self, key, dest, *, cancel=False, target=None, screenshot=False):
        """Press a product tile, move across the splitter and release or press Escape."""
        b, c = self.w.browser, self.w.canvas
        tile = b.items_by_key[key][1]
        b.gallery.scrollToItem(tile)
        self.app.processEvents()
        view = b.gallery.viewport()
        start = b.gallery.visualItemRect(tile).center()
        end = view.mapFromGlobal(c.mapToGlobal(dest))
        QTest.mousePress(view, LEFT, pos=start)
        QTest.mouseMove(view, end, 15)
        self.app.processEvents()
        self.assertIsNotNone(c.drop_preview)
        preview, targets = c.drop_preview
        self.assertEqual(preview.definition_id,key)
        self.assertEqual(targets[0] if targets else None, target)
        if target:
            self.assertEqual(len(targets),2)
        if screenshot:
            self.capture(self.w,"catalog-type-grid")
        if cancel:
            QTest.keyClick(b.gallery,KEY.Key_Escape)
            self.assertIsNone(c.drop_preview)
        QTest.mouseRelease(view,LEFT,pos=end)
        self.app.processEvents()
        self.assertIsNone(c.drop_preview)
        self.assertTrue(b.gallery.isVisible() and c.isVisible())
        self.assertEqual(b.selected_key(),key)

    def test_repeated_piko_drops_and_navigation(self):
        w,b = self.w,self.w.browser
        dialog_text(w.new_action.trigger,"PIKO placement")
        w.catalog_action.setChecked(True)
        b.scale.setCurrentText("G")
        b.series.setCurrentText("PIKO G-Track")
        b.type_buttons["Turnouts"].click()
        switches = set(b.items_by_key)
        self.assertTrue(switches)
        b.type_buttons["Curved turnouts"].click()
        self.assertEqual(set(b.items_by_key),{"g-piko.35224","g-piko.35225"})
        self.assertFalse(switches & set(b.items_by_key))
        b.search.setText("35224")
        b.type_buttons[None].click()
        self.assertEqual(set(b.items_by_key),{"g-piko.35224"})
        self.assertEqual(set(dict(b.candidates())),set(b.items_by_key))
        b.search.clear()
        b.type_buttons["Curves"].click()
        self.capture(w,"track-catalog")
        before = set(b.items_by_key)
        b.tabs.setCurrentIndex(1)
        self.assertEqual(set(b.items_by_key),before)
        self.tile("R3")
        c = w.canvas
        long, short = "g-piko.35213","g-piko.35214"
        scroll = b.gallery.verticalScrollBar().value()
        for key, ratio in ((long,.25),(long,.6),(short,.85)):
            self.drag(key,QPoint(round(c.width()*ratio),c.height()//2),screenshot=key==short)
            self.assertEqual(b.gallery.verticalScrollBar().value(),scroll)
            self.assertIn("R3",b.breadcrumb.text())
        self.assertEqual([p.definition_id for p in c.plan.parts],[long,long,short])
        w.undo_action.trigger()
        self.assertEqual([p.definition_id for p in c.plan.parts],[long,long])
        self.drag(short,c.rect().center(),cancel=True)
        self.assertEqual(len(c.plan.parts),2)
        b.place.click()
        QTest.mouseClick(c,LEFT,pos=c.rect().center())
        self.assertEqual(c.plan.parts[-1].definition_id,short)
        b.back.setFocus()
        QTest.keyClick(b.back,KEY.Key_Space)
        self.assertEqual(b.gallery.currentItem().text(),"R3")
        self.assertIs(w.focusWidget(), b.gallery)
        QTest.keyClick(b.home,KEY.Key_Space)
        self.assertEqual((b.scale.currentText(),b.series.currentText(),b.circuit.currentText()),
                         ("G","PIKO G-Track","2-rail DC"))
        self.assertTrue(b.gallery.findItems("Curved",Qt.MatchFlag.MatchExactly))
        self.assertTrue(w.save())

    def test_system_level_retains_filters_and_focus(self):
        b = self.w.browser
        b.scale.setCurrentText("G")
        b.type_buttons["Curves"].click()
        b.tabs.setCurrentIndex(1)
        piko = next(b.gallery.item(i) for i in range(b.gallery.count())
                    if b.gallery.item(i).text().startswith("PIKO"))
        # Exercise pointer navigation as well as keyboard activation.
        QTest.mouseClick(b.gallery.viewport(), LEFT, pos=b.gallery.visualItemRect(piko).center())
        self.tile("R3")
        expected = {"g-piko.35213", "g-piko.35214"}
        self.assertEqual(set(b.items_by_key), expected)
        b.tabs.setCurrentIndex(0)
        self.assertEqual(set(b.items_by_key), expected)
        self.assertEqual({self.w.panel.catalog.itemData(i) for i in range(self.w.panel.catalog.count())},expected)
        b.tabs.setCurrentIndex(1)
        b.back.click()
        self.assertEqual(b.gallery.currentItem().text(), "R3")
        b.back.click()
        self.assertTrue(b.gallery.currentItem().text().startswith("PIKO"))
        b.home.click()
        self.assertEqual(b.active_type,None)
        self.assertEqual(b.scale.currentText(),"G")

    def test_nearby_ends_and_slab_reopen(self):
        ed = Editor(empty_layout("n-tomix-finetrack"))
        for y in (.001,-.001):
            ed.place(SLAB+"1047",(0,y))
        self.import_editor("Slab workshop",ed.plan)
        w,b,c = self.w,self.w.browser,self.w.canvas
        w.clear_track_selection()
        w.catalog_action.setChecked(True)
        b.scale.setCurrentText("N")
        b.series.setCurrentText("Tomix Fine Track")
        b.type_buttons["Straights"].click()
        b.tabs.setCurrentIndex(1)
        self.tile("Slab straights")
        # Both free positive-x ends are within 14 logical pixels. Read the quantized pointer
        # coordinate independently to determine the nearer one (lower ID wins an exact tie).
        pos = c.world_to_view().map(QPointF(.07,0)).toPoint()
        y = c.world_to_view().inverted()[0].map(pos.toPointF()).y()
        which = 1 if y >= 0 else 2
        target = c.plan.parts[which-1].connectors[0]
        self.drag(SLAB+"1048",pos,target=target)
        j, = c.plan.joints
        self.assertEqual((j.a.part_id,j.a.index,j.b.part_id,j.b.index),(3,0,which,0))
        snap = c.plan
        w.undo_action.trigger()
        self.assertEqual(c.plan,ed.plan)
        w.redo_action.trigger()
        w.save_action.trigger()
        reopen(w,"Slab workshop")
        self.assertEqual(w.canvas.plan,snap)

    def test_copy_paste_and_stock_across_plans(self):
        w = self.w
        self.import_editor("Turnout source",turnout().plan)
        w.group_copy_action.trigger()
        dialog = self.app.activeModalWidget()
        items = dialog.findChild(QListWidget)
        for i in range(items.count()):
            items.item(i).setCheckState(Qt.CheckState.Checked if i < 3 else Qt.CheckState.Unchecked)
        dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Ok).click()
        self.assertIn("Beyond",w.statusBar().currentMessage())

        def paste_and_save():
            original = w.canvas.plan
            w.paste_action.trigger()
            self.assertTrue(w.canvas.placing)
            QTest.mouseClick(w.canvas,LEFT,pos=w.canvas.rect().center()+QPoint(0,55))
            saved = w.canvas.plan
            self.assertEqual(len(saved.parts),len(original.parts)+3)
            self.assertEqual(len(saved.joints),len(original.joints)+2)
            w.undo_action.trigger()
            self.assertEqual(w.canvas.plan,original)
            w.redo_action.trigger()
            self.assertEqual(w.canvas.plan,saved)
            w.save_action.trigger()
            reopen(w,w.plan_name)
            self.assertEqual(w.canvas.plan,saved)

        paste_and_save()  # Three source straights + two copies = five required.
        destination = Editor(empty_layout())
        destination.place("n-atlas-c80.T-4L",(0,0))
        self.import_editor("Turnout destination",destination.plan)
        paste_and_save()  # Two copied straights required. ID 1 was already taken.
        w.inventory_action.trigger()
        stock = self.app.activeModalWidget()
        stock.findChild(QLineEdit).setText(STRAIGHT)
        stock.quantity.setValue(3)
        stock.apply.click()
        self.assertEqual([stock.table.currentItem().text(i) for i in (1,2,3)],["2","3","0"])
        stock.accept()
        w.close()
        self.launch()
        for name, required, missing in (("Turnout destination",2,0),("Turnout source",5,2)):
            reopen(self.w,name)
            self.w.inventory_action.trigger()
            stock = self.app.activeModalWidget()
            stock.findChild(QLineEdit).setText(STRAIGHT)
            self.assertEqual([stock.table.currentItem().text(i) for i in (1,2,3)],
                             [str(required),"3",str(missing)])
            if missing:
                self.capture(stock,"owned-stock")
            stock.accept()

    def test_preferences_restart_and_omitted_system(self):
        w,b = self.w,self.w.browser
        self.assertEqual(len(dict(b.candidates())),len(b.definitions))
        w.units.setCurrentIndex(w.units.findData("in"))
        w.grid.setChecked(True)
        w.preferences_action.trigger()
        pref = self.app.activeModalWidget()
        self.assertEqual(pref.units.currentIndex(),w.units.currentIndex())
        self.assertTrue(pref.findChild(QCheckBox).isChecked())
        self.capture(pref,"joint-limits")
        pref.findChild(QTabWidget).setCurrentIndex(1)
        pref.start_scale.setCurrentText("N")
        pref.view.setCurrentIndex(1)
        for i in range(pref.systems.topLevelItemCount()):
            brand = pref.systems.topLevelItem(i)
            if brand.data(0,ROLE) == "piko":
                brand.setCheckState(0,Qt.CheckState.Unchecked)
            if brand.data(0,ROLE) == "atlas":
                for j in range(brand.childCount()):
                    child = brand.child(j)
                    if child.data(0,ROLE) == "n-atlas-c80":
                        child.setCheckState(0,Qt.CheckState.Unchecked)
                self.assertEqual(brand.checkState(0),Qt.CheckState.PartiallyChecked)
        pref.accept()
        self.assertFalse(any(key.startswith(("g-piko.","ho-piko-a.","n-atlas-c80.")) for key in b.items_by_key))
        w.close()
        self.launch()
        b = self.w.browser
        self.assertEqual((b.scale.currentText(),b.tabs.currentIndex(),self.w.units.currentData()),("N",1,"in"))
        self.assertTrue(self.w.grid.isChecked())
        b.scale.setCurrentText("G")
        self.assertTrue(all(key.startswith("g-lgb.") for key in b.items_by_key))
        self.assertEqual(self.w.settings.value("startupScale"),"N")
        self.import_editor("Excluded Atlas",turnout().plan)
        self.assertEqual(self.w.canvas.plan,turnout().plan)
        self.assertFalse(any(key.startswith("n-atlas-c80.") for key,_ in b.candidates()))
        self.assertEqual({self.w.panel.catalog.itemData(i) for i in range(self.w.panel.catalog.count())},
                         set(b.items_by_key))
