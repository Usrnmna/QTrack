"""Exercise native project annotations and portable tracing through the Qt desktop."""
import base64
from dataclasses import replace
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit

from trackplanner import annotations, editing
from trackplanner.annotation_panel import load_image
from trackplanner.desktop import MainWindow
from trackplanner.importer import ImportFailure, open_plan, parse_plan

FIXTURE = Path(__file__).parent / "fixtures" / "annotated-turnout.trackapp"
BRANCH = ((2, 1, 0), (1, 0, 2))


class AnnotationWorkflow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.w = self.window("source")
        self.pick(self.w.import_action, FIXTURE)
        self.w.edit_action.trigger()
        self.w.resize(1250, 760)
        self.app.processEvents()

    def window(self, name):
        w = MainWindow(self.root / name)
        self.addCleanup(w.deleteLater)
        self.addCleanup(w.hide)
        w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(w))
        return w

    def pick(self, action, path):
        """Complete QTrack's local file picker for imports, native copies and opens."""
        action.trigger()
        self.choose(path)

    def choose(self, path):
        self.app.processEvents()
        dlg = self.app.activeModalWidget()
        self.assertIsInstance(dlg, QFileDialog)
        dlg.setDirectory(str(path.parent))
        dlg.findChild(QLineEdit, "fileNameEdit").setText(path.name)
        dlg.accept()
        self.app.processEvents()

    def shot(self, window, name):
        """Capture the verified widget state only in a specifically requested evidence run."""
        directory = os.getenv("QTRACK_ANNOTATION_SCREENSHOTS")
        if directory:
            self.assertEqual(self.app.platformName(), "wayland")
            self.app.processEvents()
            QTest.qWait(150)
            self.assertTrue(window.grab().save(str(Path(directory) / name)))

    def test_label_and_both_measurements_follow_moved_turnout(self):
        w = self.w
        w.annotation_action.trigger()
        dlg = self.app.activeModalWidget()
        dlg.anchor.setCurrentIndex(next(i for i in range(dlg.anchor.count()) if dlg.anchor.itemData(i) == (1, 2)))
        dlg.text.setText("Siding entrance")
        dlg.add.click()
        dlg.accept()
        w.measure_action.trigger()
        dlg = self.app.activeModalWidget()
        for leg in BRANCH:
            dlg.next.setCurrentIndex(next(i for i in range(dlg.next.count()) if dlg.next.itemData(i) == leg))
            dlg.add.click()
        dlg.pin_direct.click()
        dlg.pin_along.click()
        dlg.reject()
        plan = w.editor.plan
        self.assertEqual(plan.labels[0].anchor, (1, 2))
        self.assertEqual([p.kind for p in plan.pins], ["direct", "along"])
        self.assertEqual(plan.pins[1].legs, BRANCH)
        # Catalog drawing: approach + entry tangent + 15-degree arc + small
        # drafting gap from the analytical arc end to the traced exit lead + exit lead.
        r, angle = .34588, math.pi / 12
        curve_end = (-.0455 + r * math.sin(angle), r * (1 - math.cos(angle)))
        along = (.127 + .018 + r * angle + math.dist(curve_end, (.04402, .01179))
                 + math.dist((.04402, .01179), (.06141, .01644)))
        direct = math.hypot(.06141 + .1905, .01644)
        for unit in ("mm", "in"):
            w.units.setCurrentIndex(w.units.findData(unit))
            items = annotations.markings(plan, unit)
            self.assertEqual(items[0].points, ((.06141, .01644),))
            for item, expected, reading in zip(items[1:], (direct, along),
                                               ("≈9 15/16 in", "≈9 63/64 in"), strict=True):
                self.assertAlmostEqual(item.meters, expected, places=10)
                self.assertIn(reading if unit == "in" else f"{expected*1000:.7g} mm", item.text)
        w.panel.parts.setCurrentIndex(w.panel.parts.findData("1"))
        w.panel.x.setValue(.02)
        w.panel.y.setValue(.064)
        w.panel.angle.setValue(90)
        w.panel.pose.click()
        w.save_action.trigger()
        self.assertFalse(w.editor.dirty)
        w.reopen_button.click()
        plan = w.canvas.plan
        items = annotations.markings(plan, "in")
        self.assertEqual(plan.pins[1].legs, BRANCH)
        for got, expected in zip(items[0].points[0], (.02 - .01644, .064 + .06141)):
            self.assertAlmostEqual(got, expected)
        self.assertAlmostEqual(items[1].meters, direct)
        self.assertAlmostEqual(items[2].meters, along)
        self.assertEqual(items[2].points[-1], items[0].points[0])
        self.assertEqual(w.canvas.unit, "in")
        self.shot(w, "anchored-measurements.png")

    def test_calibrate_trace_save_relocate_without_source(self):
        w = self.w
        path = self.root / "survey.png"
        shutil.copyfile(FIXTURE.with_name("benchwork-survey.png"), path)
        source = QImage(str(path))
        w.trace_action.trigger()
        dlg = self.app.activeModalWidget()
        dlg.browse.click()
        self.choose(path)
        # Calibration crosses the image diagonally; 30:40:50 pixel triangle.
        for x, y in ((10, 10), (40, 50)):
            pt = dlg.preview.image_to_view(QPointF(x, y)).toPoint()
            QTest.mouseClick(dlg.preview, Qt.MouseButton.LeftButton, pos=pt)
        dlg.distance.setValue(.15)
        dlg.x.setValue(.19)
        dlg.y.setValue(-.12)
        dlg.angle.setValue(180)
        dlg.apply.click()
        self.assertTrue(w.editor.dirty)
        w.save_action.trigger()
        path.unlink()
        dest = self.root / "survey.trackplan"
        self.pick(w.native_action, dest)
        relocated = self.root / "other-machine" / dest.name
        relocated.parent.mkdir()
        shutil.move(dest, relocated)
        other = self.window("empty-library")
        self.pick(other.open_action, relocated)
        trace = other.canvas.plan.tracing
        self.assertEqual(trace.name, "survey.png")
        self.assertEqual(trace.origin, (.19, -.12))
        self.assertEqual(trace.degrees, 180)
        self.assertAlmostEqual(trace.meters_per_pixel, .003, delta=.00004)
        ax, ay = trace.world_point((100, 0))
        self.assertAlmostEqual(ax, -.11, delta=.004)
        self.assertAlmostEqual(ay, -.12)
        image = QImage.fromData(trace.png)
        self.assertEqual(image.pixelColor(35, 20), source.pixelColor(35, 20))
        self.assertFalse(path.exists())
        self.assertFalse(dest.exists())
        self.assertNotIn(str(self.root), relocated.read_text())
        at = other.canvas.world_to_view().map(QPointF(*trace.world_point((35, 20))))
        grab = other.canvas.grab().toImage()
        pixel = grab.pixelColor((at * grab.devicePixelRatio()).toPoint())
        self.assertGreater(pixel.blue(), pixel.red() + 8)
        self.shot(other, "relocated-tracing.png")
        # A fresh interpreter opens exactly the copied file in a third, empty Qt profile.
        result = subprocess.run([sys.executable, str(Path(__file__).resolve()), str(relocated)],
                                cwd=relocated.parent, env=dict(os.environ, PYTHONPATH=str(FIXTURE.parents[2])),
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout),
                         [trace.name, list(trace.origin), trace.degrees, trace.meters_per_pixel, 160, 80])

    def test_invalid_images_leave_the_current_plan_intact(self):
        fixture = FIXTURE.with_name("benchwork-survey.png")
        image, png = load_image(fixture)
        jpeg = self.root / "converted.jpg"
        self.assertTrue(image.save(str(jpeg)))
        self.assertEqual(load_image(jpeg)[0].size(), image.size())
        trace = annotations.Tracing("survey.png", png, (0, 0), 0, (0, 0), (4, 3), .01)
        record = json.loads(editing.serialize(replace(open_plan(FIXTURE), tracing=trace)))
        for invalid in (dict(png=base64.b64encode(png[:-20]).decode()),
                        dict(png="not base64"), dict(second=[0, 0]), dict(first=[-1, 0]),
                        dict(distance=0), dict(name="/missing/file")):
            with self.subTest(invalid=list(invalid)), self.assertRaises(ImportFailure):
                record["tracing"] = dict(trace.encode(), **invalid)
                parse_plan(json.dumps(record).encode())
        self.w.trace_action.trigger()
        dlg = self.app.activeModalWidget()
        damaged = self.root / "bad.png"
        damaged.write_bytes(b"broken")
        dlg.browse.click()
        self.choose(damaged)
        self.assertFalse(dlg.apply.isEnabled())
        dlg.reject()
        self.assertFalse(self.w.editor.dirty)

    def test_invalid_native_anchors_routes_and_flat_export(self):
        plan = open_plan(FIXTURE)
        editor = editing.Editor(plan)
        editor.set_annotations((annotations.Label((1, 2), "Yard"),),
                               (annotations.Pin("along", BRANCH),))
        with self.assertRaisesRegex(editing.EditFailure, "native"):
            editing.serialize(editor.plan, flat=True)
        record = json.loads(editing.serialize(editor.plan))
        self.assertEqual(record["nativeVersion"], 4)
        for key, invalid in (("labels", [[1, 8, "Yard"]]),
                             ("pins", [["along", [[2, 1, 0], [1, 2, 0]]]]),
                             ("locked", [True]), ("locked", [1, 1]), ("locked", [999])):
            with self.subTest(key=key), self.assertRaises(ImportFailure):
                parse_plan(json.dumps(dict(record, **{key: invalid})).encode())


if __name__ == "__main__":
    app = QApplication([])
    relocated = Path(sys.argv[1])
    window = MainWindow(relocated.parent / "fresh-profile")
    window.show()
    assert QTest.qWaitForWindowExposed(window)
    window.open_file(str(relocated))
    app.processEvents()
    window.canvas.grab()
    trace = window.canvas.plan.tracing
    raster = window.canvas.trace_pixels[1]
    print(json.dumps([trace.name, trace.origin, trace.degrees, trace.meters_per_pixel,
                      raster.width(), raster.height()]))
