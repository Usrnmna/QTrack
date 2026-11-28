"""Sectional placement, group editing, personal stock and TOMIX slab-track fixtures."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from trackplanner.catalog import active_catalog
from trackplanner.desktop import MainWindow
from trackplanner.editing import Editor, empty_layout, serialize
from trackplanner.elevation import Profile
from trackplanner.importer import parse_plan
from trackplanner.library import PlanLibrary

STRAIGHT = "n-atlas-c80.S-127"
SLAB = "n-tomix-finetrack."


def turnout():
    """Make two internal joints and one joint cut by selecting the first three parts."""
    ed = Editor(empty_layout())
    ed.place("n-atlas-c80.T-4L", (0, 0), 35)
    ed.attach(STRAIGHT, 1, (1, 1))
    ed.attach(STRAIGHT, 0, (1, 0))
    ed.attach(STRAIGHT, 1, (2, 0))
    ed.set_profiles((Profile("Approach", ((3, 1, 0),), 0, 0),
                     Profile("Beyond", ((2, 1, 0), (4, 1, 0)), 0, 0)))
    return ed


class SectionalTests(unittest.TestCase):
    def test_copy_group(self):
        source = turnout()
        self.assertTrue(hasattr(source, "copy_group"), "group copy command")
        group = source.copy_group({1, 2, 3})
        self.assertEqual(group.omitted_profiles, ("Beyond",))
        self.assertEqual(group.external_joints, 1)
        for ed in (source, turnout()):
            before = ed.plan
            ed.paste_group(group, (.25, .2))
            a, b, c = ed.plan.parts[-3:]
            self.assertEqual([a.id, b.id, c.id], [5, 6, 7])
            for original, pasted in zip(before.parts, (a,b,c)):
                self.assertEqual(original.degrees, pasted.degrees)
                self.assertAlmostEqual(original.center[0] + .25, pasted.center[0])
                self.assertAlmostEqual(original.center[1] + .2, pasted.center[1])
            joints = [(j.a.part_id,j.a.index,j.b.part_id,j.b.index) for j in ed.plan.joints[3:]]
            self.assertEqual(joints, [(6,1,5,1), (7,0,5,0)])
            self.assertEqual(ed.plan.profiles[-1].legs, ((7,1,0),))
            pasted = ed.plan
            ed.undo()
            self.assertEqual(ed.plan, before)
            ed.redo()
            self.assertEqual(parse_plan(serialize(ed.plan)), pasted)

    def test_drag_target(self):
        ed = Editor(empty_layout())
        ed.place(STRAIGHT, (0, .001))
        ed.place(STRAIGHT, (0, -.001))
        ed.place("g-piko.35200", (.0635-.32154/2,0))
        self.assertTrue(hasattr(ed, "drop_target"), "eligible nearby open connectors")
        self.assertEqual(ed.drop_target(STRAIGHT, (.0635,0), .005), (1,0))
        ed.attach(STRAIGHT, 1, (1,0))
        self.assertEqual(ed.drop_target(STRAIGHT, (.0635,0), .005), (2,0))
        self.assertIsNone(ed.drop_target(STRAIGHT, (.4,0), .005))

    def test_stock_two_saved_plans(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = PlanLibrary(Path(tmp))
            plans = []
            for count in (2,5):
                ed = Editor(empty_layout())
                for i in range(count):
                    ed.place(STRAIGHT, (i*.2,0))
                plans.append(lib.save(None, str(count), ed.plan, None).id)
            self.assertTrue(hasattr(lib, "set_stock"), "personal inventory")
            lib.set_stock(STRAIGHT,3)
            reopened = PlanLibrary(Path(tmp))
            self.assertEqual(reopened.stock(), {STRAIGHT:3})
            for key, required, missing in zip(plans,(2,5),(0,2)):
                _, plan = reopened.reopen(key)
                self.assertEqual(reopened.requirements(plan)[STRAIGHT], (required,3,missing))
            pack = json.loads((Path(__file__).parent/'fixtures/tomix-1099-pack.json').read_text())
            for row in pack['contents']:
                self.assertEqual(row['pieces'],2)
                self.assertAlmostEqual(ed.definitions[row['id']].size_m*1000,row['length_mm'])

    def test_slab_authoring_and_cross_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            library = PlanLibrary(Path(tmp))
            for source, dest in (("file","sqlite"), ("sqlite","file")):
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=source):
                    self.assertEqual(active_catalog().backend,source)
                    ed = Editor(empty_layout("n-tomix-finetrack"))
                    for article, half in (("1047",.07),("1048",.14)):
                        self.assertIn(SLAB+article, ed.definitions)
                        definition = ed.definitions[SLAB+article]
                        self.assertEqual(definition.number,article)
                        self.assertEqual(definition.system.brand_id,"tomix")
                        self.assertEqual(definition.connectors, ((half,0),(-half,0)))
                        self.assertEqual(definition.headings,(0,180))
                        path, = definition.paths
                        self.assertEqual((path.start,path.end,path.samples[-1][0]),(0,1,2*half))
                    ed.place(SLAB+"1047",(0,0))
                    ed.attach(SLAB+"1048",1,(1,0))
                    entry = library.save(None,source,ed.plan,None)
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=dest):
                    self.assertEqual(active_catalog().backend,dest)
                    self.assertEqual(library.reopen(entry.id)[1],ed.plan)


class PlacementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_family_navigation(self):
        with tempfile.TemporaryDirectory() as tmp:
            w = MainWindow(Path(tmp))
            self.addCleanup(w.close)
            b = w.browser
            self.assertEqual(b.scale.currentText(),"Any scale")
            b.scale.setCurrentText("G")
            b.series.setCurrentText("PIKO G-Track")
            b.type_buttons["Curves"].click()
            self.assertEqual(len(b.items_by_key),7)
            b.tabs.setCurrentIndex(1)
            r3, = b.gallery.findItems("R3", Qt.MatchFlag.MatchExactly)
            b.gallery.itemActivated.emit(r3)
            self.assertEqual({b.gallery.item(i).data(Qt.ItemDataRole.UserRole) for i in range(2)},
                             {"g-piko.35213","g-piko.35214"})
            b.back.click()
            self.assertEqual(b.gallery.currentItem().text(),"R3")
            b.home.click()
            self.assertEqual(b.series.currentText(),"PIKO G-Track")
