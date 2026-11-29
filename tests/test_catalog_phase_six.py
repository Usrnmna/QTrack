"""Manufacturer-based connector, route and cross-catalog save fixtures."""
import math
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from trackplanner.catalog import active_catalog
from trackplanner.editing import Editor, empty_layout
from trackplanner.library import PlanLibrary


# Atlas Code 215 full-circle chart, published fractional pieces and center-rail diameters.
# Values are inches across the centerline and the number of these sections per circle.
CURVES = {
    "6043": (27, 8), "6044": (27, 16), "6066": (36, 12), "6068": (36, 48),
    "6045": (45, 12), "6046": (45, 48), "6060": (54, 16), "6061": (54, 32),
    "6064": (63, 16), "6062": (72, 16), "6063": (72, 32), "6011": (81, 16),
    "6012": (81, 48), "6013": (90, 16), "6014": (99, 16), "6016": (108, 16),
}
# Distances in mm from the intersection to each end, in native connector order.
CROSSINGS = {
    "ho-hornby.R614": (22.5, 84, 84, 90.5, 90.5),
    "ho-hornby.R615": (-22.5, 84, 84, 90.5, 90.5),
    "g-lgb.13100": (90, 75, 75, 82.5, 102.5),
    "ho-atlas-code100.0174": (45, 38.1, 38.1, 38.1, 38.1),
    "ho-atlas-truetrack.0476": (90, 25.4, 25.4, 25.4, 25.4),
    "o-atlas-3rail.6081": (45, 104.75, 104.75, 104.75, 104.75),
}


class QualificationTests(unittest.TestCase):
    def check_geometry(self, definition, ends, headings, routes):
        """Compare measured coordinates (mm), outward headings and ordered paths."""
        for actual, expected in zip(definition.connectors, ends, strict=True):
            self.assertLess(math.dist(tuple(x * 1000 for x in actual), expected), 1e-6)
        for actual, expected in zip(definition.headings, headings, strict=True):
            self.assertAlmostEqual(math.remainder(actual - expected, 360), 0)
        for path, (start, end, length) in zip(definition.paths, routes, strict=True):
            self.assertEqual((path.start, path.end), (start, end))
            self.assertLess(math.dist(path.samples[0][1], definition.connectors[start]), 1e-12)
            self.assertLess(math.dist(path.samples[-1][1], definition.connectors[end]), 1e-12)
            self.assertAlmostEqual(path.samples[-1][0] * 1000, length, places=6)

    def test_numbered_crossings(self):
        for key, (angle, before, after, other_before, other_after) in CROSSINGS.items():
            with self.subTest(article=key):
                d = active_catalog().libraries[key.split(".")[0]][key]
                cosine, sine = math.cos(math.radians(angle)), math.sin(math.radians(angle))
                self.check_geometry(d, [(-before, 0), (after, 0),
                                    (-other_before*cosine, -other_before*sine),
                                    (other_after*cosine, other_after*sine)],
                                    [180, 0, 180+angle, angle],
                                    [(0, 1, before+after), (2, 3, other_before+other_after)])

    def test_atlas_curves(self):
        for sku, (diameter, count) in CURVES.items():
            with self.subTest(article=sku):
                d = active_catalog().libraries["o-atlas-3rail"]["o-atlas-3rail." + sku]
                r, half_angle = diameter * 12.7, math.pi / count
                x, y = r*(1-math.cos(half_angle)), r*math.sin(half_angle)
                self.check_geometry(d, [(x, -y), (x, y)], [270+180/count, 90-180/count],
                                    [(0, 1, 2*r*half_angle)])
                self.assertEqual(len(d.rails), 3)
                self.assertEqual(d.number, sku)

    def test_staggered_turnout(self):
        # LGB 00559 p. 50. 75 mm stagger from first switch to second.
        d = active_catalog().libraries["g-lgb"]["g-lgb.12360"]
        y = 600 * (1 - math.cos(math.pi / 6))
        arc = 100 * math.pi
        self.check_geometry(d, [(0, 0), (375, 0), (300, -y), (375, y)],
                            [180, 0, -30, 30], [(0, 1, 375), (0, 2, arc), (0, 3, 75 + arc)])

    def test_atlas_wye(self):
        d = active_catalog().libraries["o-atlas-3rail"]["o-atlas-3rail.6074"]
        length = 38.1 + 1177 * math.pi / 16 + 63.5
        self.check_geometry(d, [(0, 0), (330.001174319, 35.003960413),
                                (330.001174319, -35.003960413)],
                            [180, 11.25, -11.25], [(0, 1, length), (0, 2, length)])

    def test_peco_template(self):
        """Compare the traced route with independent landmarks on the numbered 137 mm template."""
        for sku, sign in (("SL-E395F", -1), ("SL-E396F", 1)):
            with self.subTest(article=sku):
                d = active_catalog().libraries["n-peco-code55"]["n-peco-code55." + sku]
                self.assertEqual(d.connectors[:2], ((0, 0), (.137, 0)))
                self.assertEqual(d.headings[:2], (180, 0))
                self.assertLess(math.dist(d.connectors[2], (.13615, sign * .01335)), .00015)
                self.assertAlmostEqual(d.headings[2], sign * 10, delta=.3)
                self.assertEqual([(p.start, p.end) for p in d.paths], [(0, 1), (0, 2)])
                self.assertAlmostEqual(d.paths[0].samples[-1][0], .137)
                points = [p for station, p in d.paths[1].samples]
                for x, measured_y in ((.045, .000636), (.075, .00338), (.105, .007901)):
                    a, b = next((a, b) for a, b in zip(points, points[1:]) if a[0] <= x <= b[0])
                    y = a[1] + (x - a[0]) * (b[1] - a[1]) / (b[0] - a[0])
                    self.assertAlmostEqual(y, sign * measured_y, delta=.00016)

    def test_new_joined_parts_reopen_both_directions(self):
        """Save one joint on every physical connector, then reopen the same library entry."""
        straights = {"g-lgb": "S-150", "ho-hornby": "S-168", "o-atlas-3rail": "6050",
                     "n-peco-code55": "SL-E394F", "ho-atlas-code100": "0821", "ho-atlas-truetrack": "0450"}
        keys = [*CROSSINGS, "o-atlas-3rail.6074", "g-lgb.12360", "n-peco-code55.SL-E395F", "n-peco-code55.SL-E396F", *["o-atlas-3rail." + sku for sku in CURVES]]
        with tempfile.TemporaryDirectory() as folder:
            library = PlanLibrary(Path(folder))
            for source, other in (("sqlite", "file"), ("file", "sqlite")):
                for key in keys:
                    with self.subTest(article=key, source=source):
                        with patch.dict(os.environ, TRACKPLANNER_CATALOG=source):
                            self.assertEqual(active_catalog().backend, source)
                            system = key.split(".")[0]
                            editor = Editor(empty_layout(system))
                            part = editor.place(key, (0.8, 0.6), 27)
                            ends = len(editor.definitions[key].connectors)
                            for index in range(ends):
                                editor.attach(system + "." + straights[system], 0, (part, index))
                            self.assertEqual(len(editor.plan.joints), ends)
                            entry = library.save(None, key, editor.plan, None)
                        with patch.dict(os.environ, TRACKPLANNER_CATALOG=other):
                            self.assertEqual(active_catalog().backend, other)
                            self.assertEqual(PlanLibrary(Path(folder)).reopen(entry.id)[1], editor.plan)
