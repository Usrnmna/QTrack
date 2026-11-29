"""Catalog expectations in millimetres, using numbered manufacturer dimensions."""
import math
import unittest

from trackplanner.catalog import active_catalog


CURVES = {
    # Centerline radius, sector and existing compatible section.
    "n-atlas-code55.2030": (30.609 * 25.4, 11.25, "2002"),
    "n-atlas-code55.2031": (71 * 25.4, 8.13, "2002"),
    "n-fleischmann-unballasted.22238": (194.6, 30, "22203"),
}
BRIDGES = {
    "n-atlas-code55.2070": (10 * 25.4, "2002"),
    "n-atlas-code55.2080": (6 * 25.4, "2002"),
    "n-atlas-c80.2570": (10 * 25.4, "S-127"),
    "ho-atlas-code83.0592": (9 * 25.4, "0520"),
    "ho-atlas-code83.0593": (18 * 25.4, "0520"),
    "ho-atlas-code100.0885": (9 * 25.4, "0821"),
    "ho-atlas-code100.0888": (18 * 25.4, "0821"),
}
ATLAS = ["n-atlas-code55." + sku for sku in ("2050", "2030", "2002")]
# Through-axis coordinates. First joint at the measured 2050 branch exit.
# Integrate a clockwise 11.25° circle from the final traced turnout tangent,
# then project the 152.4 mm straight along the resulting heading.
ATLAS_POINTS_MM = [(152.4, 15.88), (304.032501, 31.260002), (456.431856, 31.703331)]
BRANCH_MM = 458.830110
EXIT_DEG = 0.166672481


class CatalogQualification(unittest.TestCase):
    def check_section(self, article, ends, headings, length, partner):
        """Compare both physical ends and the reversible through route at catalog precision."""
        system = article.split(".")[0]
        library = active_catalog().libraries[system]
        part, mate = library[article], library[system + "." + partner]
        self.assertEqual(len(part.connectors), len(ends))
        for index, (expected, heading) in enumerate(zip(ends, headings, strict=True)):
            self.assertLess(math.dist(tuple(1000 * v for v in part.connectors[index]), expected), 1e-6)
            self.assertAlmostEqual(math.remainder(part.headings[index] - heading, 360), 0, delta=1e-9)
            for other in (0, 1):
                self.assertTrue(part.mates(index, mate, other) and mate.mates(other, part, index))
        path, = part.paths
        self.assertEqual((path.start, path.end), (0, 1))
        self.assertAlmostEqual(path.samples[-1][0] * 1000, length, delta=1e-6)

    def test_fixed_sections(self):
        for article, (radius, sweep, mate) in CURVES.items():
            with self.subTest(article=article):
                half = math.radians(sweep / 2)
                x, y = radius * (1 - math.cos(half)), radius * math.sin(half)
                self.check_section(article, [(x, -y), (x, y)], [270+sweep/2, 90-sweep/2],
                                   radius * math.radians(sweep), mate)
        for article, (length, mate) in BRIDGES.items():
            with self.subTest(article=article):
                self.check_section(article, [(length/2, 0), (-length/2, 0)], [0, 180], length, mate)

    def test_number_six_diamond(self):
        library = active_catalog().libraries["ho-peco-code83"]
        part = library["ho-peco-code83.SL-8364"]
        partner = library["ho-peco-code83.SL-8390"]
        # The scale and four rail caps on the Insulfrog sheet give 305.62 mm
        # along each diagonal and 9.487 degrees between their centerlines.
        angle = math.radians(9.487)
        span = 305.62 / 2
        expected = [(-span, 0), (span, 0),
                    (-span*math.cos(angle), -span*math.sin(angle)),
                    (span*math.cos(angle), span*math.sin(angle))]
        for i, (point, heading) in enumerate(zip(expected, [180, 0, 189.487, 9.487])):
            self.assertLess(math.dist(tuple(v*1000 for v in part.connectors[i]), point), .05)
            self.assertAlmostEqual(part.headings[i], heading, delta=.02)
            self.assertTrue(part.mates(i, partner, 0))
        self.assertEqual([(p.start, p.end) for p in part.paths], [(0, 1), (2, 3)])
        for path in part.paths:
            self.assertAlmostEqual(path.samples[-1][0]*1000, 305.62, delta=.05)

    def test_number_six_turnout_hands(self):
        library = active_catalog().libraries["ho-peco-code83"]
        for article, side in (("SL-8361", -1), ("SL-8362", 1)):
            with self.subTest(article=article):
                part = library["ho-peco-code83." + article]
                for i, (x, y, heading) in enumerate([(0, 0, 180), (233.5, 0, 0),
                                                      (233.32, side * 25.41, side * 9.6)]):
                    self.assertLess(math.dist(tuple(v*1000 for v in part.connectors[i]), (x, y)), .05)
                    self.assertAlmostEqual(part.headings[i], heading, delta=.1)
                    self.assertTrue(part.mates(i, library["ho-peco-code83.SL-8390"], 0))
                self.assertEqual([(p.start, p.end) for p in part.paths], [(0, 1), (0, 2)])
                for path, length in zip(part.paths, (233.5, 235.03), strict=True):
                    self.assertAlmostEqual(path.samples[-1][0]*1000, length, delta=.05)

    def test_minitrix_transition(self):
        libraries = active_catalog().libraries
        modern = libraries["n-minitrix-code60"]
        part = modern["n-minitrix-code60.14590"]
        self.assertEqual(part.connectors, ((.0521, 0), (-.0521, 0)))
        self.assertEqual(part.headings, (0, 180))
        path, = part.paths
        self.assertEqual((path.start, path.end), (0, 1))
        self.assertAlmostEqual(path.samples[-1][0], .1042)
        for system, sku, compatible in (("n-minitrix-code60", "14507", 0), ("n-minitrix", "14907", 1)):
            mate = libraries[system][system + "." + sku]
            for i in (0, 1):
                for j in (0, 1):
                    self.assertEqual(part.mates(i, mate, j), i == compatible)
                    self.assertEqual(mate.mates(j, part, i), i == compatible)
