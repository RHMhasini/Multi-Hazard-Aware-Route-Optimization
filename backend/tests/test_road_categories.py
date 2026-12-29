"""Exact score boundaries, handoff identities and fail-closed delivery verification."""

import json
import math
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from backend import main, road_release
from backend.road_categories import classify


class RoadCategories(unittest.TestCase):
    def test_exact_comparison(self):
        for coverage in ("full", "partial"):
            self.assertEqual(classify(coverage, .5, .5), ("tie", "landslide"))
            self.assertEqual(classify(coverage, .6, .6), ("tie", "both"))
            self.assertEqual(classify(coverage, math.nextafter(.5, 1), .5), ("flood", "landslide"))
            self.assertEqual(classify(coverage, .1, .2), ("landslide", "neither"))

    def test_inclusive_individual_limits(self):
        for f, l, high in ((.564453125, .5, "both"), (.564453125, 0, "flood"),
                           (0, .5, "landslide"), (math.nextafter(.564453125, 0),
                                                  math.nextafter(.5, 0), "neither")):
            self.assertEqual(classify("partial", f, l)[1], high)

    def test_unknown(self):
        for args in (("unknown", .9, .8), ("partial", None, .9),
                     ("full", .9, None), ("partial", math.nan, 0)):
            self.assertEqual(classify(*args), ("unknown", "unknown"))

    def test_untrusted_manifest(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(road_release, "ROOT", Path(tmp)):
            (Path(tmp) / "reproducibility.json").write_text(json.dumps({"outputs": []}))
            with self.assertRaises(OSError):
                road_release.delivery(main.ROAD_FIELDS)

    def test_delivery(self):
        if not road_release.installed():
            self.skipTest("Optional Component 01 1.1 batch delivery not installed")
        release = road_release.delivery(main.ROAD_FIELDS)
        self.assertEqual(release["integration_fields"][:16], list(main.ROAD_FIELDS))
        self.assertEqual(release["integration_fields"][16:], ["dominant_hazard", "high_susceptibility_hazards"])
        self.assertEqual(release["category_counts"]["dominant_hazard"],
                         dict(flood=401604, landslide=193439, tie=0, unknown=4034))
        self.assertEqual(release["category_counts"]["high_susceptibility_hazards"],
                         dict(flood=192462, landslide=59499, both=54802, neither=288280, unknown=4034))
