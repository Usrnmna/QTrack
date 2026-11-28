"""Check rail-path stationing, physical constraints, structural geometry and native persistence."""

import json
from dataclasses import replace
from math import pi
from pathlib import Path
import tempfile
import unittest

from trackplanner import elevation as el
from trackplanner.editing import Editor, EditFailure, empty_layout, serialize
from trackplanner.importer import ImportFailure, parse_plan
from trackplanner.library import PlanLibrary


class ElevationTests(unittest.TestCase):
    def setUp(self):
        self.ed = Editor(empty_layout("g-piko"))
        self.ed.place("g-piko.35209", (0, 0))
        self.ed.attach("g-piko.35208", 1, (1, 0))
        self.ed.place("g-piko.35209", (0.9, 0), 90)
        self.up = el.Profile("Approach", ((1, 1, 0), (2, 1, 0)), 0.084, 0.12)
        self.low = el.Profile("Lower", ((3, 0, 1),), 0.01, 0.01)
        self.bridge = el.Structure("Bridge", 1.2, 0.6, 0.1, bed=0.005, thickness=0.015, envelope=0.09)

    def test_run_direction_curved_branch_and_nodes(self):
        """Multi-section and curved routes use arc length; reversing the direction reverses grade."""
        self.assertAlmostEqual(self.up.grade(1.8), 2)
        rev = replace(self.up, start_z=0.12, end_z=0.084, legs=((2, 0, 1), (1, 0, 1)))
        self.ed.set_profiles([rev])
        self.assertAlmostEqual(rev.grade(1.8), -2)
        self.ed.place("g-piko.35224", (0, 2))
        paths = el.directed_paths(self.ed.plan)
        self.assertAlmostEqual(paths[4, 0, 1][-1][0], 1.24308 * 37.5 * pi / 180)
        self.assertAlmostEqual(paths[4, 0, 2][-1][0], 0.92154 * 52.5 * pi / 180)
        self.assertNotIn((4, 1, 2), paths)
        self.assertEqual(el.continuations(self.ed.plan, [(1, 1, 0)], paths), [(2, 1, 0)])
        with self.assertRaises(EditFailure):
            self.ed.disconnect((1, 0))
        self.assertEqual(self.ed.plan.profiles, (rev,))

    def test_crossing_clearance_and_support_limits(self):
        """A rotated lower route has independent height; detect nominal margin and missing inputs."""
        pier = el.Structure("Pier", 1.5, base=0.01, maximum=0.075)
        high = replace(self.up, structures=(self.bridge, pier))
        self.ed.set_profiles([high, self.low])
        paths = el.directed_paths(self.ed.plan)
        ((s, leg, z, gap),) = el.crossings(self.ed.plan, high, self.bridge, paths)
        self.assertEqual(leg, (3, 0, 1))
        self.assertAlmostEqual(s, 1.5)
        self.assertAlmostEqual(z, 0.01)
        self.assertAlmostEqual(gap, 0.084)
        height, ok = el.support_height(high, 1.8, pier)
        self.assertAlmostEqual(height, 0.084)
        self.assertFalse(ok)
        self.assertTrue(el.support_height(high, 1.8, replace(pier, maximum=0.085))[1])
        self.assertIsNone(
            el.crossings(self.ed.plan, high, replace(self.bridge, thickness=None), paths)[0][-1]
        )
        self.ed.set_profiles([high])
        self.assertIsNone(el.crossings(self.ed.plan, high, self.bridge, paths)[0][-1])
        self.assertEqual(len(self.ed.plan.joints), 1)

    def test_library_native_and_flat_exchange(self):
        """Both elevations and structure options persist atomically; explicit 2D export strips them."""
        self.ed.set_profiles([replace(self.up, structures=(self.bridge,)), self.low])
        plan = self.ed.plan
        with tempfile.TemporaryDirectory() as temp:
            lib = PlanLibrary(Path(temp))
            entry = lib.save(None, "Bridge", plan, None)
            self.assertEqual(PlanLibrary(Path(temp)).reopen(entry.id)[1], plan)
        self.assertEqual(parse_plan(serialize(plan, flat=True)), replace(plan, profiles=()))
        raw = json.loads(serialize(plan))
        raw["profiles"][0]["legs"] = [[1, 1, 99]]
        with self.assertRaisesRegex(ImportFailure, "rail route"):
            parse_plan(json.dumps(raw).encode())
        raw["profiles"] = "invalid"
        with self.assertRaises(ImportFailure):
            parse_plan(json.dumps(raw).encode())

    def test_closed_loop_and_branch_agreement(self):
        """A level circle closes; imposing a net climb on its identical endpoints is impossible."""
        ed = Editor(empty_layout("g-piko"))
        ed.place("g-piko.35211", (0, 0))
        for i in range(1, 12):
            ed.attach("g-piko.35211", 0, (i, 1))
        ed.connect((1, 0), (12, 1))
        loop = el.Profile("Loop", tuple((i, 0, 1) for i in range(1, 13)), 0.025, 0.025)
        ed.set_profiles([loop])
        with self.assertRaisesRegex(EditFailure, "Conflicting railhead"):
            ed.set_profiles([replace(loop, end_z=0.04)])
        self.assertEqual(ed.plan.profiles, (loop,))
        ed.place("g-piko.35240", (0, 2))
        with self.assertRaisesRegex(EditFailure, "diamond"):
            ed.set_profiles(
                [el.Profile("A", ((13, 0, 1),), 1, 1), el.Profile("B", ((13, 2, 3),), 0, 0)]
            )

    def test_structure_validation_and_lateral_outline(self):
        """A station platform has a lateral footprint and integral rails keep actual track ends."""
        platform = el.Structure(
            "Station platform", 0.2, 0.3, 0.08, offset=0.10, base=0.05, thickness=0.01
        )
        self.ed.set_profiles([replace(self.up, structures=(platform,))])
        line = el.stations(self.up.legs, el.directed_paths(self.ed.plan))
        self.assertAlmostEqual(min(y for _, y in el.footprint(line, platform)), 0.06)
        before = self.ed.plan
        for invalid in (
            replace(platform, span=3),
            replace(self.bridge, kind="Bridge with rail", station=0.3),
            replace(platform, width=-1),
        ):
            with self.assertRaises(EditFailure):
                self.ed.set_profiles([replace(self.up, structures=(invalid,))])
        self.assertIs(before, self.ed.plan)
        self.ed.undo()
        self.assertFalse(self.ed.plan.profiles)
        self.ed.redo()
        self.assertIs(before, self.ed.plan)

    def test_level_passing_loop(self):
        """Close a real sectional passing siding; both traversals share the two turnout throats."""
        ed = Editor(empty_layout("g-piko"))
        ed.place("g-piko.35220", (0.16077, 0))
        ed.attach("g-piko.35201", 1, (1, 1))
        ed.attach("g-piko.35208", 1, (2, 0))
        ed.attach("g-piko.35201", 1, (3, 0))
        ed.attach("g-piko.35221", 1, (4, 0))
        ed.attach("g-piko.35211", 0, (1, 2))
        ed.attach("g-piko.35208", 1, (6, 1))
        ed.attach("g-piko.35211", 1, (5, 2))
        ed.connect((7, 0), (8, 0))
        main = el.Profile("Main", ((1, 0, 1), (2, 1, 0), (3, 1, 0), (4, 1, 0), (5, 1, 0)), 0.04, 0.04)
        siding = el.Profile(
            "Siding", ((1, 0, 2), (6, 0, 1), (7, 1, 0), (8, 0, 1), (5, 2, 0)), 0.04, 0.04
        )
        ed.set_profiles([main, siding])
        with self.assertRaisesRegex(EditFailure, "Conflicting railhead"):
            ed.set_profiles([main, replace(siding, end_z=0.05)])
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
