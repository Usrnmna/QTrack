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
        crossings = {13000:(341,300,30),13100:(150,185,90),13200:(375,375,22.5)}
        # Through length (mm), center radius (mm) and signed sweep (degrees).
        switches = {
            12000:(300,600,-30), 12050:(300,600,-30), 12100:(300,600,30), 12150:(300,600,30),
            16040:(440,1195,-22.5), 16050:(440,1195,-22.5), 16140:(440,1195,22.5), 16150:(440,1195,22.5),
            18050:(600,2320,-15), 18150:(600,2320,15),
        }
        parts = load_catalog()["g-lgb"]
        self.assertEqual({int(d.number) for d in parts.values()},
                         straight.keys()|curves.keys()|crossings.keys()|switches.keys()|{12360})
        self.assertTrue({"g-lgb.S-410", "g-lgb.S-520"}.isdisjoint(parts))
        for d in parts.values():
            sku = int(d.number)
            if sku in straight:
                self.assertAlmostEqual(math.dist(*d.connectors)*1000, straight[sku])
            elif sku in curves:
                r, a = curves[sku]
                self.assertAlmostEqual(d.size_m*1000, r)
                self.assertAlmostEqual(math.dist(*d.connectors)*1000, 2*r*math.sin(math.radians(a/2)))
            elif sku == 12360:
                self.assertEqual(d.headings, (180, 0, -30, 30))
                self.assertAlmostEqual(d.paths[2].samples[-1][0] - d.paths[1].samples[-1][0], .075)
            elif sku in switches:
                throat, through, branch = d.connectors
                length, radius, sweep = switches[sku]
                angle = math.radians(sweep)
                self.assertEqual(d.headings, (180, 0, sweep))
                self.assertAlmostEqual(1000*(through[0]-throat[0]), length)
                self.assertAlmostEqual(1000*(branch[0]-throat[0]), radius*abs(math.sin(angle)))
                self.assertAlmostEqual(1000*branch[1], math.copysign(radius*(1-math.cos(angle)), sweep))
            else:
                a, b, angle = crossings[sku]
                self.assertEqual(d.headings, (180,0,180+angle,angle))
                self.assertAlmostEqual(math.dist(*d.connectors[:2])*1000, a)
                self.assertAlmostEqual(math.dist(*d.connectors[2:])*1000, b)

    def test_turnout_leads_and_routes(self):
        """Compare both hands and all permitted traversals with catalog planning dimensions."""
        definitions = Editor(empty_layout()).definitions
        # Atlas positions use inches. The bare Snap-Switch ends 10° before the
        # roadbed version. Trix includes a straight after its R4 curve.
        cases = [
            ("ho-atlas-code83", "0540", "0541", 38.1, 457.2, 20, 0),
            ("ho-atlas-truetrack", "0478", "0479", 38.1, 457.2, 30, 0),
            ("n-minitrix", "14938", "14939", 0, 362.6, 15, 17.5),
            ("n-kato-unitrack", "20-240", "20-241", 0, 150, 45, 0),
        ]
        for lib, left, right, lead, radius, angle, tail in cases:
            a = math.radians(angle)
            for sku, sign in ((left, 1), (right, -1)):
                d = definitions[f"{lib}.{sku}"]
                throat, _, branch = d.connectors
                self.assertEqual(d.headings, (180, 0, sign*angle))
                self.assertEqual([(p.start, p.end) for p in d.paths], [(0, 1), (0, 2)])
                self.assertAlmostEqual(1000*(branch[0]-throat[0]), lead+radius*math.sin(a)+tail*math.cos(a))
                self.assertAlmostEqual(1000*branch[1], sign*(radius*(1-math.cos(a))+tail*math.sin(a)))
                self.assertAlmostEqual(1000*d.paths[1].samples[-1][0], lead+radius*a+tail)

        for sku, sign in (("55222", 1), ("55223", -1)):
            d = definitions[f"ho-piko-a.{sku}"]
            throat, outer, inner = d.connectors
            self.assertEqual(d.headings, (180, sign*30, sign*30))
            self.assertAlmostEqual(1000*(inner[0]-throat[0]), 210.94)
            self.assertAlmostEqual(1000*(outer[0]-inner[0]), 61.88)
            self.assertAlmostEqual(outer[1], inner[1])
            self.assertAlmostEqual(1000*(d.paths[0].samples[-1][0]-d.paths[1].samples[-1][0]), 61.88)

    def test_peco_number_five_template(self):
        """Check each hand at the tangent transitions, rail ends and independent mid-station traces."""
        for article, side in (("SL-8351", -1), ("SL-8352", 1)):
            turnout = load_catalog()["ho-peco-code83"][f"ho-peco-code83.{article}"]
            self.assertEqual([(p.start, p.end) for p in turnout.paths], [(0, 1), (0, 2)])
            self.assertEqual(turnout.connectors[:2], ((0, 0), (.2098, 0)))
            x, y = turnout.connectors[2]
            self.assertAlmostEqual(x * 1000, 210.062, delta=.005)
            self.assertAlmostEqual(y * 1000, side * 25.449, delta=.005)
            self.assertAlmostEqual(turnout.headings[2], side * 11.47, delta=.01)
            samples = turnout.paths[1].samples
            self.assertEqual(samples[1], (.020, (.020, 0)))
            self.assertEqual(samples[-1][1], turnout.connectors[2])
            self.assertAlmostEqual((samples[-1][0] - samples[-2][0]) * 1000, 58.22, delta=.01)
            for forward, offset in ((.055, 1.70), (.075, 3.24), (.125, 9.03), (.185, 20.38)):
                for (_, (ax, ay)), (_, (bx, by)) in zip(samples, samples[1:]):
                    if ax <= forward <= bx:
                        lateral = ay + (by-ay) * (forward-ax) / (bx-ax)
                        self.assertAlmostEqual(1000*lateral, side*offset, delta=.15)
                        break
                else:
                    self.fail(f"No traced segment at {forward} m")

    def test_lead_review_rail_ends(self):
        """Compare native connector displacements with independently checked nominal planning exits."""
        cases = [
            ("g-lgb", "16140", "16040", 440, 457.31, 90.96),
            ("g-lgb", "16150", "16050", 440, 457.31, 90.96),
            ("g-lgb", "18150", "18050", 600, 600.46, 79.05),
            ("ho-atlas-code83", "0544", "0545", 266.7, 265.94, 42.54),
            ("ho-atlas-truetrack", "0482", "0483", 266.7, 331.50, 74.87),
            ("o-lionel-fastrack", "6-81951", "6-81950", 333.375, 321.60, 58.00),
            ("o-lionel-fastrack", "6-81953", "6-81952", 361.95, 349.93, 69.60),
            ("o-mth-realtrax", "40-1005", "40-1004", 254, 258.09, 106.91),
            ("s-american-flyer-fastrack", "6-49883", "6-49884", 381, 342.90, 91.88),
            ("ho-hornby", "R8077", "R8078", 245, 244.80, 32.79),
            ("ho-kato-unitrack", "2-862", "2-863", 343, 341.43, 46.83),
            ("n-fleischmann-unballasted", "22261", "22263", 112.6, 110.41, 16.79),
            ("n-fleischmann-unballasted", "22265", "22267", 112.6, 110.41, 16.79),
        ]
        for library, left, right, length, forward, lateral in cases:
            for sku, sign in ((left, 1), (right, -1)):
                with self.subTest(sku=sku):
                    definition = load_catalog()[library][f"{library}.{sku}"]
                    throat, through, branch = definition.connectors
                    self.assertEqual([(p.start, p.end) for p in definition.paths], [(0, 1), (0, 2)])
                    self.assertAlmostEqual(1000*(through[0]-throat[0]), length)
                    self.assertAlmostEqual(1000*(branch[0]-throat[0]), forward, delta=.02)
                    self.assertAlmostEqual(1000*(branch[1]-throat[1]), sign*lateral, delta=.02)

    def test_tomix_staggered_yard(self):
        """Check the two blade orders and reproduce the manufacturer's C541 countercurve arrangement."""
        for article, first_hand in (("1261", -1), ("1262", 1)):
            editor = Editor(empty_layout())
            turnout_id = editor.place(f"n-tomix-finetrack.{article}", (0, 0))
            turnout = editor.part(turnout_id)
            self.assertEqual([p.end for p in turnout.paths if p.start == 0], [1, 2, 3])
            self.assertEqual(len(turnout.paths), 3)
            self.assertEqual(turnout.connectors[1], (.140, 0))
            later = turnout.paths[2]
            self.assertAlmostEqual(later.samples[1][0], .03436)
            self.assertAlmostEqual(later.samples[-1][0], .03436*2 + .280*math.pi/12)
            for port, side in ((2, first_hand), (3, -first_hand)):
                self.assertAlmostEqual(turnout.headings[port] % 360, (side * 15) % 360)
                x, y = turnout.connectors[port]
                self.assertAlmostEqual(x * 1000, 140.02, delta=.01)
                self.assertAlmostEqual(y * 1000, side * 18.43, delta=.01)
                entry = 0 if side > 0 else 1
                counter_id = editor.attach("n-tomix-finetrack.1853", entry, (turnout_id, port))
                counter = editor.part(counter_id)
                x, y = counter.connectors[1-entry]
                self.assertAlmostEqual(x * 1000, 280, delta=.15)
                self.assertAlmostEqual(y * 1000, side * 37, delta=.15)
                self.assertAlmostEqual(counter.headings[1-entry] % 360, 0)

    def test_wye_three_way_and_double_slip(self):
        """Verify turnout exit order, distinct route lengths and paired slip connections."""
        defs = Editor(empty_layout()).definitions
        wye = defs["n-tomix-finetrack.1240"]
        self.assertEqual(wye.headings, (180, 15, -15))
        self.assertAlmostEqual(wye.connectors[1][0]*1000, 72.5, delta=.05)
        self.assertAlmostEqual(wye.connectors[1][1], -wye.connectors[2][1])
        three_way = defs["ho-fleischmann-profi.6157"]
        self.assertEqual(three_way.headings, (180, 0, 18, -18))
        self.assertEqual([(p.start, p.end) for p in three_way.paths], [(0, 1), (0, 2), (0, 3)])
        self.assertAlmostEqual(three_way.paths[0].samples[-1][0], .200)
        for path in three_way.paths[1:]:
            self.assertAlmostEqual(path.samples[-1][0], .647*math.pi/10)

        slip = defs["ho-piko-a.55224"]
        self.assertEqual([(p.start, p.end) for p in slip.paths], [(0, 1), (2, 3), (0, 3), (2, 1)])
        for path in slip.paths:
            self.assertLess(math.dist(path.samples[0][1], slip.connectors[path.start]), 1e-12)
            self.assertLess(math.dist(path.samples[-1][1], slip.connectors[path.end]), 1e-12)
        for path in slip.paths[:2]:
            self.assertAlmostEqual(path.samples[-1][0], .23907)
        for path in slip.paths[2:]:
            self.assertAlmostEqual(path.samples[-1][0], .90797*math.pi/12, delta=.000004)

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
