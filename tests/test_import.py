"""Portable format and geometry checks against a disposable hosted download."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from trackplanner.importer import ImportFailure, MAX_BYTES, open_plan

FIXTURE = Path(__file__).parent / "fixtures" / "atlas-pair.trackapp"


class ImportTests(unittest.TestCase):
    def test_hosted_export(self):
        """Pin the downloaded bytes and compare the model to the hosted editor."""
        self.assertEqual(hashlib.sha256(FIXTURE.read_bytes()).hexdigest(),
                         "81d5a0d8f1c15adf55006d8f1a7a8d593bd0e282cdda27bb50269c3d476f34e4")
        plan = open_plan(FIXTURE)
        self.assertEqual(plan.boundary, ((-1.219, -.61), (1.219, -.61),
                                         (1.219, .61), (-1.219, .61)))
        first, second = plan.parts
        self.assertEqual((first.id, second.id), (1, 2))
        self.assertEqual(second.center, (-.09028892112384039, -.08931355284777853))
        self.assertAlmostEqual(second.degrees, 44.68884651157158)
        joint, = plan.joints
        self.assertEqual((joint.a.part_id, joint.a.index, joint.b.part_id, joint.b.index),
                         (1, 1, 2, 0))
        for endpoint in (joint.a, joint.b):
            self.assertAlmostEqual(endpoint.point[0], -.0451444605619202)
            self.assertAlmostEqual(endpoint.point[1], -.0446567764238893)
        self.assertAlmostEqual(first.connectors[0][0], .0451444605619202)
        self.assertAlmostEqual(first.connectors[0][1], .0446567764238893)

    def test_invalid_records(self):
        """Every invalid field should identify the failing record or reference."""
        cases = [
            ("version", 4, "version"), ("libraries", ["absent"], "absent"),
            ("parts", [[1, "n-atlas-c80.absent", 0, 0, 0]], "absent"),
            ("parts", [[1, "n-atlas-c80.S-127", 0, 0, 0]] * 2, "duplicate"),
            ("boundary", [[0, 0], [1, True], [1, 1]], "boundary"),
            ("parts", [[1, "n-atlas-c80.S-127", 0, 1e309, 0]], "JSON"),
            ("connections", [[1, -1, 2, 0]], "connector"),
            ("connections", [[8, 0, 1, 1]], "part 8"),
            ("connections", [[1, 0, 2, 2]], "connector"),
            ("connections", [[1, 1, 2, 0]] * 2, "already"),
            ("libraries", [], "n-atlas-c80"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.trackapp"
            for key, value, error in cases:
                with self.subTest(key=key, error=error):
                    data = json.loads(FIXTURE.read_bytes())
                    data[key] = value
                    path.write_text(json.dumps(data), encoding="utf-8")
                    with self.assertRaisesRegex(ImportFailure, error):
                        open_plan(path)

    def test_invalid_files(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "bad.trackapp"
            for raw, error in [(b"{", "JSON"), (b"\xff", "UTF-8"), (b"[]", "object"),
                               (b'{"version":3,"extra":NaN}', "JSON"),
                               (b" " * (MAX_BYTES + 1), "size")]:
                path.write_bytes(raw)
                with self.assertRaisesRegex(ImportFailure, error):
                    open_plan(path)
