"""Independent dimensions and electrical controls for the optional reference collection."""
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest

from trackplanner.editing import Editor, EditFailure, empty_layout, serialize
from trackplanner.importer import ImportFailure, parse_plan
from trackplanner.library import PlanLibrary
from trackplanner.references import starter, room_report, topology


class ReferenceFixtures(unittest.TestCase):
    def setUp(self):
        self.plan = starter()
        self.notes = self.plan.references

    def test_starter_dimensions_sections_joints(self):
        self.assertEqual(self.plan.boundary, ((0, 0), (1.2, 0), (1.2, .8), (0, .8)))
        self.assertEqual(len(self.plan.parts), 12)
        self.assertTrue(all(p.definition_id == 'n-atlas-c80.C-248-30' for p in self.plan.parts))
        self.assertEqual({frozenset(((j.a.part_id,j.a.index),(j.b.part_id,j.b.index))) for j in self.plan.joints},
                         {frozenset(((i,1),(i%12+1,0))) for i in range(1,13)})
        from math import dist, pi
        points = [p.connectors[0] for p in self.plan.parts]
        self.assertAlmostEqual(dist(points[0],points[6]), .4953)
        self.assertAlmostEqual(sum(p.paths[0].samples[-1][0] for p in self.plan.parts), pi*.4953)

    def test_room_reopen_cuts_scenery_and_aisle(self):
        with tempfile.TemporaryDirectory() as directory:
            lib = PlanLibrary(Path(directory))
            entry = lib.save(None, 'Bench loop', self.plan, None)
            _, plan = PlanLibrary(Path(directory)).reopen(entry.id)
        self.assertEqual(plan.references, self.notes)
        report = room_report(plan)
        self.assertEqual(report.clearance, 600)
        self.assertEqual(report.required, 750)
        self.assertEqual(report.cuts, ((2,1200), (4,762)))
        self.assertEqual(report.shed_mm, (50,30,25))
        room = replace(self.notes.room, aisle_mm=600)
        at_limit = room_report(replace(plan,references=replace(self.notes,room=room)))
        self.assertFalse(at_limit.too_narrow)
        self.assertTrue(report.too_narrow)

    def test_one_gap_two_feeders_and_separate_blocks(self):
        plan = parse_plan(serialize(self.plan))
        self.assertEqual(len(plan.joints),12)
        circuit = topology(plan)
        self.assertEqual(len(circuit.nets),2)
        self.assertEqual(len(circuit.bridges),22)  # 11 mechanical joints × 2 rail bridges
        self.assertEqual({len(net) for net in circuit.nets},{24})
        self.assertEqual(circuit.feeds['F1'], circuit.feeds['F2'])
        self.assertNotEqual(*circuit.feeds['F1'])
        extra = ((6,1,'A'), (6,1,'B'))
        split = replace(plan, references=replace(self.notes, gaps=(*self.notes.gaps,*extra)))
        result = topology(parse_plan(serialize(split)))
        self.assertEqual(len(result.nets),4)
        self.assertEqual({len(net) for net in result.nets},{12})
        self.assertTrue(set(result.feeds['F1']).isdisjoint(result.feeds['F2']))
        self.assertEqual(split.joints,plan.joints)
        single_rail = replace(plan, references=replace(self.notes, gaps=(*self.notes.gaps,extra[0])))
        self.assertEqual(len(topology(single_rail).nets),3)

    def test_native_validation_and_copy_preserve_ownership(self):
        with self.assertRaisesRegex(EditFailure, 'native'):
            serialize(self.plan,flat=True)
        data=json.loads(serialize(self.plan))
        for bad in ([True,1,'A'],[200,1,'A'],[1,3,'A'],[1,0,'third']):
            with self.subTest(bad=bad):
                data['references']['gaps']=[bad]
                with self.assertRaises(ImportFailure):
                    parse_plan(json.dumps(data).encode())
        ed=Editor(self.plan)
        ed.transform(1,(1,2),15)
        self.assertEqual(topology(ed.plan),topology(self.plan))
        ed.paste_group(ed.copy_group([1,2]),(0.1,0))
        self.assertEqual(topology(ed.plan),topology(self.plan))
        ed.disconnect((6,1))
        self.assertEqual(len(topology(ed.plan).nets),4)
        ed.undo()
        self.assertEqual(topology(ed.plan),topology(self.plan))
        self.assertEqual(ed.plan,parse_plan(serialize(ed.plan)))

    def test_same_index_joint_faces_the_opposite_local_rail(self):
        ed = Editor(empty_layout())
        article = 'n-atlas-c80.S-127'
        ed.place(article, (0, 0))
        ed.attach(article, 0, (1, 0))
        notes = replace(self.notes, sections=(1, 2), gaps=(), feeders=(('W', 1, 1), ('E', 2, 1)))
        plan = replace(ed.plan, references=notes)
        circuit = topology(parse_plan(serialize(plan)))
        self.assertEqual(circuit.feeds['W'], circuit.feeds['E'][::-1])
        self.assertEqual(circuit.bridges, {
            ((1, 0, 'A'), (2, 0, 'B')), ((1, 0, 'B'), (2, 0, 'A')),
        })
