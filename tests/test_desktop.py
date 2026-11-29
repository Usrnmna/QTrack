"""Qt integration tests. Set QT_QPA_PLATFORM=offscreen for headless runs."""
from pathlib import Path
import tempfile
import unittest

from PySide6.QtWidgets import QApplication, QFileDialog

from trackplanner.desktop import MainWindow

FIXTURE = Path(__file__).parent / "fixtures" / "atlas-pair.trackapp"


class DesktopTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.data_dir = Path(tmp.name)

    def test_open_and_failed_replacement(self):
        """Use the real action and dialog, then check model and camera survive failure."""
        window = MainWindow(self.data_dir)
        self.addCleanup(window.close)
        window.show()
        window.open_action.trigger()
        dialog = window.findChild(QFileDialog)
        self.assertTrue(dialog.isVisible())
        dialog.selectFile(str(FIXTURE.resolve()))
        dialog.accept()
        self.app.processEvents()
        previous = window.canvas.plan
        self.assertEqual(len(previous.parts), 2)
        self.assertFalse(window.library.path.exists())
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.trackapp"
            path.write_bytes(b"invalid")
            window.open_file(str(path))
            self.assertIn("Invalid JSON", window.statusBar().currentMessage())
            self.assertIs(window.canvas.plan, previous)

    def test_library_selection_survives_failed_import(self):
        """An invalid import preserves selected ID, camera and title after navigation."""
        window = MainWindow(self.data_dir)
        self.addCleanup(window.close)
        window.show()
        window.import_file(str(FIXTURE))
        mixed = FIXTURE.with_name("mixed-junction.trackapp")
        window.import_file(str(mixed))
        window.canvas.zoom(2)
        current = window.listing.currentItem()
        self.assertEqual(current.text(1), "9")
        plan, offset = window.canvas.plan, window.canvas.offset
        window.import_file(str(self.data_dir / "missing.trackapp"))
        self.assertIs(window.canvas.plan, plan)
        self.assertEqual(window.canvas.offset, offset)
        self.assertEqual(window.windowTitle(), "mixed-junction — QTrack")
        self.assertEqual(window.listing.currentItem(), current)
        self.assertEqual(window.listing.topLevelItemCount(), 2)
        window.open_file(str(FIXTURE))
        self.assertIsNone(window.displayed_id)
        self.assertEqual(window.listing.topLevelItemCount(), 2)
        window.reopen_button.click()
        self.assertEqual(window.canvas.plan, plan)
        self.assertEqual(window.windowTitle(), "mixed-junction — QTrack")

    def test_expanding_workspace_and_grid(self):
        """Exercise off-board edits, a smaller viewport, the grid raster and a clean restart."""
        from PySide6.QtCore import QPointF
        from trackplanner.editing import empty_layout, serialize

        w = MainWindow(self.data_dir)
        self.addCleanup(w.close)
        w.show()
        w._display(empty_layout("g-piko"), "Garden", None)
        w.start_edit()
        c = w.canvas
        boundary = c.plan.boundary
        w.command(w.editor.place, "g-piko.35224", (3, -2), 33)
        w.resize(800, 560)
        self.app.processEvents()

        def check_frame():
            for part in c.plan.parts:
                for bed in part.beds:
                    for p in bed:
                        at = c.world_to_view().map(QPointF(*p))
                        self.assertGreaterEqual(min(at.x(), at.y(), c.width()-at.x(), c.height()-at.y()), 23.9)
        check_frame()
        c.zoom(2)
        w.command(w.editor.transform, 1, (-5, 3), 29)
        check_frame()
        self.assertEqual(c.plan.boundary, boundary)
        original = serialize(c.plan)
        w.save()
        self.assertFalse(w.grid.isChecked())
        before = c.grab().toImage()
        self.assertEqual(before.pixelColor(0,0).name(), c.colors.background)
        w.grid.click()
        self.assertTrue(c.show_grid)
        self.assertNotEqual(c.grab().toImage(), before)
        for unit in ("mm","cm","m","in","ft"):
            w.units.setCurrentIndex(w.units.findData(unit))
            self.assertGreaterEqual(c.grid_step()*c.scale, 32-1e-9)
        c.zoom(1.25)
        c.offset += QPointF(17, -13)
        c.update()
        on = c.grab().toImage()
        # Sample the first visible vertical grid line between two horizontal lines.
        spacing = c.grid_step()*c.scale
        line = round(c.offset.x() % spacing)
        ratio = c.devicePixelRatioF()
        x = round(line*ratio)
        y = round(((c.offset.y() + spacing / 2) % spacing) * ratio)
        self.assertEqual(original, serialize(c.plan))
        self.assertFalse(w.editor.dirty)
        reopened = MainWindow(self.data_dir)
        self.addCleanup(reopened.close)
        self.assertTrue(reopened.grid.isChecked())
        w.grid.click()
        self.assertFalse(c.show_grid)
        off = c.grab().toImage()
        self.assertTrue(any(off.pixelColor(i, y).name() == c.colors.background and
                            on.pixelColor(i, y) != off.pixelColor(i, y)
                            for i in range(max(0, x-2), min(x+3, on.width()))))

    def test_both_catalogs_unavailable(self):
        """Fail before replacing a visible layout or writing a second library entry."""
        from unittest.mock import patch
        from trackplanner.catalog import resolve_catalog

        window = MainWindow(self.data_dir)
        self.addCleanup(window.close)
        window.import_file(str(FIXTURE))
        plan, rows = window.canvas.plan, window.library.entries()
        with patch("trackplanner.catalog._snapshot",
                   side_effect=lambda disabled: resolve_catalog(self.data_dir, disabled)):
            for action in (window.open_file, window.import_file):
                action(str(FIXTURE))
                self.assertIn("Reinstall the catalog bundle", window.statusBar().currentMessage())
                self.assertIs(window.canvas.plan, plan)
                self.assertEqual(window.library.entries(), rows)
        self.assertEqual(window.library.reopen(rows[0].id)[1], plan)

    def test_raster_oracle_rejects_unrotated_rails(self):
        """Keep correct joint/bed geometry but paint both rails at zero rotation."""
        from dataclasses import replace
        from PySide6.QtCore import QPointF
        from tools.gnome.exercise import check_pixels
        from trackplanner.importer import open_plan

        window = MainWindow(self.data_dir)
        self.addCleanup(window.close)
        window.show()
        self.app.processEvents()
        canvas = window.canvas
        plan = open_plan(FIXTURE)
        incorrect = []
        for part in plan.parts:
            x, y = part.center
            rails = tuple(((x-.0635, y+dy), (x+.0635, y+dy)) for dy in (-.0045, .0045))
            incorrect.append(replace(part, rails=rails))
        canvas.set_plan(replace(plan, parts=tuple(incorrect)))
        origin = QPointF(canvas.width()/2, canvas.height()/2)
        scale = min((canvas.width()-48)/2.438, (canvas.height()-48)/1.22)
        with self.assertRaisesRegex(AssertionError, "rail"):
            check_pixels(canvas, origin, scale, "open")

    def test_editable_snapshot_is_protected_after_restart(self):
        """Copy precisely the inspected bytes and guard the source on later export and recovery."""
        window = MainWindow(self.data_dir)
        self.addCleanup(window.close)
        path = self.data_dir / "source.trackapp"
        raw = FIXTURE.read_bytes()
        path.write_bytes(raw)
        window.open_file(str(path))
        self.assertIsNone(window.editor)
        self.assertFalse(window.export_action.isEnabled())
        path.write_bytes(b"external change")
        window.copy_action.trigger()
        key = window.displayed_id
        self.assertEqual(window.library.original(key), raw)
        window.command(window.editor.place, "n-atlas-c80.T-4L", (.2,.1))
        window.save_action.trigger()
        window.close()
        reopened = MainWindow(self.data_dir)
        self.addCleanup(reopened.close)
        reopened.listing.setCurrentItem(reopened.listing.topLevelItem(0))
        reopened.reopen_button.click()
        reopened.edit_action.trigger()
        for backup in (True, False):
            reopened.export_file(str(path), backup)
            self.assertIn("preserve", reopened.statusBar().currentMessage())
            self.assertEqual(path.read_bytes(), b"external change")
        recovered = self.data_dir / "original.trackapp"
        reopened.export_file(str(recovered), True)
        self.assertEqual(recovered.read_bytes(), raw)

    def test_full_length_imported_id_and_rotation(self):
        """Qt selection must address the exact integer ID and preserve an untouched rotation."""
        import json
        data = json.loads(FIXTURE.read_bytes())
        key = 2**80
        data.update(parts=[[key,"n-atlas-c80.S-127",0,0,1e20]], connections=[])
        path = self.data_dir / "large-id.trackapp"
        path.write_text(json.dumps(data))
        w = MainWindow(self.data_dir)
        w.import_file(str(path))
        w.start_edit()
        self.assertEqual(w.canvas.selected, key)
        w.panel.x.setValue(.11)
        w.panel.pose.click()
        self.assertEqual(w.editor.part(key).degrees, 1e20)
        self.assertTrue(w.save())
        w.close()

    def test_bridge_deck_paints_above_lower_track(self):
        """An upper bridge occludes the later-placed lower rail only within its deck footprint."""
        from PySide6.QtCore import QPointF
        from trackplanner.editing import Editor, empty_layout
        from trackplanner.elevation import Profile, Structure

        ed = Editor(empty_layout("g-piko"))
        ed.place("g-piko.35208", (0,0))
        ed.place("g-piko.35208", (0,0), 90)
        w = MainWindow(self.data_dir)
        self.addCleanup(w.close)
        w.show()
        w._display(ed.plan,"Crossing",None)
        c = w.canvas
        self.app.processEvents()

        def color(x,y):
            shot = c.grab()
            point = c.world_to_view().map(QPointF(x,y)) * shot.devicePixelRatio()
            return shot.toImage().pixelColor(round(point.x()),round(point.y())).name()

        before = color(.0225,0)
        outside = color(.0225,.15)
        deck = Structure("Bridge",0,.6,.10,thickness=.01)
        ed.set_profiles([Profile("Above",((1,1,0),),.1,.1,(deck,))])
        w._display(ed.plan,"Crossing",None)
        self.assertNotEqual(before,color(.0225,0))
        self.assertEqual(color(.0225,0),c.colors.bed)
        self.assertEqual(outside,color(.0225,.15))
