"""Joined native examples from the sectional-19 desktop qualification, in millimeters."""
from math import radians
from pathlib import Path
import unittest

from trackplanner.elevation import continuations, directed_paths, route_distances
from trackplanner.importer import open_plan

EXAMPLES = Path(__file__).parent / "fixtures" / "sectional-19"
# Article, entry and exit indices for the measured route, then total nominal length.
CASES = {
    "mth-half-curve": ("s-mth-strax", [("35-1009", 0, 1), ("35-1002", 0, 1)], 635 * radians(15) + 254),
    "atlas-beveled-pair": ("n-atlas-truetrack", [("G2498L", 0, 1), ("G2498R", 0, 1)], 101.6),
    "atlas-bridge-code83": ("ho-atlas-code83", [("70000027", 0, 1), ("70000029", 0, 1)], 457.2),
    "atlas-bridge-code100": ("ho-atlas-code100", [("0880", 0, 1), ("0882", 0, 1)], 457.2),
    "peco-no8": ("ho-peco-code83", [("SL-8381", 0, 2), ("SL-8382", 0, 2)], 2 * 322.5702),
    "peco-small-code55": ("n-peco-code55", [("SL-E391F", 0, 2), ("SL-E392F", 0, 2)], 2 * 122.87),
    "peco-1994-half-curve": ("n-peco-setrack", [("ST-4-1994", 0, 1), ("ST-1", 0, 1)],
                             228 * radians(11.25) + 87),
    "kato-green-bridge": ("n-kato-unitrack", [("20-466", 0, 1)] * 4, 448 * radians(60)),
    "kato-red-bridge": ("n-kato-unitrack", [("20-470", 0, 1)] * 4, 481 * radians(60)),
    "tomix-wood-viaduct": ("n-tomix-finetrack",
                           [(n, 0, 1) for n in ("1071", "1075", "1076", "1072", "1171", "1173", "1174")],
                           140 + 99 + 158.5 + 280 + (280 + 243 + 354) * radians(45)),
    "af-accessories": ("s-american-flyer-fastrack", [("6-49085", 0, 1), ("6-49895", 0, 1)], 381),
    "lionel-accessories": ("o-lionel-fastrack", [("6-81294", 0, 1), ("6-12060", 0, 1)], 254),
    "fleischmann-n-diamond": ("n-fleischmann-unballasted", [("22244", 2, 3), ("22203", 0, 1)], 2 * 104.2),
    "profi-diamonds": ("ho-fleischmann-profi", [("6162", 2, 3), ("6163", 0, 1)], 410),
}


class CatalogJoinedExamples(unittest.TestCase):
    def test_native_examples(self):
        """Check original IDs, open ends, indexed connections and route distances after import."""
        for name, (system, pieces, length_mm) in CASES.items():
            with self.subTest(layout=name):
                plan = open_plan(EXAMPLES / (name + ".trackplan"))
                self.assertEqual([(p.id, p.definition_id) for p in plan.parts],
                                 [(i, f"{system}.{sku}") for i, (sku, _, _) in enumerate(pieces, 1)])
                legs = [(i, entry, end) for i, (_, entry, end) in enumerate(pieces, 1)]
                expected = [(i + 1, 0, i, end) for i, _, end in legs[:-1]]
                self.assertEqual([(j.a.part_id, j.a.index, j.b.part_id, j.b.index) for j in plan.joints],
                                 expected)
                paths = directed_paths(plan)
                for i in range(1, len(legs)):
                    self.assertIn(legs[i], continuations(plan, legs[:i], paths))
                self.assertFalse(continuations(plan, legs, paths))
                along, _ = route_distances(plan, legs, paths)
                self.assertAlmostEqual(along * 1000, length_mm, delta=.1)
