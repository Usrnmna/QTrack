"""Exercise appearance through Preferences while an editable elevation plan stays open."""
from pathlib import Path
import tempfile
import unittest

from PySide6.QtCore import QPointF, QSettings, QSize, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QTabWidget

from tests.test_track_inspection import write_fixture
from trackplanner.appearance import apply_theme
from trackplanner.desktop import MainWindow
from trackplanner.plan_inspection import render_plan

GARDEN = Path(__file__).resolve().parents[1] / "docs/examples/garden-overpass.trackplan"


def dark(widget):
    return widget.palette().window().color().lightness() < widget.palette().windowText().color().lightness()


def appearance_page(window):
    """Open the normal modal Preferences dialog and select its Appearance page."""
    window.preferences_action.trigger()
    dialog = QApplication.activeModalWidget()
    pages = dialog.findChild(QTabWidget)
    index = [pages.tabText(i) for i in range(pages.count())].index("Appearance")
    pages.setCurrentIndex(index)
    return dialog


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.settings = QSettings(str(self.root / "display.ini"), QSettings.Format.IniFormat)
        self.addCleanup(self.reset_appearance)

    def reset_appearance(self):
        apply_theme("System")
        self.app.processEvents()

    def launch(self):
        w = MainWindow(self.root)
        self.addCleanup(w.deleteLater)
        return w

    def test_existing_settings_and_restart_before_show(self):
        values = dict(lengthUnit="in", fixedGrid=True, imperialGridIn=.5, metricGridMM=25.,
                      snapConnectors=False, snapSensitivity="Low", typeGrid=True,
                      startupScale="G", excludedSystems=["g-piko"], excludedBrands=["atlas"])
        for key, value in values.items():
            self.settings.setValue(key, value)
        self.settings.sync()
        w = self.launch()
        w.show()
        p = appearance_page(w)
        self.assertEqual(p.theme.currentText(), "System")
        p.theme.setCurrentText("Dark")
        p.accept()
        w.close()
        reopened = self.launch()
        self.assertFalse(reopened.isVisible())
        self.assertTrue(dark(reopened))
        reopened.show()
        p = appearance_page(reopened)
        self.assertEqual(p.theme.currentText(), "Dark")
        for key, value in values.items():
            self.assertEqual(reopened.settings.value(key, type=type(value)), value)
        p.theme.setCurrentText("System")
        p.accept()
        reopened.close()

    def test_live_surfaces_and_edit_history(self):
        w = self.launch()
        w.show()
        w.import_file(GARDEN)
        w.edit_action.trigger()
        w.grid.setChecked(True)
        w.elevation_action.trigger()
        w._pick_part(1)
        w.canvas.zoom(1.25)
        p = appearance_page(w)
        self.assertEqual(p.theme.currentText(), "System")
        self.assertFalse(w.editor.dirty)
        p.theme.setCurrentText("Light")
        self.assertFalse(w.editor.dirty)
        p.accept()
        w.command(w.editor.place, "g-piko.35209", (.1, .1))
        w.command(w.editor.place, "g-piko.35209", (.2, .2))
        w.undo_action.trigger()
        self.assertTrue(w.editor.dirty and w.editor.can_undo and w.editor.can_redo)
        ed, canvas = w.editor, w.canvas
        self.app.processEvents()
        before = ed.plan, ed.selection, list(ed._history), ed._index, canvas.scale, canvas.offset
        p = appearance_page(w)
        def pictures():
            size = QSize(80, 40)
            row = next(iter(w.browser.items_by_key.values()))[0]
            return [canvas.grab().toImage(), w.elevation.plot.grab().toImage(),
                    w.fit_action.icon().pixmap(size).toImage(), row.icon(0).pixmap(size).toImage(),
                    w.browser.gallery.item(0).icon().pixmap(size).toImage()]
        light = pictures()
        p.theme.setFocus()
        QTest.keyClick(p.theme, Qt.Key.Key_End)
        self.app.processEvents()
        self.assertEqual(p.theme.currentText(), "Dark")
        for widget in (p, w.menuBar(), w.browser.tree, w.browser.gallery):
            self.assertTrue(dark(widget))
        for name, a, b in zip(("canvas", "elevation", "toolbar", "catalog list", "Type grid"),
                              light, pictures()):
            self.assertNotEqual(a, b, name)
        self.assertEqual(render_plan(ed.plan, 320, 240).pixelColor(0, 0).name(), "#ffffff")
        p.theme.setCurrentText("System")
        p.accept()
        self.app.processEvents()
        self.assertIs(canvas.plan, before[0])
        self.assertEqual((ed.plan, ed.selection, ed._history, ed._index, canvas.scale, canvas.offset), before)
        w.redo_action.trigger()
        self.assertEqual(len(canvas.plan.parts), len(before[0].parts) + 1)
        w.undo_action.trigger()
        self.assertIs(canvas.plan, before[0])
        w.hide()

    def test_snapped_preview_and_coincident_markers_in_both_themes(self):
        w = self.launch()
        w.resize(1180, 800)
        w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(w))
        w.browser.search.setText("S-127")
        key = "n-atlas-c80.S-127"
        canvas = w.canvas
        w.command(w.editor.place, key, (0, 0))

        def choose(theme):
            dialog = appearance_page(w)
            dialog.theme.setCurrentText(theme)
            dialog.accept()
            self.app.processEvents()

        def visible_pixels(color):
            image = canvas.grab().toImage().convertToFormat(QImage.Format.Format_RGBA8888)
            pixel = bytes(QColor(color).getRgb())
            return bytes(image.constBits()).count(pixel)

        for theme in ("Light", "Dark"):
            choose(theme)
            tree = w.browser.tree
            item = w.browser.items_by_key[key][0]
            tree.scrollToItem(item)
            viewport = tree.viewport()
            end = canvas.world_to_view().map(QPointF(*canvas.plan.parts[0].connectors[1])).toPoint()
            dest = viewport.mapFromGlobal(canvas.mapToGlobal(end))
            QTest.mousePress(viewport, Qt.MouseButton.LeftButton, pos=tree.visualItemRect(item).center())
            QTest.mouseMove(viewport, dest)
            self.app.processEvents()
            self.assertTrue(canvas.drop_preview[1])
            self.assertGreater(visible_pixels(canvas.colors.preview), 10, theme)
            QTest.keyClick(tree, Qt.Key.Key_Escape)
            QTest.mouseRelease(viewport, Qt.MouseButton.LeftButton, pos=dest)
            self.assertIsNone(canvas.drop_preview)
        w.undo_action.trigger()
        w.import_file(write_fixture(self.root, "coincident", 0, 1))
        w.edit_action.trigger()
        w.panel.parts.setCurrentIndex(w.panel.parts.findData("3"))
        w.panel.x.setValue(.02)
        w.panel.pose.click()
        w.save_action.trigger()
        QTest.keyClick(w.locate_button, Qt.Key.Key_Space)
        joint = canvas.located_joint
        self.assertIsNotNone(joint)
        for theme in ("Light", "Dark"):
            choose(theme)
            self.assertIs(canvas.located_joint, joint)
            self.assertGreater(visible_pixels(canvas.colors.marker_a), 12, theme)
            self.assertGreater(visible_pixels(canvas.colors.marker_b), 12, theme)
        choose("System")
        w.hide()

    def test_catalog_rows_tiles_preview_and_menu_repaint_in_place(self):
        w = self.launch()
        w.resize(1180, 800)
        w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(w))
        b = w.browser
        b.scale.setCurrentText("G")
        b.series.setCurrentText("PIKO G-Track")
        b.type_buttons["Curves"].click()
        b.tree.setCurrentItem(b.items_by_key["g-piko.35213"][0])
        for view in (0, 1):
            b.tabs.setCurrentIndex(view)
            current = b.selected_key(), tuple(b.path)
            b.show_article("g-piko.35213")
            initial = None
            for theme in ("Light", "Dark"):
                p = appearance_page(w)
                p.theme.setCurrentText(theme)
                p.accept()
                self.app.processEvents()
                self.assertEqual((b.selected_key(), tuple(b.path)), current)
                surface = b.gallery if view else b.tree
                self.assertTrue(surface.isVisible())
                menu = w.preferences_action.parent()
                menu.popup(w.menuBar().mapToGlobal(w.menuBar().rect().bottomLeft()))
                self.app.processEvents()
                self.assertTrue(menu.isVisible())
                self.assertEqual(dark(menu), theme == "Dark")
                menu.hide()
                pictures = surface.grab().toImage(), b.preview.pixmap().toImage()
                if initial:
                    self.assertNotEqual(initial[0], pictures[0])
                    self.assertNotEqual(initial[1], pictures[1])
                initial = pictures
        w.close()
