"""Browse real definitions, select a canvas node, attach one part and exercise undo."""
from dataclasses import replace
import math
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPointF, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from trackplanner.catalog_browser import CatalogBrowser
from trackplanner.desktop import MainWindow
from trackplanner.editing import empty_layout

O_TRACK = "o-lionel-fastrack.S-254"
CURVED = "ho-hornby.T-C2-L"


class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.w = MainWindow(Path(temp.name))
        self.addCleanup(self.w.deleteLater)
        self.addCleanup(self.w.hide)
        self.w.show()
        self.app.processEvents()

    def test_adapter_filters_the_selected_end_and_preserves_real_indexes(self):
        w, b = self.w, self.w.browser
        w.command(w.editor.place, "n-minitrix.14907", (0, 0))
        w._pick_node(1, 0)
        b.search.setText("20-045")
        self.assertEqual(b.selected_key(), "n-kato-unitrack.20-045")
        self.assertEqual([b.end.itemData(i) for i in range(b.end.count())], [1])
        b.attach.click()
        joint, = w.editor.plan.joints
        self.assertEqual((joint.a.index, joint.b.index), (1, 0))
        w._pick_node(2, 0)
        b.search.clear()
        self.assertIn("n-kato-unitrack.S-62", dict(b.candidates()))
        self.assertNotIn("n-minitrix.14907", dict(b.candidates()))

    def test_discovery(self):
        b = self.w.browser
        self.assertTrue(b.isVisible())
        self.assertEqual([b.scale.itemText(i) for i in range(b.scale.count())], ["Any scale", "G", "HO", "N", "O", "OO", "S", "TT", "Toy", "Z"])
        self.assertEqual(set(dict(b.candidates())), set(b.definitions))
        b.scale.setCurrentText("N")
        self.assertEqual(set(dict(b.candidates())),
                         {k for k, d in b.definitions.items() if d.system.scale == "N"})
        b.series.setCurrentText("Kato Unitrack")
        b.search.setText("20-030")
        self.assertEqual(b.selected_key(), "n-kato-unitrack.S-64")
        item = b.tree.currentItem()
        self.assertEqual([item.text(i) for i in range(3)], ["Straight","64 mm","20-030"])
        self.assertFalse(item.icon(0).isNull())
        b.scale.setCurrentText("Z")
        b.search.setText("2811")
        self.assertEqual(b.selected_key(), "z-atlas-code55.2811")
        b.scale.setCurrentText("OO")
        b.search.setText("switched curve left")
        self.assertIn(CURVED, b.items_by_key)
        b.tree.setCurrentItem(b.items_by_key[CURVED][0])
        self.assertEqual(b.selected_key(), CURVED)
        self.assertEqual(b.tree.currentItem().parent().text(0), "Hornby · Curved points")
        self.assertTrue(b.place.isVisible())  # First launch includes an editable board.
        b.search.setText("unmatched")
        self.assertFalse(b.selected_key())
        self.assertEqual(b.tree.topLevelItemCount(), 0)

    def test_piko_search_icons_and_connector_menu(self):
        """Browse all G families, check the mirrored turnout symbols and attach at a free branch."""
        w, b = self.w, self.w.browser
        b.scale.setCurrentText("G")
        self.assertEqual(b.tree.topLevelItemCount(), 5)
        b.search.setText("G320")
        self.assertEqual(b.tree.currentItem().text(1), "321.54 mm")
        b.search.setText("35228")
        self.assertEqual(b.tree.currentItem().text(1), "417.69 mm · R 921.54 mm · 22.5°")
        left = b.preview.pixmap().toImage()
        b.search.setText("35229")
        right = b.preview.pixmap().toImage()
        self.assertFalse(left.isNull())
        self.assertNotEqual(left, right)
        # The through route is centered near the bottom of the left-hand symbol.
        def centroid(image):
            return sum(y * image.pixelColor(x, y).alpha() for x in range(image.width())
                       for y in range(image.height()))
        self.assertGreater(centroid(left), centroid(right))
        b.search.clear()
        w._display(empty_layout("g-piko"), "Garden", None)
        w.start_edit()
        w.command(w.editor.place, "g-piko.35228", (0, 0))
        w._pick_node(1, 2)
        w.catalog_action.setChecked(True)
        self.assertFalse(b.scale.isEnabled())
        self.assertEqual(set(dict(b.candidates())),
                         {k for k in w.editor.definitions if k.startswith(("g-piko.", "g-lgb."))})
        b.search.setText("35281")
        self.assertEqual(b.end.count(), 2)
        b.attach.click()
        joint, = w.canvas.plan.joints
        self.assertEqual((joint.a.index, joint.b.index), (0, 2))
        self.assertLess(math.dist(joint.a.point, joint.b.point), 1e-12)
        w._pick_node(1, 2)
        self.assertFalse(list(b.candidates()))
        w.save()

    def test_power_filter_across_both_menus(self):
        """Same-gauge FasTrack has distinct AC and DC choices, including during a selected joint."""
        w, b, p = self.w, self.w.browser, self.w.panel
        b.scale.setCurrentText("O")
        self.assertEqual([b.circuit.itemText(i) for i in range(b.circuit.count())],
                         ["2-rail DC", "3-rail AC", "3-rail DC"])
        for group in ("3-rail DC", "3-rail AC"):
            p.circuit.setCurrentText(group)
            self.assertEqual(b.circuit.currentText(), group)
            self.assertEqual({d.system.electrical_group for _,d in b.candidates()}, {group})
            self.assertEqual({p.catalog.itemData(i) for i in range(p.catalog.count())},
                             set(dict(b.candidates())))
            b.search.setText("O72")
            self.assertIn("center radius 914.4 mm", b.tree.currentItem().text(1))
        w._display(empty_layout(), "Power", None)
        w.start_edit()
        w.command(w.editor.place, "o-lionel-fastrack-dc.S-254", (0,0))
        w._pick_node(1, 0)
        self.assertFalse(b.circuit.isEnabled())
        self.assertEqual(b.circuit.currentText(), "3-rail DC")
        self.assertTrue(all(k.startswith("o-lionel-fastrack-dc.") for k,_ in b.candidates()))
        w.save()

    def test_same_scale_rail_count_groups(self):
        """With gauge, voltage and joiner held constant each rail count gets a separate menu."""
        track = self.w.browser.definitions[O_TRACK]
        definitions = {str(count): replace(track, system=replace(track.system, rail_count=count))
                       for count in (2, 3)}
        browser = CatalogBrowser(definitions)
        self.addCleanup(browser.close)
        for count in (2, 3):
            browser.circuit.setCurrentText(f"{count}-rail AC")
            self.assertEqual(list(dict(browser.candidates())), [str(count)])
            self.assertEqual(browser.tree.topLevelItem(0).child(0).childCount(), 1)

    def test_canvas_attachment_and_shared_context(self):
        w = self.w
        w._display(empty_layout(), "Workshop", None)
        w.start_edit()
        w.panel.scale.setCurrentText("O")
        w.command(w.editor.place, O_TRACK, (0, 0))
        self.app.processEvents()
        part = w.canvas.plan.parts[0]
        point = w.canvas.world_to_view().map(QPointF(*part.connectors[1])).toPoint()
        QTest.mouseClick(w.canvas, Qt.MouseButton.LeftButton, pos=point)
        self.assertEqual(w.panel.moving.currentData(), 1)
        self.assertEqual({w.panel.catalog.itemData(i) for i in range(w.panel.catalog.count())},
                         {k for k in w.editor.definitions if k.startswith("o-lionel-fastrack.")})
        w.catalog_action.setChecked(True)
        self.assertFalse(w.browser.scale.isEnabled())
        self.assertTrue(all(d.system.scale == "O" for _, d in w.browser.candidates()))
        w.browser.series.setCurrentText("Lionel FasTrack")
        w.browser.search.setText("O36 22.5")
        self.assertEqual(w.browser.selected_key(), "o-lionel-fastrack.C-457-23")
        w.browser.end.setCurrentIndex(1)
        w.browser.attach.click()
        self.assertIs(w.pages.currentWidget(), w.canvas)
        before = w.canvas.plan
        self.assertEqual(len(before.parts), 2)
        j, = before.joints
        self.assertEqual((j.a.index,j.b.index), (1,1))
        self.assertLess(math.dist(j.a.point,j.b.point), 1e-12)
        w.undo_action.trigger()
        self.assertEqual(len(w.canvas.plan.parts), 1)
        w.redo_action.trigger()
        self.assertEqual(w.canvas.plan, before)
        w._pick_node(part.id, 1)
        self.assertEqual(w.panel.catalog.count(), 0)
        self.assertFalse(w.panel.connect_button.isEnabled())
        w.catalog_action.setChecked(True)
        self.assertEqual(w.browser.tree.topLevelItemCount(), 0)
        w.browser.clear.click()
        self.assertTrue(w.browser.scale.isEnabled())
        self.assertEqual(w.browser.search.text(),"O36 22.5")
        w.browser.search.clear()
        w.browser.scale.setCurrentText("N")
        self.assertEqual({w.panel.catalog.itemData(i) for i in range(w.panel.catalog.count())},
                         {k for k, d in w.editor.definitions.items() if d.system.scale == "N"})
        w.save()
        w.open_file(str(Path(__file__).parent / "fixtures/mixed-junction.trackapp"))
        w._pick_node(3, 2)
        w.catalog_action.setChecked(True)
        self.assertFalse(w.browser.place.isVisible())
        self.assertFalse(w.browser.scale.isEnabled())
        self.assertIn("joined", w.browser.context.text())
        w.browser.clear.click()
        self.assertTrue(w.browser.scale.isEnabled())

    def test_type_gallery_and_list_share_one_project(self):
        """Selecting a thumbnail survives switching views; both modes use the current free node."""
        w, b = self.w, self.w.browser
        w._display(empty_layout("g-piko"), "Garden", None)
        w.start_edit()
        w.command(w.editor.place,"g-piko.35224",(0,0))
        w._pick_node(1,2)
        before = w.canvas.plan
        w.catalog_action.setChecked(True)
        b.tabs.setCurrentIndex(1)
        self.assertTrue(b.gallery.isVisible())
        self.assertFalse(b.tree.isVisible())
        b.type_buttons["Curved turnouts"].click()
        b.gallery.itemActivated.emit(b.gallery.item(0))  # R3 / R5 family
        expected = {"g-piko.35224","g-piko.35225"}
        self.assertEqual({b.gallery.item(i).data(Qt.ItemDataRole.UserRole) for i in range(b.gallery.count())}, expected)
        self.assertEqual(w.panel.catalog.count(),2)
        b.gallery.setCurrentRow(1)
        chosen = b.selected_key()
        self.assertIn(chosen,expected)
        self.assertIn(chosen.split(".")[-1],b.details.text())
        b.tabs.setCurrentIndex(0)
        self.assertEqual(b.selected_key(),chosen)
        self.assertEqual(set(dict(b.candidates())),
                         expected)
        self.assertIs(w.canvas.plan,before)
        b.tabs.setCurrentIndex(1)
        b.type_buttons["Curves"].click()
        b.search.setText("16000")
        self.assertEqual(b.gallery.count(),1)
        if b.gallery.item(0).data(Qt.ItemDataRole.UserRole) is None:
            b.gallery.itemActivated.emit(b.gallery.item(0))
        self.assertEqual(b.selected_key(),"g-lgb.C-1195-23")
        b.attach.click()
        self.assertEqual(len(w.canvas.plan.joints),1)
        w._pick_node(1,2)
        w.catalog_action.setChecked(True)
        self.assertEqual(b.gallery.count(),0)
        self.assertFalse(any(tile.isVisible() for tile in b.type_buttons.values()))
        w.save()
        reopened = MainWindow(w.library.path.parent)
        self.addCleanup(reopened.close)
        self.assertEqual(reopened.browser.tabs.currentIndex(),1)
