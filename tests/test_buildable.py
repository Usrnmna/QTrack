"""Independent construction fixtures. Distances in metres (1 µm), headings in degrees."""

import json
import math
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

from trackplanner import elevation as el
from trackplanner.editing import EditFailure, Editor, empty_layout, serialize
from trackplanner.importer import ImportFailure, parse_plan
from trackplanner.library import PlanLibrary

ATLAS = "n-atlas-c80.S-127"
OUTER = ((0, 0), (1.2, 0), (1.2, 0.8), (0, 0.8))
HOLE = ((0.2, 0.2), (0.5, 0.2), (0.5, 0.4), (0.2, 0.4))


class ConstructionTests(unittest.TestCase):
    def test_stacked_route_feasibility(self):
        """Two consecutive open turns, rising 100 mm each, have distinct rail identities."""
        ed = Editor(empty_layout())
        curve = "n-atlas-c80.C-248-30"
        ed.place(curve, (0, 0))
        for key in range(1, 24):
            ed.attach(curve, 0, (key, 1))
        run = 2 * math.pi * 0.24765
        deck = el.Structure("Bridge", run / 24, run / 48, thickness=0.015)
        lower = el.Profile("Turn 1", tuple((k, 0, 1) for k in range(1, 13)), 0, 0.1)
        upper = el.Profile("Turn 2", tuple((k, 0, 1) for k in range(13, 25)), 0.1, 0.2, (deck,))
        ed.set_profiles([lower, upper])
        with tempfile.TemporaryDirectory() as tmp:
            lib = PlanLibrary(Path(tmp))
            entry = lib.save(None, "Stack", ed.plan, None)
            plan = PlanLibrary(Path(tmp)).reopen(entry.id)[1]
        self.assertEqual(plan, ed.plan)
        paths = el.directed_paths(plan)
        self.assertAlmostEqual(el.stations(upper.legs, paths)[-1][0], run, delta=1e-6)
        hits = el.crossings(plan, upper, deck, paths)
        self.assertTrue(hits)
        for _, leg, _, gap in hits:
            self.assertEqual(leg, (1, 0, 1))
            self.assertAlmostEqual(gap, 0.085, delta=1e-6)
        unknown = el.crossings(plan, upper, replace(deck, thickness=None), paths)
        self.assertTrue(all(hit[-1] is None for hit in unknown))
        with self.assertRaises(EditFailure):
            ed.set_profiles([lower, replace(upper, start_z=0.101)])

    def test_native_board_opening(self):
        ed = Editor(empty_layout())
        ed.set_board(OUTER, [HOLE])
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
        with self.assertRaisesRegex(EditFailure, "native"):
            serialize(ed.plan, flat=True)
        for bad in (
            tuple((x + 2, y) for x, y in HOLE),
            (HOLE[0], HOLE[2], HOLE[1], HOLE[3]),
            tuple((x - 0.3, y) for x, y in HOLE),
        ):
            before = ed.plan
            with self.assertRaises(EditFailure):
                ed.set_board(OUTER, [bad])
            self.assertIs(ed.plan, before)
            raw = json.loads(serialize(before))
            raw["openings"] = [bad]
            with self.assertRaises(ImportFailure):
                parse_plan(json.dumps(raw).encode())

    def test_flex_quarter_circle_and_shapes(self):
        from trackplanner.flex import Flex

        ed = Editor(empty_layout())
        key = ed.place_flex(ATLAS, (0, 0), 0, Flex("arc", (0.5, 90)))
        part = ed.part(key)
        for coord in part.connectors[1]:
            self.assertAlmostEqual(coord, 0.5, delta=1e-6)
        self.assertEqual(part.headings, (180, 90))
        self.assertAlmostEqual(part.paths[0].samples[-1][0], math.pi / 4, delta=1e-6)
        self.assertEqual(part.flex.minimum_radius(), 0.5)
        for shape in (
            part.flex,
            Flex("straight", (0.4,)),
            Flex("freehand", (0.1, 0, 0.2, 0, 0.3, 0)),
        ):
            ed.edit_flex(key, shape)
            self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
        self.assertAlmostEqual(ed.part(key).paths[0].samples[-1][0], 0.3, delta=1e-6)

    def test_gap_draft(self):
        from trackplanner.closure import propose

        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        ed.place(ATLAS, (0.381, 0))
        before = ed.plan
        proposal = propose(ed, (1, 0), (2, 1), False)
        self.assertEqual([p.definition_id for p in proposal.parts[2:]], [ATLAS, ATLAS])
        self.assertIs(ed.plan, before)
        ed.apply_proposal(before, proposal)
        self.assertEqual(len(ed.plan.joints), 3)
        ed.undo()
        self.assertIs(ed.plan, before)
        ed.transform(2, (0.381, 0.01), 0)
        with self.assertRaises(EditFailure):
            propose(ed, (1, 0), (2, 1), False)
        shaped = propose(ed, (1, 0), (2, 1), True)
        flex = shaped.parts[-1]
        # Independent integration of the cubic derivative and end curvature for
        # dx=254 mm, dy=10 mm and equal horizontal tangent arms of hypot(dx,dy)/3.
        self.assertAlmostEqual(flex.paths[0].samples[-1][0], 0.254236116, delta=1e-6)
        self.assertAlmostEqual(flex.flex.minimum_radius(), 1.076933333, delta=1e-6)

    def test_cubic_material_and_curve_extents(self):
        """Degree-elevated parabola x=.3t, y=.15t² has minimum radius .3 at t=0."""
        from trackplanner.construction_panel import board_outline
        from trackplanner.editing import quantities
        from trackplanner.flex import Flex

        ed = Editor(empty_layout())
        shape = Flex("freehand", (0.1, 0, 0.2, 0.05, 0.3, 0.15))
        key = ed.place_flex(ATLAS, (0, 0), 0, shape)
        expected = 0.15 * (math.sqrt(2) + math.asinh(1))
        self.assertAlmostEqual(ed.part(key).paths[0].samples[-1][0], expected, delta=1e-6)
        self.assertAlmostEqual(shape.minimum_radius(), 0.3, delta=1e-6)
        ed.edit_flex(key, Flex("arc", (0.5, 90)))
        contour = board_outline(ed.plan, 0.025, False)
        # 500 mm centerline radius + 8 mm half-bed + 25 mm board margin.
        self.assertAlmostEqual(max(x for x, y in contour), 0.533, delta=1e-6)
        self.assertEqual(quantities(ed.plan), {})
        clone = ed.paste_group(ed.copy_group([key]), (1, 0))
        ed.transform(clone, (1, 1), 90)
        self.assertEqual(ed.part(clone).flex, ed.part(key).flex)
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)

    def test_organic_narrow_section_and_disconnected(self):
        """A thin strip joining two wide clusters retains its 36 mm neck at x=0."""
        from trackplanner.construction_panel import board_outline

        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        for x in (-0.0635, 0.0635):
            ed.place(ATLAS, (x, 0), 90)
        ring = board_outline(ed.plan, 0.01, True)
        from trackplanner.board import edges

        cuts = [
            a[1] + (b[1] - a[1]) * (-a[0]) / (b[0] - a[0])
            for a, b in edges(ring)
            if min(a[0], b[0]) < 0 <= max(a[0], b[0])
        ]
        self.assertEqual(len(cuts), 2)
        self.assertAlmostEqual(max(cuts) - min(cuts), 0.036, delta=1e-6)
        ed.place(ATLAS, (2, 2))
        with self.assertRaisesRegex(ValueError, "Separate"):
            board_outline(ed.plan, 0.01, True)

    def test_positive_and_descending_helix(self):
        for rise in (0.1, -0.1):
            ed = Editor(empty_layout())
            ed.helix(ATLAS, (0, 0), 0.5, 2, 0, rise, 0.015, None)
            plan = parse_plan(serialize(ed.plan))
            self.assertEqual(len(plan.joints), 7)
            upper = plan.profiles[1 if rise > 0 else 0]
            paths = el.directed_paths(plan)
            run = el.stations(upper.legs, paths)[-1][0]
            self.assertAlmostEqual(run, math.pi, delta=1e-6)
            self.assertAlmostEqual(upper.grade(run), 100 * rise / math.pi, delta=0.0001)
            hits = el.crossings(plan, upper, upper.structures[0], paths)
            self.assertEqual(len(hits), 4)
            for _, _, _, gap in hits:
                self.assertAlmostEqual(gap, 0.085, delta=1e-6)

    def test_partial_reversed_overlap(self):
        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        ed.place(ATLAS, (0.04, 0), 180)
        deck = el.Structure("Bridge", 0, 0.127, thickness=0.015)
        upper = el.Profile("Upper", ((1, 1, 0),), 0.1, 0.1, (deck,))
        lower = el.Profile("Lower", ((2, 1, 0),), 0, 0.0254)
        ed.set_profiles((upper, lower))
        hits = el.crossings(ed.plan, upper, deck, el.directed_paths(ed.plan))
        self.assertEqual(len(hits), 1)
        self.assertAlmostEqual(hits[0][-1], 0.0596, delta=1e-6)

    def test_obstructed_closure_keeps_redo_and_saved_revision(self):
        from trackplanner.closure import propose

        ed = Editor(empty_layout())
        ed.place(ATLAS, (0, 0))
        ed.place(ATLAS, (0.254, 0))
        ed.place(ATLAS, (0.13, 0), 180)
        ed.mark_saved()
        ed.transform(3, (0.13, 0.1), 180)
        ed.undo()
        before = ed.plan
        for flex in (True, False):
            with self.assertRaises(EditFailure):
                propose(ed, (1, 0), (2, 1), flex)
        self.assertIs(before, ed.saved)
        self.assertIs(before, ed.plan)
        self.assertTrue(ed.can_redo)
