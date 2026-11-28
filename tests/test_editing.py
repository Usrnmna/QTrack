"""Portable regression checks for commands, serialization, and durable saves."""

from contextlib import closing
from pathlib import Path
import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from trackplanner.editing import Editor, EditFailure, empty_layout, serialize, write_atomic
from trackplanner.importer import parse_plan
from trackplanner.library import PlanLibrary, LibraryFailure

TURNOUT = "n-atlas-c80.T-4L"
STRAIGHT = "n-kato-unitrack.S-62"
FIXTURE = Path(__file__).parent / "fixtures/mixed-junction.trackapp"


class EditingTests(unittest.TestCase):
    def test_branch_and_grouped_history(self):
        """Rotate and move a connected pair and restore both endpoint identities."""
        ed = Editor(empty_layout())
        a = ed.place(TURNOUT, (0, 0))
        b = ed.place(STRAIGHT, (0.2, 0))
        ed.connect((b, 1), (a, 2))
        before = ed.plan
        ed.mark_saved()
        ed.transform(a, (0.1, -0.2), 35)
        after = ed.plan
        (joint,) = after.joints
        self.assertEqual(
            (joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index), (b, 1, a, 2)
        )
        for x, y in zip(joint.a.point, joint.b.point):
            self.assertAlmostEqual(x, y, places=12)
        self.assertTrue(ed.dirty)
        ed.undo()
        self.assertEqual(ed.plan, before)
        self.assertFalse(ed.dirty)
        ed.redo()
        self.assertEqual(ed.plan, after)
        with self.assertRaises(EditFailure):
            ed.connect((b, 1), (a, 0))
        ed.disconnect((a, 2))
        ed.undo()
        self.assertEqual(ed.plan, after)
        self.assertEqual(parse_plan(serialize(after)), after)

    def test_invalid_boundary_and_history_branch(self):
        ed = Editor(empty_layout())
        before = ed.plan
        for vertices in ([(0, 0), (1, 1), (0, 1), (1, 0)], [(0, 0), (1, 0), (2, 0)]):
            with self.assertRaises(EditFailure):
                ed.set_boundary(vertices)
        self.assertIs(ed.plan, before)
        ed.place(STRAIGHT, (0.1, 0.1))
        ed.undo()
        ed.place(TURNOUT, (0, 0))
        self.assertFalse(ed.can_redo)

    def test_backup_conflict_and_failed_export(self):
        """A second editor cannot clobber a committed change or its original bytes."""
        with tempfile.TemporaryDirectory() as tmp:
            library = PlanLibrary(Path(tmp))
            entry, original = library.import_file(FIXTURE)
            ed = Editor(original)
            ed.place(STRAIGHT, (0, 0))
            library.save(entry.id, entry.name, ed.plan, original)
            with self.assertRaises(LibraryFailure):
                library.save(entry.id, entry.name, original, original)
            self.assertEqual(library.original(entry.id), FIXTURE.read_bytes())
            self.assertEqual(library.reopen(entry.id)[1], ed.plan)
            out = Path(tmp) / "old.trackapp"
            out.write_bytes(b"prior")
            with patch.object(os, "replace", side_effect=OSError("disk failure")):
                with self.assertRaises(OSError):
                    write_atomic(out, serialize(ed.plan))
            self.assertEqual(out.read_bytes(), b"prior")
            self.assertEqual(list(Path(tmp).glob("*.tmp")), [])

    def test_native_exports_can_be_replaced_and_legacy_input_is_protected(self):
        """A native first save has no external source. Legacy imports still retain their originals."""
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            library = PlanLibrary(directory)
            with closing(sqlite3.connect(library.path)) as db, db:
                db.execute(
                    "CREATE TABLE plans(id INTEGER PRIMARY KEY,name TEXT,parts INTEGER,source BLOB)"
                )
                db.execute("INSERT INTO plans VALUES(1,'Legacy',9,?)", (FIXTURE.read_bytes(),))
            ed = Editor(empty_layout())
            entry = library.save(None, "New native", ed.plan, None)
            out = directory / "previous.trackapp"
            write_atomic(out, library.original(entry.id))
            library.protect_destination(out)
            with self.assertRaises(LibraryFailure):
                library.protect_destination(FIXTURE)
            library.save(1, "Legacy", ed.plan, parse_plan(FIXTURE.read_bytes()))
            self.assertEqual(library.original(1), FIXTURE.read_bytes())

    def test_same_heading_joint_requires_repair(self):
        raw = (
            '{"version":3,"boundary":[[0,0],[1,0],[1,1]],"libraries":["n-kato-unitrack"],'
            '"parts":[[1,"n-kato-unitrack.S-62",0,0,0],[2,"n-kato-unitrack.S-62",0,0,0]],'
            '"connections":[[1,0,2,0]]}'
        ).encode()
        ed = Editor(parse_plan(raw))
        with self.assertRaises(EditFailure):
            serialize(ed.plan)
        ed.disconnect((1, 0))
        ed.connect((1, 0), (2, 0))
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)

    def test_large_source_rotation(self):
        ed = Editor(empty_layout())
        key = ed.place(STRAIGHT, (0, 0), 1e20)
        ed.transform(key, (0.01, 0.02), 1e20)
        self.assertEqual(ed.part(key).degrees, 1e20)
        ed.transform(key, (0, 0), 30)
        self.assertEqual(ed.part(key).degrees, 30)
