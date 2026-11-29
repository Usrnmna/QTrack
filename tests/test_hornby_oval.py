"""Independent TT8003 radial and oval expectations in millimetres."""
from pathlib import Path
import unittest

from trackplanner.catalog import active_catalog
from trackplanner.editing import quantities
from trackplanner.elevation import continuations, directed_paths, route_distances
from trackplanner.importer import open_plan

CURVE = "tt-hornby.TT8003"
STRAIGHT = "tt-hornby.TT8002"
OVAL = Path(__file__).parent / "fixtures/hornby-tt-oval.trackplan"
# Two 166 mm straights and two semicircles of six 30° sectors, radius 267 mm.
ARTICLES = ([STRAIGHT] + [CURVE] * 6) * 2
CIRCUIT_MM = 2009.61047701695
TOL_MM = 0.000001


def indexed_joints(joints):
    """Read both indexed identities in the order recorded at placement."""
    return [(j.a.part_id, j.a.index, j.b.part_id, j.b.index) for j in joints]


class HornbyOval(unittest.TestCase):
    def test_curve_ends_tangents_and_route(self):
        family = active_catalog().libraries["tt-hornby"]
        self.assertIn(CURVE, family)
        curve, straight = family[CURVE], family[STRAIGHT]
        self.assertEqual((curve.family, curve.system.gauge_m), ("R1", .012))
        path, = curve.paths
        self.assertEqual((path.start, path.end), (0, 1))
        self.assertEqual((path.samples[0][1], path.samples[-1][1]), curve.connectors)
        # x = R(1 − cos 15°), y = ±R sin 15°, measured from the sector midpoint.
        for index, (x, y) in enumerate(curve.connectors):
            self.assertAlmostEqual(x*1000, 9.097804381, delta=TOL_MM)
            self.assertAlmostEqual(y*1000, (-69.104685042, 69.104685042)[index], delta=TOL_MM)
            self.assertAlmostEqual(curve.headings[index], (285, 75)[index], delta=1e-9)
            for other in (0, 1):
                self.assertTrue(curve.mates(index, straight, other))
                self.assertTrue(straight.mates(other, curve, index))
        self.assertAlmostEqual(path.samples[-1][0]*1000, 139.800873085, delta=TOL_MM)

    def test_reopen_closed_oval(self):
        plan = open_plan(OVAL)
        self.assertEqual([(p.id, p.definition_id) for p in plan.parts], list(enumerate(ARTICLES, 1)))
        self.assertEqual(quantities(plan), {STRAIGHT: 2, CURVE: 12})
        self.assertEqual(indexed_joints(plan.joints),
                         [(i, 0, i-1, 1) for i in range(2, 15)] + [(14, 1, 1, 0)])
        paths = directed_paths(plan)
        legs = [(1, 0, 1)]
        for i in range(2, 15):
            steps = continuations(plan, legs, paths)
            self.assertEqual(steps, [(i, 0, 1)])
            legs.extend(steps)
        self.assertEqual(continuations(plan, legs, paths), [])
        run, direct = route_distances(plan, legs, paths)
        self.assertAlmostEqual(run*1000, CIRCUIT_MM, delta=TOL_MM)
        self.assertAlmostEqual(direct*1000, 0, delta=TOL_MM)
        for points, dimensions in (
            ([p for leg in legs for _, p in paths[leg]], (700, 534)),
            ([p for part in plan.parts for bed in part.beds for p in bed], (720, 554)),
        ):
            for coords, expected in zip(zip(*points), dimensions):
                self.assertAlmostEqual((max(coords)-min(coords))*1000, expected, delta=TOL_MM)
