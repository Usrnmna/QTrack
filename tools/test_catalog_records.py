"""Exercise authoring records with the build-host Python, including PyYAML."""
import csv
import json
from pathlib import Path
import shutil
import tempfile
import unittest

from tools.catalog_records import ROOT, compile_catalog, read_records
from trackplanner.catalog import resolve_catalog


class CatalogRecordTests(unittest.TestCase):
    def test_dimension_edit_and_failed_rebuild(self):
        """Edit one shared curve and confirm both circuit profiles and both backends receive it."""
        with tempfile.TemporaryDirectory() as tmp:
            records = Path(tmp) / "catalog"
            shutil.copytree(ROOT / "catalog", records)
            dest = Path(tmp) / "runtime"
            dest.mkdir()
            compile_catalog("generate", records, dest)
            part = records / "parts/o-lionel-fastrack.toml"
            original = part.read_text()
            self.assertIn("radius = 0.9144", original)
            part.write_text(original.replace("radius = 0.9144", "radius = 0.915"))
            with self.assertRaisesRegex(ValueError, "Stale"):
                compile_catalog("check", records, dest)
            compile_catalog("generate", records, dest)
            compile_catalog("check", records, dest)
            for disabled in (False, True):
                libraries = resolve_catalog(dest, disabled).libraries
                for library in ("o-lionel-fastrack", "o-lionel-fastrack-dc"):
                    self.assertEqual(libraries[library][library+".C-914-23"].size_m, .915)
            snapshot = {p.name:p.read_bytes() for p in dest.iterdir()}
            part.write_text(original.replace("radius = 0.9144", "radius = -1"))
            with self.assertRaisesRegex(ValueError, "positive radius"):
                compile_catalog("generate", records, dest)
            self.assertEqual(snapshot, {p.name:p.read_bytes() for p in dest.iterdir()})

    def test_checked_in_parity(self):
        """Require the authoring records to decode to the catalog actually distributed."""
        data = read_records(ROOT / "catalog")
        self.assertEqual(data, json.loads((ROOT / "trackplanner/catalog.json").read_bytes()))

    def test_pikeplanner_evidence_index(self):
        """Every qualified source record must resolve offline and every deferred row must retain its evidence pointer."""
        catalog = read_records(ROOT / "catalog")["libraries"]
        parts = {f"{lib}.{key}" for lib, system in catalog.items() for key in system["parts"]}
        with (ROOT / "docs/evidence/catalog-article-ledger.csv").open(newline="", encoding="utf-8") as stream:
            rows = list(csv.DictReader(stream))
        self.assertEqual(len({r["source_piece_id"] for r in rows}), len(rows))
        for row in rows:
            with self.subTest(source=row["source_piece_id"]):
                status = row["disposition"]
                if status in {"added", "existing article", "manufacturer qualified"}:
                    self.assertIn(row["qtrack_definition"], parts)
                else:
                    self.assertTrue(status.startswith("held: ") or status == "non-sectional article")
                    self.assertFalse(row["qtrack_definition"])
                if status in {"manufacturer qualified", "non-sectional article"} or status.startswith("held: "):
                    self.assertTrue(row["manufacturer_reference"].startswith("https://"))
                    self.assertTrue(row["review_note"].strip())
