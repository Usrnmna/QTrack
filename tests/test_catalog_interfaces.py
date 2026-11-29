"""Article dimensions and indexed mating checks for the TT, wooden and transition batch."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from trackplanner.catalog import active_catalog
from trackplanner.editing import EditFailure, Editor, empty_layout
from trackplanner.importer import ImportFailure, open_plan, parse_plan
from trackplanner.library import PlanLibrary
from trackplanner.placement import preview

KATO = "n-kato-unitrack.S-62"
ADAPTER = "n-kato-unitrack.20-045"
MINITRIX = "n-minitrix.14907"
BRIO = "toy-brio.33341"
HORNBY = "tt-hornby.TT8002"
FIXTURE = Path(__file__).parent / "fixtures/transition-template.trackplan"


class CatalogInterfaces(unittest.TestCase):
    def setUp(self):
        self.ed = Editor(empty_layout())

    def test_article_dimensions_and_routes(self):
        for key, length, width, gauge in ((ADAPTER, 62, 25, 9), (BRIO, 216, 40, 26),
                                          (HORNBY, 166, 20, 12)):
            with self.subTest(key=key):
                d = self.ed.definitions[key]
                self.assertEqual(d.connectors, ((length/2000, 0), (-length/2000, 0)))
                self.assertEqual(d.headings, (0, 180))
                self.assertEqual((d.system.width_m, d.system.gauge_m), (width/1000, gauge/1000))
                path, = d.paths
                self.assertEqual((path.start, path.end), (0, 1))
                self.assertAlmostEqual(path.samples[-1][0], length/1000)

    def test_both_indexes_through_preview_drop_attach_and_join(self):
        for new, fixed, allowed in ((ADAPTER, KATO, {(0, 0), (0, 1)}),
                                    (ADAPTER, MINITRIX, {(1, 0), (1, 1)}),
                                    (BRIO, BRIO, {(0, 1), (1, 0)}),
                                    (HORNBY, HORNBY, {(0, 0), (0, 1), (1, 0), (1, 1)}),
                                    (KATO, MINITRIX, set()),
                                    (ADAPTER, "n-atlas-c80.S-127", set())):
            for a in (0, 1):
                for b in (0, 1):
                    with self.subTest(new=new, fixed=fixed, a=a, b=b):
                        ed = Editor(empty_layout())
                        ed.place(fixed, (0, 0))
                        point = ed.part(1).connectors[b]
                        proposal = preview(ed, new, a, point, .001)
                        ed.apply_proposal(proposal.original, proposal.result)
                        self.assertEqual(bool(ed.plan.joints), (a, b) in allowed)
                        if (a, b) in allowed:
                            joint, = ed.plan.joints
                            self.assertEqual((joint.a.index, joint.b.index), (a, b))
                            ed.disconnect((2, a))
                            ed.connect((2, a), (1, b))
                        else:
                            self.assertNotIn((1, b), [(p.id, i) for p, i in ed.join_targets((2, a))])
                            with self.assertRaises(EditFailure):
                                ed.connect((2, a), (1, b))
                            with self.assertRaises(EditFailure):
                                ed.attach(new, a, (1, b))

    def test_template_cross_backend(self):
        for source, other in (("sqlite", "file"), ("file", "sqlite")):
            with tempfile.TemporaryDirectory() as folder:
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=source):
                    self.assertEqual(active_catalog().backend, source)
                    template = open_plan(FIXTURE)
                    ed = Editor(empty_layout())
                    ed.set_board(template.boundary, template.openings)
                    ed.place(KATO, (.159, .130))
                    ed.attach(ADAPTER, 0, (1, 0))
                    ed.attach(MINITRIX, 1, (2, 1))
                    for actual, expected in zip(ed.plan.parts, template.parts, strict=True):
                        self.assertEqual((actual.id, actual.definition_id, actual.degrees),
                                         (expected.id, expected.definition_id, expected.degrees))
                        for coordinate, value in zip(actual.center, expected.center):
                            self.assertAlmostEqual(coordinate, value)
                    entry = PlanLibrary(Path(folder)).save(None, "Transition template", ed.plan, None)
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=other):
                    self.assertEqual(active_catalog().backend, other)
                    reopened = PlanLibrary(Path(folder)).reopen(entry.id)[1]
                    self.assertEqual(reopened, ed.plan)
                    joints = [(j.a.part_id, j.a.index, j.b.part_id, j.b.index) for j in reopened.joints]
                    self.assertEqual(joints, [(2, 0, 1, 0), (3, 1, 2, 1)])
                    self.assertEqual([[(p.start, p.end) for p in part.paths] for part in reopened.parts],
                                     [[(0, 1)], [(0, 1)], [(0, 1)]])

    def test_directional_gap_search_and_rigid_article_flex_guard(self):
        from trackplanner.closure import propose
        from trackplanner.flex import Flex

        for base, end, spacing, source, target, expected in (
            (KATO, MINITRIX, .118, 0, 1, ADAPTER),
            (MINITRIX, KATO, .118, 0, 1, ADAPTER),
            (BRIO, BRIO, .432, 0, 1, BRIO),
        ):
            ed = Editor(empty_layout())
            ed.place(base, (0, 0))
            ed.place(end, (spacing, 0))
            closed = propose(ed, (1, source), (2, target), False)
            self.assertEqual(closed.parts[2].definition_id, expected)
            self.assertEqual(len(closed.joints), 2)
        for key in (BRIO, ADAPTER):
            with self.assertRaises(EditFailure):
                self.ed.place_flex(key, (0, 0), 0, Flex("straight", (.15,)))

    def test_invalid_persisted_joint_rejected(self):
        record = json.loads(FIXTURE.read_bytes())
        record["layout"]["connections"] = [[2, 1, 1, 0]]
        with self.assertRaisesRegex(ImportFailure, "incompatible"):
            parse_plan(json.dumps(record).encode())
