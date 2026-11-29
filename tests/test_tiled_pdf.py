"""Full-size A4 template acceptance against surveyed model coordinates and Poppler output."""
from dataclasses import replace
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPointF
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QFileDialog

from trackplanner.desktop import MainWindow
from trackplanner.importer import parse_plan
from trackplanner.tiled_pdf import write_tiled_pdf

FIXTURE = Path(__file__).with_name("fixtures") / "transition-template.trackplan"
POPPLER = all(shutil.which(name) for name in ("pdftotext", "pdftoppm", "pdfinfo"))


def render_pages(pdf, root):
    """Rasterize each PDF page independently at ten samples per physical millimetre."""
    subprocess.run(["pdftoppm", "-r", "254", "-png", str(pdf), str(root / "page")],
                   check=True, capture_output=True)
    return [QImage(str(path)) for path in sorted(root.glob("page-*.png"))]


class TiledPdfTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / "template.pdf"
        self.plan = parse_plan(FIXTURE.read_bytes())

    @unittest.skipUnless(POPPLER, "Independent PDF measurements require Poppler utilities")
    def test_a4_order_calibration_and_two_page_seam(self):
        # Independent construction: board 350 x 240, 5 mm clear at its top and left.
        # Paper origin of model x=0, y=240 mm is (20, 22) on the first sheet.
        # Adjoining sheet shifts x by 180 mm; centres of crosshairs coincide at x=175.
        self.assertEqual(write_tiled_pdf(self.plan, self.path), 2)
        info = subprocess.check_output(["pdfinfo", "-box", str(self.path)], text=True)
        width, height = map(float, re.search(r"Page size:\s+([\d.]+) x ([\d.]+) pts", info).groups())
        self.assertAlmostEqual(width * 25.4 / 72, 210, delta=.15)
        self.assertAlmostEqual(height * 25.4 / 72, 297, delta=.15)
        pages = subprocess.check_output(["pdftotext", "-layout", str(self.path), "-"], text=True).split("\f")
        self.assertIn("Row 1 of 1", pages[0])
        for index in (0, 1):
            self.assertIn(f"Column {index + 1} of 2", pages[index])
            self.assertIn(f"Tile {index + 1} of 2", pages[index])
            self.assertIn("100 mm", pages[index])
        left, right = render_pages(self.path, self.root)
        # Calibration ticks stand at paper x=15 and 115, y=287. Count pixel centres.
        def tick_center(image, around, y):
            xs = [x for x in range(around - 6, around + 7) if image.pixelColor(x, y).value() < 170]
            self.assertTrue(xs)
            return (min(xs) + max(xs)) / 2

        for image in (left, right):
            span_mm = (tick_center(image, 1150, 2860) - tick_center(image, 150, 2860)) / 10
            self.assertAlmostEqual(span_mm, 100, delta=.1)

        # Known 100 mm opening crosses the join at its midpoint. Measure its two verticals.
        first_edge = tick_center(left, 1450, 1970)
        second_edge = tick_center(right, 650, 1970)
        self.assertAlmostEqual((1800 + second_edge - first_edge) / 10, 100, delta=.1)
        # Scan across the duplicated overlap at both physical rails, opening edges
        # and board outline. Neighbouring sheets must contain identical ink stations.
        for y in (220, 1275, 1365, 1820, 2120, 2620):
            with self.subTest(row=y):
                for dx in (-25, 0, 25):
                    patch1 = [left.pixelColor(1950 + dx, y + dy).value() for dy in range(-4, 5)]
                    patch2 = [right.pixelColor(150 + dx, y + dy).value() for dy in range(-4, 5)]
                    self.assertLess(min(patch1), 175)
                    self.assertLessEqual(max(abs(a - b) for a, b in zip(patch1, patch2)), 6)

    def test_cancel_and_failure_after_first_page_preserve_destination(self):
        self.path.write_bytes(b"previous PDF")
        calls = []
        def stop(count, total):
            calls.append((count, total))
            return count == 1
        self.assertEqual(write_tiled_pdf(self.plan, self.path, cancel=stop), 0)
        self.assertIn((1, 2), calls)
        self.assertEqual(self.path.read_bytes(), b"previous PDF")
        with patch("trackplanner.tiled_pdf.QPdfWriter.newPage", return_value=False):
            with self.assertRaises(OSError):
                write_tiled_pdf(self.plan, self.path)
        self.assertEqual(self.path.read_bytes(), b"previous PDF")

    @unittest.skipUnless(POPPLER, "Independent page order checks require Poppler utilities")
    def test_second_row_follows_first_and_outlying_track_is_included(self):
        # Lower the board's south edge by 100 mm, then narrow its east edge to
        # x=140 mm. The track beyond x=175 independently requires column two.
        plan = replace(self.plan, boundary=((0, -.10), (.14, -.10), (.14, .24), (0, .24)),
                       openings=())
        self.assertEqual(write_tiled_pdf(plan, self.path), 4)
        text = subprocess.check_output(["pdftotext", "-layout", str(self.path), "-"], text=True)
        for page, (row, column) in zip(text.split("\f")[:4], ((1, 1), (1, 2), (2, 1), (2, 2)),
                                       strict=True):
            self.assertIn(f"Row {row} of 2", page)
            self.assertIn(f"Column {column} of 2", page)

    @unittest.skipUnless(POPPLER, "Independent PDF comparison requires Poppler utilities")
    def test_desktop_export_model_is_independent_of_camera_units_and_history(self):
        window = MainWindow(self.root)
        self.addCleanup(window.deleteLater)
        self.addCleanup(window.hide)
        window.show()
        window.open_file(str(FIXTURE))
        template = window.inspection.pdf_action
        self.assertTrue(template.isEnabled())
        window.copy_action.trigger()
        window.command(window.editor.place, "n-atlas-c80.S-127", (.15, .21))
        window.undo_action.trigger()
        before = (window.editor.plan, window.editor.dirty, window.editor.can_undo,
                  window.editor.can_redo)
        self.path.write_bytes(b"existing")
        template.trigger()
        picker = window.findChild(QFileDialog, "tiledPdfDestination")
        picker.selectFile(str(self.path))
        picker.reject()
        self.assertEqual(self.path.read_bytes(), b"existing")
        template.trigger()
        picker = next(d for d in window.findChildren(QFileDialog, "tiledPdfDestination") if d.isVisible())
        original = FIXTURE.read_bytes()
        picker.fileSelected.emit(str(FIXTURE))
        self.assertIn("original source", window.statusBar().currentMessage())
        self.assertEqual(FIXTURE.read_bytes(), original)
        picker.reject()
        def camera():
            canvas = window.canvas
            center = QPointF(canvas.width() / 2, canvas.height() / 2)
            return canvas.scale, canvas.world_to_view().inverted()[0].map(center)

        images = []
        for i, unit in enumerate(("mm", "in")):
            window.units.setCurrentIndex(window.units.findData(unit))
            self.app.processEvents()
            window.canvas.zoom(2, QPointF(40, 70))
            window.canvas.offset += QPointF(200, 180)
            pose = camera()
            template.trigger()
            picker = next(d for d in window.findChildren(QFileDialog, "tiledPdfDestination") if d.isVisible())
            pdf = self.root / f"view-{i}.pdf"
            picker.selectFile(str(pdf))
            picker.accept()
            self.app.processEvents()
            images.append(render_pages(pdf, self.root))
            self.assertEqual(pose, camera())
            self.assertIs(window.editor.plan, before[0])
            self.assertEqual((window.editor.dirty, window.editor.can_undo, window.editor.can_redo), before[1:])
        self.assertEqual(images[0], images[1])
