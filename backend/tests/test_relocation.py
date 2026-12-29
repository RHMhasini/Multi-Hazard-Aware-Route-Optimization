"""Run against either provisioned layout. Mutate only disposable copies."""

import hashlib
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from backend import artifact_paths as ap, main


class Relocation(unittest.TestCase):
    def test_release(self):
        self.assertEqual(len(ap.PATHS), 19)
        self.assertEqual(sum(ap.signature(p)[1] for p in ap.PATHS.values()), 571843320)
        for group, roles in (
            ("maps", ["boundary"] + [h + "." + suffix for h in ("flood", "landslide")
                                      for suffix in ("model", "manifest", "metrics", "folds")]),
            ("roads", ["boundary", "maps.manifest", "maps.flood_continuous",
                       "maps.landslide_continuous", "maps.multi_hazard_continuous"]),
        ):
            record = json.loads(ap.verified_bytes(ap.signature(ap.PATHS[group + ".manifest"])))
            for role in roles:
                self.assertEqual(ap.provenance(record, ap.PATHS[role]), ap.FILES[role]["sha256"])

    def test_model_substitution(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            copies = {}
            for role in ("flood.manifest", "flood.model", "flood.metrics", "flood.folds"):
                source = ap.PATHS[role]
                copies[role] = folder / source.name
                shutil.copyfile(source, copies[role])
            with patch.dict(ap.ROLES, {p: role for role, p in copies.items()}), \
                    patch.dict(main.MODEL_RUNS, flood=folder), patch.object(main.joblib, "load") as load:
                main.model_files("flood")
                metrics = copies["flood.metrics"]
                metrics.unlink()
                with self.assertRaises(OSError):
                    main.model_files("flood")
                shutil.copyfile(ap.PATHS["landslide.metrics"], metrics)
                with self.assertRaises(OSError):
                    main.model_files("flood")
                shutil.copyfile(ap.PATHS["flood.metrics"], metrics)
                model = copies["flood.model"]
                stamp = ap.signature(model)
                raw = model.read_bytes()
                model.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
                with self.assertRaises(OSError):
                    ap.verified_bytes(stamp)
                self.assertFalse(main.feature_importance("flood")["available"])
                replacement = ap.PATHS["landslide.model"].read_bytes()
                model.write_bytes(replacement)
                manifest = copies["flood.manifest"]
                manifest.write_bytes(manifest.read_bytes().replace(
                    ap.FILES["flood.model"]["sha256"].encode(),
                    hashlib.sha256(replacement).hexdigest().encode()))
                response = main.feature_importance("flood")
                self.assertFalse(response["available"])
                self.assertNotIn(tmp, json.dumps(response))
                load.assert_not_called()

    def test_network_version(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "reproducibility.json"
            raw = ap.PATHS["roads.manifest"].read_bytes()
            path.write_bytes(raw.replace(b'"v1"', b'"v2"'))
            self.assertEqual(json.loads(path.read_bytes())["dataset_version"], "v2")
            with patch.dict(ap.ROLES, {path: "roads.manifest"}), self.assertRaises(OSError):
                ap.signature(path)
