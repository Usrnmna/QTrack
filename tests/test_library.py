"""Portable restart, transaction and hosted geometry regression tests."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from trackplanner.importer import ImportFailure, open_plan
from trackplanner.library import LibraryFailure, PlanLibrary

FIXTURES = Path(__file__).parent / "fixtures"
MIXED = FIXTURES / "mixed-junction.trackapp"


class LibraryTests(unittest.TestCase):
    def test_restart_without_source(self):
        """Names are labels. Duplicate filenames retain independent IDs and bytes."""
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            source = directory / "example.trackapp"
            raw = MIXED.read_bytes()
            source.write_bytes(raw)
            library = PlanLibrary(directory / "data")
            self.assertEqual(library.entries(), [])
            first, expected = library.import_file(source)
            second, _ = library.import_file(source)
            self.assertNotEqual(first.id, second.id)
            renamed = library.rename(first.id, " Layout / 北 ")
            self.assertEqual(source.read_bytes(), raw)
            source.unlink()
            library = PlanLibrary(directory / "data")
            self.assertEqual(set(library.entries()), {renamed, second})
            self.assertEqual(renamed.name, "Layout / 北")
            self.assertEqual(library.reopen(renamed.id), (renamed, expected))
            with closing(sqlite3.connect(library.path)) as db:
                self.assertEqual(db.execute("SELECT source FROM plans WHERE id=?",
                                            (renamed.id,)).fetchone()[0], raw)

    def test_failed_updates(self):
        """A reader holding a shared lock induces a real commit failure on update."""
        with tempfile.TemporaryDirectory() as tmp:
            library = PlanLibrary(Path(tmp))
            entry, expected = library.import_file(MIXED)
            with closing(sqlite3.connect(library.path)) as reader:
                reader.execute("BEGIN")
                reader.execute("SELECT id FROM plans").fetchall()
                for operation in (lambda: library.rename(entry.id, "lost"),
                                  lambda: library.import_file(MIXED)):
                    with self.assertRaisesRegex(LibraryFailure, "locked"):
                        operation()
            bad = Path(tmp) / "broken.trackapp"
            bad.write_bytes(b"{")
            with self.assertRaises(ImportFailure):
                library.import_file(bad)
            with self.assertRaises(LibraryFailure):
                library.rename(entry.id, " ")
            restarted = PlanLibrary(Path(tmp))
            self.assertEqual(restarted.entries(), [entry])
            self.assertEqual(restarted.reopen(entry.id), (entry, expected))

    def test_mixed_geometry(self):
        """Compare every connector to independent measurements from the hosted editor."""
        self.assertEqual(hashlib.sha256(MIXED.read_bytes()).hexdigest(),
                         "a8ec977fc790dd23454184b25eaf82e421687cf463f93a26af086d0dd1fb1f77")
        oracle = json.loads((FIXTURES / "mixed-geometry.json").read_bytes())
        plan = open_plan(MIXED)
        self.assertEqual(len(plan.parts), 9)
        for part, observed in zip(plan.parts, oracle, strict=True):
            self.assertEqual(part.id, observed["id"])
            for (x, y), (hx, hy) in zip(part.connectors, observed["endpoints"], strict=True):
                self.assertAlmostEqual(x, hx, places=12)
                self.assertAlmostEqual(y, hy, places=12)
        self.assertEqual([(j.a.part_id, j.a.index, j.b.part_id, j.b.index) for j in plan.joints],
                         [(2, 1, 6, 0), (3, 2, 8, 0), (4, 3, 9, 0)])
