"""PIKO catalog checks against the manufacturer's sectional geometry, in millimeters."""
from dataclasses import replace
import math
import unittest

from trackplanner import catalog_db
from trackplanner.catalog import resolve_catalog
from trackplanner.editing import EditFailure, Editor, empty_layout, serialize
from trackplanner.importer import parse_plan

# Dimensions in the PIKO brochure (pp. 4, 8–10, 14) and the 35207 listing.
STRAIGHTS = {35200: 321.54, 35201: 278.46, 35202: 160.77, 35203: 139.23,
             35204: 96.15, 35207: 920, 35208: 600, 35209: 1200, 35281: 321.54}
CURVES = {35211: (600, 30), 35213: (921.54, 30), 35214: (921.54, 7.5),
          35215: (1243.08, 15), 35216: (1243.08, 7.5), 35217: (1564.62, 15), 35218: (1564.62, 7.5)}
TURNOUTS = {35220: (321.54, 600, 30), 35221: (321.54, 600, -30),
            35222: (482.31, 1243.08, 22.5), 35223: (482.31, 1243.08, -22.5),
            35226: (600, 1564.62, 22.5), 35227: (600, 1564.62, -22.5),
            35228: (417.69, 921.54, 22.5), 35229: (417.69, 921.54, -22.5)}


class PikoGeometryTests(unittest.TestCase):
    def assert_point_mm(self, point, x, y):
        self.assertLess(math.dist((1000*point[0], 1000*point[1]), (x, y)), 1e-9)

    def test_sectional_geometry(self):
        """Check every PIKO part's physical ends, orientation and rail spacing in both resources."""
        for disabled in (False, True):
            catalog = resolve_catalog(catalog_db.SOURCE.parent, disabled)
            self.assertEqual(catalog.backend, "file" if disabled else "sqlite")
            tracks = catalog.libraries["g-piko"]
            numbers = STRAIGHTS.keys() | CURVES.keys() | TURNOUTS.keys() | {35224, 35225, 35240}
            self.assertEqual(set(tracks), {f"g-piko.{sku}" for sku in numbers})
            for key, d in tracks.items():
                sku = int(d.number)
                with self.subTest(sku=sku, backend=catalog.backend):
                    self.assertEqual(key, f"g-piko.{sku}")
                    self.assertEqual((d.system.scale, d.system.gauge_m, d.system.rail_count), ("G", .045, 2))
                    for a, b in zip(d.rails[::2], d.rails[1::2], strict=True):
                        for p, q in zip(a, b, strict=True):
                            self.assertAlmostEqual(math.dist(p, q), .045, places=12)
                    if sku in STRAIGHTS:
                        h = STRAIGHTS[sku]/2
                        self.assert_point_mm(d.connectors[0], h, 0)
                        self.assert_point_mm(d.connectors[1], -h, 0)
                        self.assertEqual(d.headings, (0, 180))
                    elif sku in CURVES:
                        radius, angle = CURVES[sku]
                        half = math.radians(angle/2)
                        x, y = radius*(1-math.cos(half)), radius*math.sin(half)
                        self.assert_point_mm(d.connectors[0], x, -y)
                        self.assert_point_mm(d.connectors[1], x, y)
                        self.assertEqual(d.headings, (270+angle/2, 90-angle/2))
                        for p, q in zip(*d.rails, strict=True):
                            center = ((p[0]+q[0])*500, (p[1]+q[1])*500)
                            self.assertAlmostEqual(math.dist(center, (radius, 0)), radius)
                    elif sku in TURNOUTS:
                        length, radius, angle = TURNOUTS[sku]
                        a = math.radians(abs(angle))
                        self.assertEqual(d.headings, (180, 0, angle))
                        self.assert_point_mm(d.connectors[0], -length/2, 0)
                        self.assert_point_mm(d.connectors[1], length/2, 0)
                        self.assert_point_mm(d.connectors[2], radius*math.sin(a)-length/2,
                                             math.copysign(radius*(1-math.cos(a)), angle))
                        self.assertEqual(len(d.beds), 2)
                    elif sku in (35224, 35225):
                        side = 1 if sku == 35224 else -1
                        self.assertEqual(d.headings, (180, side*37.5, side*52.5))
                        for i, bed in enumerate(d.beds):
                            # Check the midpoint between running rail tips on each drawn route.
                            rails = d.rails[i*2:i*2+2]
                            for end, node in ((0, 0), (-1, i+1)):
                                tip = tuple((a+b)/2 for a,b in zip(rails[0][end], rails[1][end]))
                                self.assertLess(math.dist(tip, d.connectors[node]), 1e-12)
                    else:
                        # 35240 has two G320 routes symmetrically bisected by their intersection.
                        self.assertEqual(d.headings, (180, 0, 210, 30))
                        for point, angle in zip(d.connectors, d.headings, strict=True):
                            a = math.radians(angle)
                            self.assert_point_mm(point, 160.77*math.cos(a), 160.77*math.sin(a))
            deck = tracks["g-piko.35281"]
            self.assertEqual(deck.category, "Accessory tracks")
            self.assertAlmostEqual(max(y for _, y in deck.beds[0]) * 2, .155)

    def test_r5_dimensioned_drawings(self):
        """Compare every new route to independent six-decimal-inch XTrackCAD throat coordinates."""
        for sku, expected in {
            35216: [(6.387972, -.418690)],
            35222: [(18.988583, 0), (18.728587, 3.725348)],
            35223: [(18.988583, 0), (18.728587, -3.725348)],
            35224: [(29.792880, 10.113320), (28.783734, 14.194567)],
            35225: [(29.792880, -10.113320), (28.783734, -14.194567)],
        }.items():
            ed = Editor(empty_layout("g-piko"))
            key = f"g-piko.{sku}"
            d = ed.definitions[key]
            origin = complex(*d.connectors[0])
            angle = math.radians(-180-d.headings[0])
            rotation = complex(math.cos(angle), math.sin(angle))
            first = ed.place(key, (.13, -.21), 37)
            for index, (x, y) in enumerate(expected, 1):
                local_inches = (complex(*d.connectors[index])-origin)*rotation/.0254
                self.assertLess(abs(local_inches-complex(x, y)), .000001, key)
                ed.attach("g-lgb.S-41", 1, (first, index))
            self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)

    def test_connections_and_native_exchange(self):
        """Join a turnout, curve and crossing in different poses and reject other interfaces."""
        ed = Editor(empty_layout("g-piko"))
        first = ed.place("g-piko.35229", (.48, -.12), 31)
        curve = ed.attach("g-piko.35214", 1, (first, 2))
        ed.attach("g-piko.35240", 3, (curve, 0))
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
        saved = ed.plan
        for key in ("o-lionel-fastrack.S-254", "n-atlas-c80.S-127", "ho-hornby.S-168"):
            with self.assertRaisesRegex(EditFailure, "compatible"):
                ed.attach(key, 0, (first, 0))
        with self.assertRaisesRegex(EditFailure, "already"):
            ed.attach("g-piko.35281", 1, (first, 2))
        self.assertIs(ed.plan, saved)
        system = ed.definitions["g-piko.35240"].system
        for variant in (dict(connector_profile=None), dict(connector_profile="another joiner"),
                        dict(gauge_m=.032), dict(rail_count=3), dict(scale="1")):
            self.assertFalse(system.compatible(replace(system, **variant)))
