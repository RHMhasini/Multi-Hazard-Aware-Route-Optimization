"""Configuration and provenance checks without production file writes."""

import os
from pathlib import Path
import tempfile
import unittest

from backend import artifact_paths as ap


class ArtifactPaths(unittest.TestCase):
    def test_locations(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "V1 caf\u00e9"
            root.mkdir()
            external = Path(tmp) / "external.gpkg"
            external.touch()
            configured = {"C01_ARTIFACT_ROOT": str(root)}
            relative = ap.FILES["boundary"]["path"]
            self.assertEqual(ap.locations({}, root)["boundary"], root.parent / relative)
            self.assertEqual(ap.locations(configured)["boundary"], root / relative)
            for env in ({}, configured):
                paths = ap.locations(dict(env, C01_STUDY_BOUNDARY=str(external)))
                self.assertEqual(paths["boundary"], external)

    def test_no_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("C01_ARTIFACT_ROOT", "C01_STUDY_BOUNDARY"):
                for bad in ("", "relative", "C:folder", tmp + "/../", tmp + "/missing",
                            r"\\server\share\data" if os.name == "nt" else "relative/file"):
                    with self.subTest(name=name, value=bad), self.assertRaises(RuntimeError):
                        ap.locations({name: bad})
            with self.assertRaises(RuntimeError):
                ap.locations({"C01_STUDY_BOUNDARY": tmp})

    def test_historical_ambiguity(self):
        import json
        record = json.loads(ap.verified_bytes(ap.signature(ap.PATHS["maps.manifest"])))
        key = ap.historical_key(record, "flood.metrics")
        inputs = record["input_sha256"]
        inputs[key.swapcase()] = inputs[key]
        with self.assertRaises(OSError):
            ap.historical_key(record, "flood.metrics")
        del inputs[key.swapcase()]
        inputs[key] = "0" * 64
        with self.assertRaises(OSError):
            ap.provenance(record, ap.PATHS["flood.metrics"])

    def test_link(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            target = folder / "target"
            target.mkdir()
            link = folder / "alias"
            try:
                link.symlink_to(target, target_is_directory=True)
            except OSError:
                if os.name != "nt":
                    self.skipTest("Directory symlink creation unavailable")
                import _winapi
                _winapi.CreateJunction(str(target), str(link))
            with self.assertRaises(RuntimeError):
                ap.locations({"C01_ARTIFACT_ROOT": str(link)})
