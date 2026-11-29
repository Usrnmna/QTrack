"""Catalog expectations in millimetres, using numbered manufacturer dimensions."""
import math
from pathlib import Path
import unittest

from trackplanner.catalog import active_catalog
from trackplanner.elevation import continuations, directed_paths, route_distances
from trackplanner.importer import open_plan


CURVES = {
    # Centerline radius, sector and existing compatible section.
    "n-atlas-code55.2030": (30.609 * 25.4, 11.25, "2002"),
    "n-atlas-code55.2031": (71 * 25.4, 8.13, "2002"),
    "s-mth-strax.35-1009": (25 * 25.4, 15, "35-1002"),
    "n-tomix-finetrack.1171": (280, 45, "1801"),
    "n-tomix-finetrack.1173": (243, 45, "1801"),
    "n-tomix-finetrack.1174": (354, 45, "1801"),
    "n-peco-setrack.ST-4-1994": (228, 11.25, "ST-1"),
    "n-fleischmann-unballasted.22238": (194.6, 30, "22203"),
}
STRAIGHTS = {
    "n-atlas-truetrack.G2498L": (2 * 25.4, "G2401"),
    "n-atlas-truetrack.G2498R": (2 * 25.4, "G2401"),
    "ho-atlas-code83.70000027": (9 * 25.4, "0520"),
    "ho-atlas-code83.70000029": (9 * 25.4, "0520"),
    "ho-atlas-code100.0880": (9 * 25.4, "0821"),
    "ho-atlas-code100.0882": (9 * 25.4, "0821"),
    "n-tomix-finetrack.1071": (140, "1801"),
    "n-tomix-finetrack.1072": (280, "1801"),
    "n-tomix-finetrack.1075": (99, "1801"),
    "n-tomix-finetrack.1076": (158.5, "1801"),
    "s-american-flyer-fastrack.6-49895": (5 * 25.4, "6-49852"),
    "s-american-flyer-fastrack.6-49085": (10 * 25.4, "6-49852"),
    "o-lionel-fastrack.6-81294": (5 * 25.4, "S-127"),
    "o-lionel-fastrack.6-12060": (5 * 25.4, "S-127"),
    "s-american-flyer-fastrack.6-47986": (4.5 * 25.4, "6-49852"),
    "s-american-flyer-fastrack.6-47987": (1.75 * 25.4, "6-49852"),
    "s-american-flyer-fastrack.6-47988": (1.375 * 25.4, "6-49852"),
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

    def test_saved_atlas_branch(self):
        plan = open_plan(Path(__file__).parent / "fixtures/atlas-no5-reverse-curve.trackplan")
        self.assertEqual([(p.id, p.definition_id) for p in plan.parts], list(enumerate(ATLAS, 1)))
        self.assertEqual([(j.a.part_id, j.a.index, j.b.part_id, j.b.index) for j in plan.joints],
                         [(2, 0, 1, 2), (3, 0, 2, 1)])
        paths = directed_paths(plan)
        legs = [(1, 0, 2)]
        for next_leg in ((2, 0, 1), (3, 0, 1)):
            self.assertEqual(continuations(plan, legs, paths), [next_leg])
            legs.append(next_leg)
        self.assertEqual(continuations(plan, [(1, 0, 1)], paths), [])
        run, direct = route_distances(plan, legs, paths)
        self.assertAlmostEqual(run*1000, BRANCH_MM, delta=1e-6)
        self.assertAlmostEqual(direct*1000, math.hypot(*ATLAS_POINTS_MM[-1]), delta=1e-6)

    def test_fixed_sections(self):
        for article, (radius, sweep, mate) in CURVES.items():
            with self.subTest(article=article):
                half = math.radians(sweep / 2)
                x, y = radius * (1 - math.cos(half)), radius * math.sin(half)
                self.check_section(article, [(x, -y), (x, y)], [270+sweep/2, 90-sweep/2],
                                   radius * math.radians(sweep), mate)
        for article, (length, mate) in STRAIGHTS.items():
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

    def test_fleischmann_independent_diamond_roads(self):
        """Compare the four mating planes with the numbered crossing drawings."""
        for system, sku, axial, diagonal, degrees, mate in (
            ("n-fleischmann-unballasted", "22244", 104.2, 104.2, 30, "22203"),
            ("ho-fleischmann-profi", "6162", 200, 210, 18, "6101"),
            ("ho-fleischmann-profi", "6163", 200, 210, -18, "6101"),
        ):
            with self.subTest(article=sku):
                lib = active_catalog().libraries[system]
                part = lib[f"{system}.{sku}"]
                angle = math.radians(degrees)
                x, y = diagonal / 2 * math.cos(angle), diagonal / 2 * math.sin(angle)
                ends = [(-axial / 2, 0), (axial / 2, 0), (-x, -y), (x, y)]
                for i, (point, heading) in enumerate(zip(ends, (180, 0, 180 + degrees, degrees))):
                    self.assertLess(math.dist(tuple(v * 1000 for v in part.connectors[i]), point), 1e-6)
                    self.assertAlmostEqual(part.headings[i], heading)
                    self.assertTrue(part.mates(i, lib[f"{system}.{mate}"], 0))
                self.assertEqual([(p.start, p.end) for p in part.paths], [(0, 1), (2, 3)])
                for path, length in zip(part.paths, (axial, diagonal), strict=True):
                    self.assertAlmostEqual(path.samples[-1][0] * 1000, length)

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

    def test_number_eight_stock_rail_traces(self):
        """Compare both hands with independently scaled PECO rail faces and mating planes."""
        lib = active_catalog().libraries["ho-peco-code83"]
        for article, side, offset in (("SL-8381", -1, 25.5751), ("SL-8382", 1, 25.5741)):
            with self.subTest(article=article):
                part = lib["ho-peco-code83." + article]
                ends = [(0, 0), (321.3, 0), (321.2931, side * offset)]
                for index, (point, heading) in enumerate(zip(ends, [180, 0, side * 7.17])):
                    self.assertLess(math.dist(tuple(v * 1000 for v in part.connectors[index]), point), .05)
                    self.assertAlmostEqual(part.headings[index], heading, delta=.03)
                    self.assertTrue(part.mates(index, lib["ho-peco-code83.SL-8390"], 0))
                self.assertEqual([(p.start, p.end) for p in part.paths], [(0, 1), (0, 2)])
                through, branch = part.paths
                self.assertAlmostEqual(through.samples[-1][0] * 1000, 321.3, delta=.05)
                self.assertAlmostEqual(branch.samples[-1][0] * 1000, 322.5702, delta=.05)
                for x, y in [(22.4, 0), (75, 1.912), (155, 6.553), (227, 13.716)]:
                    # Compare lateral offsets at fixed forward stations regardless of sampling.
                    for (_, a), (_, b) in zip(branch.samples, branch.samples[1:]):
                        if a[0] <= x / 1000 <= b[0]:
                            t = (x / 1000 - a[0]) / (b[0] - a[0])
                            self.assertAlmostEqual(1000 * (a[1] + t * (b[1] - a[1])), side * y, delta=.05)
                            break
                    else:
                        self.fail(f"Missing forward station {x} mm")

    def test_code55_small_turnout_hands(self):
        """Check measured raster faces, the ten-degree exit tangent and the two legal paths."""
        lib = active_catalog().libraries["n-peco-code55"]
        for article, side in (("SL-E391F", -1), ("SL-E392F", 1)):
            with self.subTest(article=article):
                part = lib["n-peco-code55." + article]
                for i, (x, y, heading) in enumerate(((0, 0, 180), (123, 0, 0),
                                                      (121.86, side * 13.18, side * 10))):
                    self.assertLess(math.dist(tuple(v * 1000 for v in part.connectors[i]), (x, y)), .35)
                    self.assertAlmostEqual(part.headings[i], heading, delta=.6)
                    self.assertTrue(part.mates(i, lib["n-peco-code55.SL-E394F"], 0))
                self.assertEqual([(p.start, p.end) for p in part.paths], [(0, 1), (0, 2)])
                self.assertAlmostEqual(part.paths[1].samples[-1][0] * 1000, 122.87, delta=.35)

    def test_curved_bridge_set_members(self):
        """A four-span bridge is assembled from four individually joinable 15-degree sections."""
        for article, radius in (("20-466", 448), ("20-470", 481)):
            half = math.radians(7.5)
            x, y = radius * (1 - math.cos(half)), radius * math.sin(half)
            self.check_section("n-kato-unitrack." + article, [(x, -y), (x, y)], [277.5, 82.5],
                               radius * math.radians(15), "20-000")

    def test_distinct_rail_interfaces(self):
        """Reject gauge or rail-profile mismatches even when both rail ends are straight."""
        libraries = active_catalog().libraries
        for key, other in (("n-atlas-truetrack.G2498L", "n-atlas-code55.2002"),
                           ("o-lionel-fastrack.6-81294", "s-american-flyer-fastrack.6-49895")):
            with self.subTest(article=key):
                part = libraries[key.split(".")[0]][key]
                other_part = libraries[other.split(".")[0]][other]
                for i in (0, 1):
                    for j in (0, 1):
                        self.assertFalse(part.mates(i, other_part, j))
                        self.assertFalse(other_part.mates(j, part, i))

    def test_adapter_interfaces(self):
        libraries = active_catalog().libraries
        cases = (
            ("n-minitrix-code60.14590", 104.2, "n-minitrix-code60.14507", "n-minitrix.14907"),
            ("ho-piko-a.55208", 61.88, "ho-piko-a.55200", "ho-fleischmann-profi.6101"),
            ("ho-roco-geoline.61120", 100, "ho-roco-geoline.61110", "ho-roco-rocoline.42410"),
        )
        for key, length, first, second in cases:
            with self.subTest(adapter=key):
                part = libraries[key.split(".")[0]][key]
                for point, x in zip(part.connectors, (length/2, -length/2), strict=True):
                    self.assertLess(math.dist((point[0]*1000, point[1]*1000), (x, 0)), 1e-6)
                self.assertEqual(part.headings, (0, 180))
                path, = part.paths
                self.assertEqual((path.start, path.end), (0, 1))
                self.assertAlmostEqual(path.samples[-1][0]*1000, length)
                for compatible, partner in enumerate((first, second)):
                    mate = libraries[partner.split(".")[0]][partner]
                    for i in (0, 1):
                        for j in (0, 1):
                            self.assertEqual(part.mates(i, mate, j), i == compatible)
                            self.assertEqual(mate.mates(j, part, i), i == compatible)
