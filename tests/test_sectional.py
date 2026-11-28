"""Independent dimensional and electrical checks for the cross-manufacturer catalog."""
from dataclasses import replace
import json
import math
import unittest

from trackplanner.catalog import load_catalog
from trackplanner.editing import Editor, EditFailure, empty_layout, serialize
from trackplanner.importer import ImportFailure, parse_plan


class SectionalTests(unittest.TestCase):
    def test_separation(self):
        """Refuse attaching, joining and importing AC/DC across identical FasTrack rail ends."""
        ac, dc = "o-lionel-fastrack.S-254", "o-lionel-fastrack-dc.S-254"
        for first, second in ((ac, dc), (dc, ac)):
            ed = Editor(empty_layout())
            a = ed.place(first, (0, 0))
            b = ed.place(second, (.254, 0))
            before = ed.plan
            self.assertFalse(list(ed.join_targets((a, 0))))
            with self.assertRaisesRegex(EditFailure, "power system"):
                ed.connect((a, 0), (b, 1))
            with self.assertRaisesRegex(EditFailure, "power system"):
                ed.attach(second, 1, (a, 0))
            self.assertIs(ed.plan, before)
            doc = json.loads(serialize(before))
            doc["connections"] = [[a, 0, b, 1]]
            with self.assertRaisesRegex(ImportFailure, "power system"):
                parse_plan(json.dumps(doc).encode())
            system = ed.definitions[first].system
            self.assertFalse(system.compatible(replace(system, rail_count=2)))
            with self.assertRaisesRegex(ValueError, "Unqualified"):
                replace(system, power_system="unspecified")
            ed.attach(first, 1, (a, 0))
            self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)

    def test_o_curve_center_rail(self):
        """Verify model circle and sector from center-rail coordinates, then inspect the inch label."""
        cases = {
            "o-lionel-fastrack": {"O36": (18,{11.25,22.5,45}), "O48": (24,{7.5,15,30}),
                                  "O60": (30,{22.5}), "O72": (36,{11.25,22.5}), "O84": (42,{11.25})},
            "o-mth-realtrax": {"O42": (21,{15,30}), "O54": (27,{15,30}), "O72": (36,{11.25,22.5})},
            "o-mth-scaletrax": {"O54": (27,{22.5}), "O72": (36,{22.5}), "O80": (40,{22.5})},
            "o-lionel-tubular": {"O31": (math.sqrt(2)*10,{45})},
        }
        cases["o-lionel-fastrack-dc"] = cases["o-lionel-fastrack"]
        for library,families in cases.items():
            seen = set()
            for d in load_catalog()[library].values():
                if d.category != "Curves":
                    continue
                radius, sweeps = families[d.family]
                sweep = 2*(d.headings[0]-270)
                self.assertIn(sweep, sweeps)
                seen.add((d.family, sweep))
                self.assertEqual(len(d.rails), 3)
                for p in d.rails[1]:
                    self.assertAlmostEqual(math.dist((radius*.0254,0),p), radius*.0254)
                self.assertIn(d.family + " · center radius", d.dimensions("in"))
            self.assertEqual(seen, {(family,a) for family,(_,angles) in families.items() for a in angles})

    def test_lgb_routes(self):
        """Check all LGB part lengths or arc radii and both independent crossing routes in mm."""
        straight = {10040:41,10050:52,10070:75,10080:82,10150:150,10000:300,10600:600,
                    10610:1200,10007:300,10152:150,10153:150,10560:150}
        curves = {11000:(600,30),11020:(600,15),11040:(600,7.5),11152:(600,15),
                  15000:(780,30),16000:(1195,22.5),18000:(2320,15),18020:(2320,7.5)}
        crossings = {13000:(341,300,30),13200:(375,375,22.5)}
        parts = load_catalog()["g-lgb"]
        self.assertEqual({int(d.number) for d in parts.values()}, straight.keys()|curves.keys()|crossings.keys())
        self.assertTrue({"g-lgb.S-410", "g-lgb.S-520"}.isdisjoint(parts))
        for d in parts.values():
            sku = int(d.number)
            if sku in straight:
                self.assertAlmostEqual(math.dist(*d.connectors)*1000, straight[sku])
            elif sku in curves:
                r, a = curves[sku]
                self.assertAlmostEqual(d.size_m*1000, r)
                self.assertAlmostEqual(math.dist(*d.connectors)*1000, 2*r*math.sin(math.radians(a/2)))
            else:
                a, b, angle = crossings[sku]
                self.assertEqual(d.headings, (180,0,180+angle,angle))
                self.assertAlmostEqual(math.dist(*d.connectors[:2])*1000, a)
                self.assertAlmostEqual(math.dist(*d.connectors[2:])*1000, b)

    def test_pikeplanner_parts(self):
        """Check mirrored crossings, assortment identity and series isolation after a native save."""
        ed = Editor(empty_layout())
        kato = ed.definitions
        for sku, angle in (("20-300", 15), ("20-301", -15)):
            crossing = kato[f"n-kato-unitrack.{sku}"]
            self.assertEqual(crossing.headings, (180, 0, 180 + angle, angle))
            self.assertEqual([(p.start, p.end) for p in crossing.paths], [(0, 1), (2, 3)])
            for path in crossing.paths:
                self.assertAlmostEqual(path.samples[-1][0], .186)

        first = ed.place("n-tomix-finetrack.1099A", (0, 0))
        ed.attach("n-tomix-finetrack.1099B", 1, (first, 0))
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
        for part, length in zip(ed.plan.parts, (.0185, .033), strict=True):
            definition = ed.definitions[part.definition_id]
            self.assertEqual(definition.number, "1099")
            self.assertAlmostEqual(definition.size_m, length)
        with self.assertRaisesRegex(EditFailure, "compatible"):
            ed.attach("n-minitrix.14903", 0, (first, 1))

    def test_manufacturer_drawings(self):
        """Check rail ends against the TOMIX diagrams and two corrected manufacturer dimensions."""
        parts = load_catalog()["n-tomix-finetrack"]
        for article, sign in (("1322", -1), ("1323", 1)):
            crossing = parts[f"n-tomix-finetrack.{article}"]
            self.assertEqual(crossing.headings, (180, 0, 180 + sign * 15, sign * 15))
            self.assertEqual([(path.start, path.end) for path in crossing.paths], [(0, 1), (2, 3)])
            for endpoints, meters in ((crossing.connectors[:2], .140), (crossing.connectors[2:], .145)):
                self.assertAlmostEqual(math.dist(*endpoints), meters)
        for article, sign in (("1231", -1), ("1232", 1)):
            switch = parts[f"n-tomix-finetrack.{article}"]
            self.assertEqual([(path.start, path.end) for path in switch.paths], [(0, 1), (0, 2)])
            throat, through, branch = switch.connectors
            self.assertAlmostEqual(through[0] - throat[0], .070)
            self.assertAlmostEqual(branch[0] - throat[0], .070)
            self.assertAlmostEqual(branch[1] - throat[1], sign * .140 * (1 - math.cos(math.pi / 6)))
        short = load_catalog()["n-bachmann-ez"]["n-bachmann-ez.44899B"]
        self.assertEqual(short.number, "44899")
        self.assertAlmostEqual(math.dist(*short.connectors), 1.125 * .0254)
        curve = load_catalog()["ho-hornby"]["ho-hornby.R628"]
        self.assertAlmostEqual(math.dist(*curve.connectors), 2 * .852 * math.sin(math.radians(11.25 / 2)))
