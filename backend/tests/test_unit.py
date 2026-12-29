"""Lightweight checks. No published data or network access required."""

from pathlib import Path
import sqlite3
import tempfile
from threading import Event
import unittest

from fastapi import HTTPException

from backend import main, road_assessment as live, road_network as roads


class OperationalTests(unittest.TestCase):
    def test_decimal_limits(self):
        for low, exact in [(80.21, 80.26), (80.24, 80.29), (7.1, 7.15),
                           (-80.26, -80.21), (-7.15, -7.1)]:
            with self.subTest(low=low):
                self.assertFalse(roads.oversized(low, exact - 1e-10))
                self.assertFalse(roads.oversized(low, exact))
                self.assertTrue(roads.oversized(low, exact + 1e-10))

    def test_candidate_budget_before_geometry(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "dense.sqlite"
            db = sqlite3.connect(path)
            try:
                db.execute(f"CREATE TABLE {roads.INDEX}(id,minx,maxx,miny,maxy)")
                db.executemany(f"INSERT INTO {roads.INDEX} VALUES (?,0,1,0,1)",
                               ((i,) for i in range(roads.MAX_CANDIDATES + 1)))
                db.commit()
            finally:
                db.close()
            self.assertIsNone(roads.candidates(path, (0, 0, 1, 1)))

    def test_hash_cache_invalidated(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "input"
            path.write_bytes(b"original")
            sig = main.file_signature(path)
            expected = main.checksum(sig)
            main.verify_digest(sig, expected)
            path.write_bytes(b"changed")
            with self.assertRaises(main.ArtifactError):
                main.verify_digest(main.file_signature(path), expected)

    def test_cancel_is_request_local(self):
        stopped = Event()
        stopped.set()
        with self.assertRaises(HTTPException) as error:
            live.checkpoint(stopped)
        self.assertEqual(error.exception.status_code, 499)
        live.checkpoint(Event())

    def test_null_is_not_zero(self):
        row = {key: 0.0 for key in live.LENGTH_FIELDS}
        row.update(length_projected_m=1.0, unknown_in_study_m=1.0,
                   valid_length_fraction=0.0, coverage_status="unknown")
        row.update(dict.fromkeys(live.SCORE_FIELDS))
        self.assertTrue(live.compare(row, row)["matches"])
        self.assertFalse(live.compare(row, dict(row, flood_score=0.0))["matches"])
