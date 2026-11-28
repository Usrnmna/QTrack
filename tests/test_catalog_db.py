"""Exercise the installed catalog and independent file resolver without Qt."""
from contextlib import closing
import json
import math
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

from trackplanner import catalog_db as db
from trackplanner.catalog import active_catalog, resolve_catalog
from trackplanner.editing import Editor, EditFailure, empty_layout, quantities, serialize
from trackplanner.importer import ImportFailure, open_plan, parse_plan
from trackplanner.library import PlanLibrary

FIXTURES = Path(__file__).parent / "fixtures"


class CatalogDatabaseTests(unittest.TestCase):
    def test_generation_and_fallback(self):
        """Regenerate twice, then independently damage schema, source, rows, metadata and bytes."""
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            source, image, manifest = [root / p.name for p in (db.SOURCE, db.DATABASE, db.MANIFEST)]
            shutil.copyfile(db.SOURCE, source)
            db.generate(source, image, manifest)
            generated = db.validate(source, image, manifest)
            shipped = db.validate()
            # Each SQLite writer records its version in the database header. Both images
            # must match their own checksums and decode to the shipped catalog source.
            self.assertEqual(generated | {"database_sha256": shipped["database_sha256"]}, shipped)
            built_bytes = image.read_bytes()
            shipped_bytes = db.DATABASE.read_bytes()
            if built_bytes[96:100] == shipped_bytes[96:100]:
                self.assertEqual(built_bytes, shipped_bytes)
            db.generate(source, image, manifest)
            self.assertEqual(image.read_bytes(), built_bytes)
            self.assertEqual(db.validate(source, image, manifest), generated)
            # The damage cases below restore the shipped image between attempts.
            shutil.copyfile(db.MANIFEST, manifest)
            expected = resolve_catalog(root, True)
            for damage, reason in [(None, "unable to open"), ("corrupt", "database"),
                    ("PRAGMA user_version=92", "schema"), ("DELETE FROM definitions", "incomplete"),
                    ("UPDATE metadata SET revision='old'", "stale"),
                    ("UPDATE libraries SET width_m=0", "checksum"), ("source", "stale")]:
                with self.subTest(damage=damage):
                    shutil.copyfile(db.DATABASE, image)
                    shutil.copyfile(db.SOURCE, source)
                    if damage is None:
                        image.unlink()
                    elif damage == "corrupt":
                        image.write_bytes(b"broken")
                    elif damage == "source":
                        source.write_bytes(source.read_bytes() + b"\n")
                    else:
                        with closing(sqlite3.connect(image)) as writer, writer:
                            writer.execute(damage)
                    result = resolve_catalog(root)
                    self.assertEqual(result.backend, "file")
                    self.assertEqual(result.libraries, expected.libraries)
                    self.assertIn(reason, result.diagnostic)
                    with self.assertRaises((ValueError, sqlite3.Error)):
                        db.validate(source, image, manifest)
            source.unlink()
            shutil.copyfile(db.DATABASE, image)
            self.assertEqual(resolve_catalog(root).backend, "sqlite")
            image.unlink()
            with self.assertRaisesRegex(ValueError, "Reinstall"):
                resolve_catalog(root)

    def test_cross_backend_edits(self):
        """Resolve all packaged definitions, two hosted fixtures and working revisions saved in both modes."""
        with tempfile.TemporaryDirectory() as temp:
            library = PlanLibrary(Path(temp))
            for initial, other in (("sqlite", "file"), ("file", "sqlite")):
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=initial):
                    catalog = active_catalog()
                    self.assertEqual(catalog.backend, initial)
                    models = [open_plan(p) for p in sorted(FIXTURES.glob("*.trackapp"))]
                    entry, plan = library.import_file(FIXTURES / "mixed-junction.trackapp")
                    ed = Editor(plan)
                    ed.transform(3, (.09, -.04), 28)
                    library.save(entry.id, entry.name, ed.plan, plan)
                with patch.dict(os.environ, TRACKPLANNER_CATALOG=other):
                    self.assertEqual(catalog.libraries, active_catalog().libraries)
                    self.assertEqual(sum(map(len, catalog.libraries.values())), len(db.validate()["definitions"]))
                    self.assertEqual(models, [open_plan(p) for p in sorted(FIXTURES.glob("*.trackapp"))])
                    _, reopened = PlanLibrary(Path(temp)).reopen(entry.id)
                    self.assertEqual(reopened, ed.plan)
                    self.assertEqual(quantities(reopened), quantities(plan))
                    self.assertEqual([(j.a.part_id,j.a.index,j.b.part_id,j.b.index)
                                      for j in reopened.joints], [(2,1,6,0),(3,2,8,0),(4,3,9,0)])


class NodeTests(unittest.TestCase):
    def test_hosted_geometry_and_shared_throat(self):
        """Compare every ordered endpoint with the hosted zero-pose scene, including both throat IDs."""
        tracks = {key: d for lib, parts in active_catalog().libraries.items()
                  for key, d in parts.items()}
        measured = json.loads((FIXTURES / "catalog-endpoints.json").read_bytes())
        self.assertEqual(len(measured), 17)
        for key in measured:
            d = tracks[key]
            for actual, expected in zip(d.connectors, measured[key], strict=True):
                self.assertLess(math.dist(actual, expected), 1e-12, key)
        self.assertEqual(len(tracks["o-lionel-fastrack.S-254"].rails), 3)
        ed = Editor(empty_layout())
        a = ed.place("ho-hornby.T-C2-L", (0, 0), 27)
        b = ed.attach("ho-hornby.S-168", 0, (a, 2))
        self.assertEqual(ed.occupied(), {(a, 0), (a, 2), (b, 0)})
        self.assertEqual(parse_plan(serialize(ed.plan)), ed.plan)
        with self.assertRaisesRegex(EditFailure, "already"):
            ed.attach("ho-hornby.T-C2-L", 1, (a, 0))
        ed.disconnect((a, 0))
        self.assertEqual(ed.occupied(), set())

    def test_cross_gauge_rejection(self):
        ed = Editor(empty_layout())
        a = ed.place("n-kato-unitrack.S-62", (0, 0))
        b = ed.place("o-lionel-fastrack.S-254", (.2, 0))
        plan = ed.plan
        self.assertEqual(list(ed.join_targets((a, 0))), [])
        with self.assertRaisesRegex(EditFailure, "compatible"):
            ed.connect((a, 0), (b, 1))
        with self.assertRaisesRegex(EditFailure, "compatible"):
            ed.attach("n-kato-unitrack.S-62", 0, (b, 1))
        self.assertIs(ed.plan, plan)
        invalid = json.loads(serialize(plan))
        invalid["connections"] = [[a, 0, b, 1]]
        with self.assertRaisesRegex(ImportFailure, "incompatible"):
            parse_plan(json.dumps(invalid).encode())
