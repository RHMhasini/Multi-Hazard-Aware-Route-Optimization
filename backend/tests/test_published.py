"""Published-artifact integration suite. Run from the project root with unittest."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import io
import json
from pathlib import Path
import socket
import statistics
import tempfile
import threading
from time import perf_counter, sleep
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import geopandas as gpd
import joblib
import numpy as np
import pandas as pd
from PIL import Image
import rasterio
import shapely as sh
import uvicorn

from backend import artifact_paths as artifacts
from backend import main, hazard_map as maps, road_assessment as live, road_network as roads
from backend import research_evidence as evidence
from backend.road_categories import interpret

NETWORK = "/roads/network/"
ASSESS = "/roads/assess"
READY = "/validation/summary"


def body(row):
    return {k: row[k] for k in ("road_id", "dataset_version")}


def representatives():
    # Preserve the selection rule used in STEP 17.4.5.1, including reverse edges.
    with closing(roads.connection(roads.BUNDLE / roads.FILENAME)) as db:
        for status in main.COVERAGE:
            yield from db.execute(
                f"SELECT * FROM {roads.LAYER} WHERE coverage_status=? "
                "ORDER BY length_projected_m DESC LIMIT 3", (status,))
        for status in ("partial", "unknown"):
            yield db.execute(
                f"SELECT * FROM {roads.LAYER} WHERE coverage_status=? AND outside_study_m>0.01 "
                "ORDER BY length_projected_m DESC LIMIT 1", (status,)).fetchone()


class PublishedAPI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        started = perf_counter()
        sock = socket.socket()
        cls.addClassCleanup(sock.close)
        sock.bind(("127.0.0.1", 0))
        cls.address = sock.getsockname()
        cls.base = "http://%s:%s" % cls.address
        server = uvicorn.Server(uvicorn.Config(main.app, log_level="error", access_log=False))
        worker = threading.Thread(target=server.run, kwargs={"sockets": [sock]}, daemon=True)
        worker.start()

        def stop():
            server.should_exit = True
            worker.join(10)
            if worker.is_alive():
                raise RuntimeError("Server failed to shut down")

        cls.addClassCleanup(stop)
        while not server.started:
            if not worker.is_alive() or perf_counter() - started > 20:
                raise RuntimeError("Server failed to start")
            sleep(.01)
        print("Uvicorn startup after imports ms", round(1000 * (perf_counter() - started)))
        artifacts.signature(roads.BUNDLE / roads.FILENAME)
        cls.rows = list(representatives())

    def request(self, path, data=None, expected=200, timed=False):
        start = perf_counter()
        req = Request(self.base + path, data=json.dumps(data).encode() if data else None,
                      headers={"Content-Type": "application/json"})
        try:
            response = urlopen(req, timeout=120)
        except HTTPError as error:
            response = error
        with response:
            raw = response.read()
            if timed:
                print(path, round(1000 * (perf_counter() - start), 2), "ms")
            self.assertEqual(response.code, expected, (path, raw[:150]))
            if expected >= 400:
                for private in (artifacts.SOURCE, main.MAP_RUN, maps.BOUNDARY):
                    self.assertNotIn(str(private).replace("\\", "\\\\").encode(), raw)
            if response.headers.get_content_type() == "image/png":
                return raw
            return json.loads(raw)

    def test_baseline(self):
        self.assertTrue(self.request("/")["message"])
        self.assertEqual(self.request("/health", timed=True), {"status": "ok"})
        paths = self.request("/openapi.json")["paths"]
        expected = {
            "/", "/health", READY, ASSESS, "/roads/summary", "/roads/example",
            "/models/flood", "/models/landslide", "/features/flood", "/features/landslide",
            "/research/stages", "/research/stages/{stage_id}", "/research/evidence/{evidence_id}",
            "/hazards/metadata", "/hazards/study-area", "/hazards/location",
            "/hazards/tiles/{layer}/{z}/{x}/{y}.png",
            *(NETWORK + suffix for suffix in ("metadata", "nearby", "bbox", "detail")),
        }
        self.assertEqual(set(paths), expected)
        for path, operations in paths.items():
            self.assertEqual(set(operations), {"post" if path == ASSESS else "get"})
        for hazard, directory in main.MODEL_RUNS.items():
            result = self.request("/models/" + hazard, timed=True)
            manifest = json.loads((directory / "reproducibility.json").read_bytes())
            self.assertEqual(result["ordered_predictors"], manifest["training"]["ordered_predictors"])
            self.assertEqual(result["selected_model"], main.selected_configuration(manifest)[0])
            folds = pd.read_csv(directory / "spatial_cv_fold_metrics.csv", float_precision="round_trip")
            self.assertEqual(sum(g["outer_folds"] for g in result["results"]), len(folds))
            for group in result["results"]:
                subset = folds[(folds.family == group["family"]) &
                               (folds.configuration == group["configuration"])]
                for metric in main.METRICS:
                    self.assertAlmostEqual(statistics.mean(subset[metric]), group["mean"][metric], 12)
                    self.assertAlmostEqual(statistics.stdev(subset[metric]), group["sample_sd"][metric], 12)
            importance = self.request("/features/" + hazard, timed=True)
            self.assertTrue(importance["available"])
            self.assertEqual(len(importance["features"]), 11)
            stamp = artifacts.signature(directory / (hazard + "_model.joblib"))
            model = joblib.load(io.BytesIO(artifacts.verified_bytes(stamp)))
            self.assertEqual([(i["predictor"], i["importance"]) for i in importance["features"]],
                             list(zip(result["ordered_predictors"], model.feature_importances_, strict=True)))
            self.assertEqual(importance, self.request("/features/" + hazard, timed=True))

        self.assertTrue(self.request(ASSESS, body(self.rows[0]), timed=True)["comparison"]["matches"])
        for path in ("/hazards/metadata", "/roads/summary", NETWORK + "metadata"):
            self.request(path, timed=True)
        for _ in range(2):
            result = self.request(READY, timed=True)
            self.assertEqual(result["passed"], 6, result)
            self.assertTrue(result["ready"], result)
            self.assertEqual(result["passed"], len(result["checks"]))
            self.assertTrue(all(c["check"] and c["status"] == "PASS" for c in result["checks"]))

    def test_boundary_and_tiles(self):
        meta = self.request("/hazards/metadata")
        area = sh.geometry.shape(self.request("/hazards/study-area")["geometry"])
        source = gpd.read_file(maps.BOUNDARY)
        expected = gpd.GeoSeries([source.geometry.union_all()], crs=source.crs).to_crs(4326)[0]
        self.assertTrue(area.is_valid and area.equals(expected))
        for name in maps.LAYERS:
            with rasterio.open(maps.BUNDLE / (name + "_continuous.tif")) as src:
                self.assertEqual(src.crs.to_string(), meta["raster"]["crs"])
                self.assertEqual(list(src.transform)[:6], meta["raster"]["affine"])
            path = f"/hazards/tiles/{name}/10/741/492.png"
            raw = self.request(path, timed=True)
            self.assertEqual(raw, self.request(path, timed=True))
            with Image.open(io.BytesIO(raw)) as image:
                self.assertEqual((image.mode, image.size), ("RGBA", (256, 256)))
                self.assertIsNotNone(image.getbbox())

    def test_concurrency(self):
        def assess(row):
            start = perf_counter()
            result = self.request(ASSESS, body(row))
            self.assertEqual(result["road"]["properties"]["road_id"], row["road_id"])
            self.assertTrue(result["comparison"]["matches"])
            return (perf_counter() - start) * 1000

        for n in (1, 4):
            start = perf_counter()
            with ThreadPoolExecutor(n) as pool:
                times = list(pool.map(assess, self.rows[:9] * 2))
            print("workers, wall ms, median/p95/max ms", n, round((perf_counter()-start)*1000),
                  np.percentile(times, [50, 95, 100]))

    def test_disconnect_during_traversal(self):
        entered, cancelled = threading.Event(), threading.Event()
        original = live.RasterWindows.__getitem__

        def pause_first(windows, index):
            if entered.is_set():
                return original(windows, index)
            entered.set()
            # Only synchronize the test. The actual flag must come from HTTP disconnect.
            windows.disconnected.wait(10)
            try:
                return original(windows, index)
            except live.HTTPException as exc:
                if exc.status_code == 499:
                    cancelled.set()
                raise

        with patch.object(live.RasterWindows, "__getitem__", pause_first):
            with socket.create_connection(self.address, timeout=5) as client:
                payload = json.dumps(body(self.rows[0])).encode()
                client.sendall((f"POST {ASSESS} HTTP/1.1\r\nHost: localhost\r\n"
                                f"Content-Type: application/json\r\nContent-Length: {len(payload)}"
                                "\r\n\r\n").encode() + payload)
                self.assertTrue(entered.wait(10))
                self.assertTrue(self.request(ASSESS, body(self.rows[3]))["comparison"]["matches"])
            self.assertTrue(cancelled.wait(5))
            self.assertEqual(self.request("/health")["status"], "ok")

    def test_evidence(self):
        stages = self.request("/research/stages")["stages"]
        self.assertEqual([s["id"] for s in stages], list(evidence.STAGES))
        self.assertEqual(len(evidence.EVIDENCE), 43)
        for stage in stages:
            for item in self.request("/research/stages/" + stage["id"])["evidence"]:
                output = self.request("/research/evidence/" + item["id"])
                if item["kind"] == "table":
                    self.assertTrue(output["rows"])
                else:
                    Image.open(io.BytesIO(output)).verify()

    def test_faults_and_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            boundary = root / "boundary.gpkg"
            with patch.object(maps, "BOUNDARY", boundary):
                for state in ("missing", "corrupt"):
                    if state == "corrupt":
                        boundary.write_bytes(b"bad boundary")
                    self.assertFalse(self.request(READY)["ready"])
                    self.request("/hazards/metadata", expected=503)
                    self.request(ASSESS, body(self.rows[0]), 503)
                    self.assertEqual(self.request("/health")["status"], "ok")
            with patch.object(roads, "BUNDLE", root):
                self.assertFalse(self.request(READY)["ready"])
                self.request(NETWORK + "metadata", expected=503)
            with patch.object(evidence, "NOTEBOOKS", root):
                self.assertFalse(self.request(READY)["ready"])
            with patch.dict(main.MODEL_RUNS, flood=root):
                self.assertFalse(self.request(READY)["ready"])
            record = json.loads((main.MAP_RUN / "reproducibility.json").read_bytes())
            key = artifacts.historical_key(record, "flood.metrics")
            self.assertIn(key, record["input_sha256"])
            record["input_sha256"][key] = "0" * 64
            (root / "reproducibility.json").write_text(json.dumps(record))
            with patch.object(main, "MAP_RUN", root):
                self.request("/models/flood", expected=503)
                self.assertFalse(self.request(READY)["ready"])
        self.assertTrue(self.request(READY)["ready"])

    def test_invalid(self):
        for path in ["/hazards/location?lon=181&lat=0", "/hazards/tiles/flood/7/0/0.png",
                     NETWORK + "detail?road_id=", NETWORK + "nearby?lon=0&lat=0&radius_m=501",
                     NETWORK + "bbox?west=1&east=0&south=0&north=1",
                     NETWORK + "bbox?west=0&east=.01&south=0&north=.01&limit=1501",
                     NETWORK + "nearby?lon=0&lat=0&limit=101", "/roads/example?coverage_status=bad"]:
            self.request(path, expected=422)
        self.request(NETWORK + "detail?road_id=missing", expected=404)
        self.request(ASSESS, dict(body(self.rows[0]), road_id="missing"), 404)
        self.request(ASSESS, dict(body(self.rows[0]), dataset_version="v2"), 422)
        self.request(ASSESS, {"road_id": self.rows[0]["road_id"]}, 422)

    def test_live_and_published(self):
        self.assertEqual(len(self.rows), 11)
        study = gpd.read_file(maps.BOUNDARY).geometry.union_all()
        arrays = []
        for layer in maps.LAYERS:
            with rasterio.open(maps.BUNDLE / (layer + "_continuous.tif")) as src:
                arrays.append(src.read(1, masked=True))
        for row in self.rows:
            with self.subTest(road_id=row["road_id"]):
                detail = self.request(NETWORK + "detail?road_id=" + row["road_id"])["properties"]
                result = self.request(ASSESS, body(row), timed=True)
                self.assertEqual(result["road"]["properties"]["dataset_version"], row["dataset_version"])
                self.assertTrue({"calculation", "request"} <= result["timing_ms"].keys())
                for field in main.ID_FIELDS:
                    self.assertEqual(detail[field], row[field])
                    self.assertEqual(result["road"]["properties"][field], row[field])
                self.assertTrue(result["comparison"]["matches"])
                actual = result["live_assessment"]
                for field, value in interpret(row).items():
                    self.assertEqual(actual[field], value)
                    self.assertEqual(result["published_assessment"][field], value)
                    self.assertEqual(detail["published_assessment"][field], value)
                for key in roads.ASSESSMENT_FIELDS:
                    self.assertEqual(detail["published_assessment"][key], row[key])
                    self.assertEqual(result["published_assessment"][key], row[key])
                line = sh.transform(sh.geometry.shape(result["road"]["geometry"]),
                                    live.PROJECT.transform, interleaved=False)
                clip = line.intersection(study)
                cells = {}
                if not clip.is_empty:
                    x, y, east, north = clip.bounds
                    r, c = src.index(x, north)
                    end_r, end_c = src.index(east, y)
                    rr, cc = np.mgrid[max(0,r):min(src.height,end_r+1), max(0,c):min(src.width,end_c+1)]
                    xx, yy = src.transform @ (cc, rr)
                    dx, dy = src.res
                    boxes = sh.box(xx, yy-dy, xx+dx, yy)
                    lengths = sh.length(sh.intersection(boxes, clip))
                    for i, j in zip(*np.where(lengths > 0)):
                        cells[rr[i,j], cc[i,j]] = lengths[i,j]
                valid = [k for k in cells if not arrays[0].mask[k]]
                length = sum(cells[k] for k in valid)
                diagnostics = result["intersection_diagnostics"]
                self.assertEqual(diagnostics["unique_valid_cells"], len(valid))
                self.assertEqual(diagnostics["unique_in_grid_cells"], len(cells))
                self.assertEqual(diagnostics["unique_masked_cells"], len(cells) - len(valid))
                portions = (line.length, length, clip.length-length, line.length-clip.length)
                tol = live.kernel.absolute_tol_m + live.kernel.relative_tol * line.length
                for key, expected in zip(live.LENGTH_FIELDS, portions, strict=True):
                    self.assertAlmostEqual(actual[key], expected, delta=tol)
                    self.assertAlmostEqual(actual[key], row[key], delta=tol)
                self.assertEqual(actual["coverage_status"], row["coverage_status"])
                self.assertAlmostEqual(actual["valid_length_fraction"], row["valid_length_fraction"],
                                       delta=tol/line.length)
                for key, band in zip(main.SCORE_FIELDS, arrays, strict=True):
                    self.assertEqual(actual[key], max((float(band[k]) for k in valid), default=None))
                    self.assertEqual(actual[key], row[key])

    def test_locations(self):
        # Coordinates selected from the original grid and boundary in STEP 17.4.5.1.
        for lon, lat, status in [(80.65164185288731, 6.709289142140273, "valid"),
                                 (80.82110790353377, 6.4759915390478575, "unknown_in_study"),
                                 (0, 0, "outside_study")]:
            result = self.request(f"/hazards/location?lon={lon}&lat={lat}")
            self.assertEqual(result["status"], status)
            for name in maps.LAYERS:
                expected = None
                if status == "valid":
                    with rasterio.open(maps.BUNDLE / (name + "_continuous.tif")) as src:
                        expected = float(next(src.sample([live.PROJECT.transform(lon, lat)]))[0])
                self.assertEqual(result["scores"][name], expected)

    def test_network(self):
        summary = self.request("/roads/summary", timed=True)
        network = self.request(NETWORK + "metadata")
        record = json.loads((roads.BUNDLE / "reproducibility.json").read_bytes())
        self.assertEqual(network["directed_edges"], record["directed_edges"])
        self.assertEqual(network["dataset_version"], "v1")
        self.assertEqual(summary["coverage_counts"], record["coverage_counts"])
        for status in main.COVERAGE:
            example = self.request("/roads/example?coverage_status=" + status)
            self.assertEqual(status, example["coverage_status"])
            for field, value in interpret(example).items():
                self.assertEqual(example[field], value)
            for key in main.SCORE_FIELDS:
                self.assertEqual(example[key] is None, status == "unknown")
        near = NETWORK + "nearby?lon=80.2116326&lat=7.2420527&radius_m=150"
        features = self.request(near, timed=True)["features"]
        distances = [f["properties"]["distance_m"] for f in features]
        self.assertTrue(distances and distances == sorted(distances) and max(distances) <= 150)
        self.assertEqual(self.request(near + "&limit=1")["status"], "narrow_search")

    def test_stale_input_rejected(self):
        # Change only the observed boundary signature after the real calculation.
        original = live.calculate
        stamp = maps.file_stamp
        finished = threading.Event()

        def track(*args):
            result = original(*args)
            finished.set()
            return result

        def simulate(path):
            signature = stamp(path)
            if finished.is_set() and path == maps.BOUNDARY:
                return (*signature[:-1], signature[-1] + 1)
            return signature

        with patch.object(live, "calculate", track), patch.object(maps, "file_stamp", simulate):
            self.request(ASSESS, body(self.rows[0]), 503)
            self.assertTrue(finished.is_set())
        self.assertTrue(self.request(ASSESS, body(self.rows[0]))["comparison"]["matches"])

    def test_viewports(self):
        for box in ("west=80.21&south=7.20&north=7.20001&east=80.26",
                    "west=80.24&south=7.20&north=7.20001&east=80.29",
                    "west=80.21&east=80.21001&south=7.1&north=7.15"):
            path = NETWORK + "bbox?" + box
            self.assertEqual(self.request(path)["status"], "ok")
            self.assertEqual(self.request(path + "000001")["status"], "zoom_in")
        path = NETWORK + "bbox?west=80.2086326&east=80.2146326&south=7.2390527&north=7.2450527"
        features = self.request(path, timed=True)["features"]
        extent = sh.box(80.2086326, 7.2390527, 80.2146326, 7.2450527)
        self.assertTrue(features and all(sh.geometry.shape(f["geometry"]).intersects(extent)
                                         for f in features))
        dense = self.request(path + "&limit=1")
        self.assertEqual(dense["status"], "zoom_in")
        self.assertFalse(dense["features"])
