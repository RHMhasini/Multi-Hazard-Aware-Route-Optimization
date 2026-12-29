from io import BytesIO
from functools import lru_cache
from backend import artifact_paths as artifacts
from backend.road_categories import interpret
from backend.road_release import delivery
from typing import Literal
import json
import logging
import math

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from backend import hazard_map, research_evidence, road_assessment, road_network
from backend.artifact_hash import checksum

app = FastAPI(title="Multi-Hazard Susceptibility API", version="0.1.0")
app.include_router(research_evidence.router)
app.include_router(hazard_map.router)
app.include_router(road_network.router)
app.include_router(road_assessment.router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173", "http://127.0.0.1:5173",
        "http://localhost:4173", "http://127.0.0.1:4173",
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
)

MODEL_RUNS = {hazard: artifacts.PATHS[hazard + ".manifest"].parent
              for hazard in ("flood", "landslide")}
MAP_RUN = artifacts.PATHS["maps.manifest"].parent
ROAD_RUN = artifacts.PATHS["roads.manifest"].parent
METRICS = ("Accuracy", "Precision", "Recall", "F1", "ROC_AUC")
ID_FIELDS = ("road_id", "segment_id", "source", "target", "edge_key")
LENGTH_FIELDS = ("length_geodesic_m", "length_projected_m", "valid_in_study_m",
                 "unknown_in_study_m", "outside_study_m")
SCORE_FIELDS = ("flood_score", "landslide_score", "combined_score")
ROAD_FIELDS = (*ID_FIELDS, "dataset_version", *LENGTH_FIELDS, "valid_length_fraction",
               "coverage_status", *SCORE_FIELDS)
COVERAGE = ("full", "partial", "unknown")
LOG = logging.getLogger(__name__)


class ArtifactError(ValueError):
    """A published research artifact is missing or inconsistent."""


def require(condition, message):
    if not condition:
        raise ArtifactError(message)


file_signature = artifacts.inspect_path


def unchanged(signatures):
    require(all(artifacts.signature(sig[0]) == sig for sig in signatures),
            "The research bundle changed during verification. Retry the request.")


def verify_digest(signature, digest, size=None):
    require((size is None or signature[1] == size) and checksum(signature) == digest,
            f"Size or SHA-256 mismatch: {signature[0].name}.")


def manifest(signature):
    def finite_number(token):
        value = float(token)
        require(math.isfinite(value), f"Nonfinite number in {signature[0].name}.")
        return value

    return json.loads(artifacts.verified_bytes(signature), parse_float=finite_number,
                      parse_constant=finite_number)


def artifact_request(loader, *args):
    try:
        return loader(*args)
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as exc:
        LOG.warning("Research artifact unavailable: %s", exc)
        detail = (str(exc) if isinstance(exc, ArtifactError)
                  else "A final research artifact could not be read or has an invalid schema.")
        raise HTTPException(status_code=503, detail=detail) from exc


def model_files(hazard):
    run = MODEL_RUNS[hazard]
    return tuple(artifacts.signature(run / name) for name in (
        "reproducibility.json", "spatial_cv_fold_metrics.csv", "outer_folds.csv",
        f"{hazard}_model.joblib")) + (artifacts.signature(MAP_RUN / "reproducibility.json"),)


def selected_configuration(record):
    training = record["training"]
    return (record.get("model_family", training.get("family")),
            record.get("predictor_configuration", training.get("configuration")))


@lru_cache(maxsize=8)
def read_model_summary(hazard, signatures):
    record_sig, metrics_sig, folds_sig, estimator_sig, mapping_sig = signatures
    record = manifest(record_sig)
    require(record["hazard"] == hazard, f"Unexpected model hazard: {hazard}.")
    verify_digest(folds_sig, record["fold_assignment_sha256"])
    verify_digest(estimator_sig, record["model_sha256"])
    recorded_metrics_hash = record.get("artifact_sha256", {}).get(metrics_sig[0].name)
    if recorded_metrics_hash is not None:
        verify_digest(metrics_sig, recorded_metrics_hash)
    # Notebook 07 records both primary CSVs, including the flood file for
    # which the original training manifest has no per-file digest.
    mapping = manifest(mapping_sig)
    for stamp in (record_sig, metrics_sig, folds_sig, estimator_sig):
        verify_digest(stamp, artifacts.provenance(mapping, stamp[0]))
    reference = mapping["models"][hazard]
    verify_digest(record_sig, reference["reproducibility_record_sha256"])
    verify_digest(estimator_sig, reference["model_sha256"])

    # Group primary outer folds by the same family and configuration used in training.
    folds = pd.read_csv(metrics_sig[0], float_precision="round_trip")
    keys = ["family", "configuration", "fold"]
    require(set([*keys, *METRICS]) <= set(folds.columns) and not folds.empty
            and folds[keys].notna().all().all() and not folds.duplicated(keys).any(),
            f"Invalid primary fold metric schema for {hazard}.")
    values = folds[list(METRICS)].to_numpy(dtype=float)
    require(np.isfinite(values).all() and ((values >= 0) & (values <= 1)).all(),
            f"Invalid primary fold metrics for {hazard}.")
    selected_family, selected_config = selected_configuration(record)
    outer = int(record["outer_folds"])
    require(outer >= 2, "Sample variability requires at least two outer folds.")
    results = []
    for (family, configuration), group in folds.groupby(keys[:2], sort=False):
        require(set(group["fold"]) == set(range(1, outer + 1)),
                f"Incomplete primary outer folds: {family} / {configuration}.")
        mean = group[list(METRICS)].mean()
        sd = group[list(METRICS)].std(ddof=1)
        selected = (family, configuration) == (selected_family, selected_config)
        if selected:
            for metric in METRICS:
                require(math.isclose(mean[metric], record["spatial_cv_mean"][metric], rel_tol=0, abs_tol=1e-12)
                        and math.isclose(sd[metric], record["spatial_cv_sample_sd"][metric], rel_tol=0, abs_tol=1e-12),
                        f"Selected fold statistics differ from the manifest: {metric}.")
        results.append({"family": family, "configuration": configuration, "outer_folds": len(group),
                        "selected": selected, "mean": mean.to_dict(), "sample_sd": sd.to_dict()})
    selected = next((row for row in results if row["selected"]), None)
    require(selected is not None, "The published configuration has no primary comparison rows.")
    training = record["training"]
    order = training["ordered_predictors"]
    threshold = float(record.get("threshold", training.get("threshold")))
    cohort_size = int(training["training_rows"])
    require(order and len(order) == len(set(order)) and cohort_size > 0 and 0 <= threshold <= 1,
            "Invalid predictor order, threshold or cohort size.")
    assigned = pd.read_csv(folds_sig[0], usecols=["sample_id", "outer_fold"],
                           dtype={"sample_id": str})
    require(len(assigned) == cohort_size and assigned.sample_id.notna().all()
            and assigned.sample_id.is_unique and set(assigned.outer_fold) == set(range(1, outer + 1)),
            "Fold assignments do not reconcile with the published cohort.")
    unchanged(signatures)
    return {
        "hazard": hazard, "selected_model": selected_family, "predictor_configuration": selected_config,
        "ordered_predictors": order, "cohort_size": cohort_size,
        "cv_design": {"outer_folds": outer, "inner_folds": int(record["inner_folds"]),
                      "block_size_m": int(record["block_size_m"]), "guard_m": int(record["guard_m"]),
                      "seed": int(record["seed"]), "polygon_purge": record.get("polygon_purge")},
        "evaluation": {"scope": "primary outer spatial cross-validation",
                       "comparison_excludes_sensitivity_experiments": True,
                       "selected": selected,
                       "interpretation": "Exploratory spatial CV on development data."},
        "final_fit": {"scope": "full eligible cohort", "training_rows": cohort_size,
                      "threshold": threshold, "preset": training["preset"],
                      "preset_parameters": training["preset_parameters"]},
        "results": results,
    }


def model_summary(hazard):
    return read_model_summary(hazard, model_files(hazard))


@lru_cache(maxsize=8)
def read_importance(hazard, signatures):
    record_sig, _, _, model_sig, _ = signatures
    record = manifest(record_sig)
    summary = read_model_summary(hazard, signatures)
    verify_digest(model_sig, record["model_sha256"])
    # Load only the fixed, trusted local publication after verifying its digest.
    estimator = joblib.load(BytesIO(artifacts.verified_bytes(model_sig)))
    order = summary["ordered_predictors"]
    family = summary["selected_model"]
    native_order = order
    if family == "LightGBM" and type(estimator).__name__ == "LGBMClassifier":
        require(estimator.importance_type == "split", "Expected LightGBM split-count importance.")
        native_order = record["training"].get("native_feature_names", [p.replace(" ", "_") for p in order])
        method, units = "LightGBM split-count importance", "splits"
    elif family == "Random Forest" and type(estimator).__name__ == "RandomForestClassifier":
        method, units = "Random Forest impurity-based importance", "relative contribution"
    else:
        raise ArtifactError("Native importance is unavailable for the published estimator type.")
    values = np.asarray(estimator.feature_importances_, dtype=float)
    require(len(order) == 11 and list(estimator.feature_names_in_) == native_order
            and values.shape == (len(order),) and np.isfinite(values).all() and (values >= 0).all(),
            "Native importance does not match the published predictor order.")
    unchanged(signatures)
    return {"hazard": hazard, "available": True, "method": method, "units": units,
            "scope": "final full-cohort estimator",
            "features": [{"predictor": name, "importance": int(value) if units == "splits" else float(value)}
                         for name, value in zip(order, values, strict=True)]}


@app.get("/")
def root():
    return {"message": "Multi-Hazard Susceptibility API is running"}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/models/flood")
def flood_model_summary():
    return artifact_request(model_summary, "flood")


@app.get("/models/landslide")
def landslide_model_summary():
    return artifact_request(model_summary, "landslide")


def feature_importance(hazard):
    try:
        return read_importance(hazard, model_files(hazard))
    except Exception as exc:
        LOG.warning("Native importance unavailable for %s: %s", hazard, exc)
        reason = str(exc) if isinstance(exc, ArtifactError) else "The published estimator could not be read."
        return {"hazard": hazard, "available": False, "reason": reason, "features": []}


@app.get("/features/flood")
def flood_feature_importance():
    return feature_importance("flood")


@app.get("/features/landslide")
def landslide_feature_importance():
    return feature_importance("landslide")


def road_files():
    return tuple(artifacts.signature(ROAD_RUN / name) for name in (
        "reproducibility.json", "component03_road_susceptibility_v1.csv",
        "road_susceptibility_v1.gpkg"))


@lru_cache(maxsize=4)
def read_road_bundle(signatures):
    record_sig, csv_sig, geometry_sig = signatures
    record = manifest(record_sig)
    entries = {entry["filename"]: entry for entry in record["outputs"]}
    for sig in (csv_sig, geometry_sig):
        entry = entries[sig[0].name]
        verify_digest(sig, entry["sha256"], entry["size_bytes"])
    require(record["dataset_version"] == "v1" and tuple(record["integration_fields"]) == ROAD_FIELDS,
            "Unexpected V1 road integration schema.")

    # Aggregate in chunks and retain only small summaries and deterministic examples.
    counts = dict.fromkeys(COVERAGE, 0)
    length_fields = LENGTH_FIELDS[1:]
    lengths = dict.fromkeys(length_fields, 0.0)
    examples, score_batches, road_ids, edge_keys = {}, [], set(), set()
    string_fields = (*ID_FIELDS, "dataset_version", "coverage_status")
    for rows in pd.read_csv(csv_sig[0], chunksize=50_000, float_precision="round_trip",
                            dtype={name: str for name in string_fields}, keep_default_na=False,
                            na_values={name: [""] for name in SCORE_FIELDS}):
        require(tuple(rows.columns) == ROAD_FIELDS and rows.dataset_version.eq("v1").all()
                and rows[list(string_fields)].apply(lambda s: s.str.strip().ne("").all()).all(),
                "Invalid V1 CSV schema, version or identifier.")
        ids = set(rows.road_id)
        keys = set(rows[["source", "target", "edge_key"]].itertuples(index=False, name=None))
        require(len(ids) == len(keys) == len(rows) and not (ids & road_ids or keys & edge_keys),
                "Duplicate V1 road ID or directed edge key.")
        road_ids.update(ids)
        edge_keys.update(keys)

        # Validate length conservation and null scores before counting or aggregating.
        length_data = rows[list(LENGTH_FIELDS)].to_numpy(dtype=float)
        geodesic, total, valid, unknown, outside = length_data.T
        require(np.isfinite(length_data).all() and (length_data >= 0).all()
                and (geodesic > 0).all() and (total > 0).all(), "Invalid V1 edge lengths.")
        tolerance = record["absolute_length_tolerance_m"] + record["relative_length_tolerance"] * total
        scored = valid > 0
        status = np.where(~scored, "unknown", np.where(unknown + outside <= tolerance, "full", "partial"))
        require((np.abs(valid + unknown + outside - total) <= tolerance).all()
                and np.array_equal(rows.valid_length_fraction, np.minimum(valid / total, 1))
                and np.array_equal(rows.coverage_status, status), "Invalid road coverage or length accounting.")
        scores = rows[list(SCORE_FIELDS)].to_numpy(dtype=float)
        known = scores[scored]
        require(np.isnan(scores[~scored]).all() and np.isfinite(known).all()
                and ((known >= 0) & (known <= 1)).all()
                and np.array_equal(known[:, 2], np.maximum(known[:, 0], known[:, 1])),
                "Invalid road scores or unknown coverage is not null.")
        score_batches.append(known)
        for name in length_fields:
            lengths[name] += float(rows[name].sum())

        for kind, group in rows.groupby("coverage_status"):
            counts[kind] += len(group)
            example = group.sort_values("road_id").iloc[0].to_dict()
            if kind not in examples or example["road_id"] < examples[kind]["road_id"]:
                for name in SCORE_FIELDS:
                    if pd.isna(example[name]):
                        example[name] = None
                example.update(interpret(example))
                examples[kind] = example

    total_edges = len(road_ids)
    require(total_edges > 0 and total_edges == record["directed_edges"]
            and counts == record["coverage_counts"], "V1 CSV counts differ from the manifest.")
    scored_edges = counts["full"] + counts["partial"]
    scored_values = np.concatenate(score_batches)
    projected_m = lengths["length_projected_m"]
    unchanged(signatures)
    summary = {
        "dataset_version": record["dataset_version"], "total_edges": total_edges,
        "scored_edges": scored_edges, "coverage_counts": counts,
        "edge_coverage_percent": 100 * scored_edges / total_edges,
        "lengths_m": lengths,
        "projected_length_coverage_percent": 100 * lengths["valid_in_study_m"] / projected_m,
        "unknown_in_study_length_percent": 100 * lengths["unknown_in_study_m"] / projected_m,
        "outside_study_length_percent": 100 * lengths["outside_study_m"] / projected_m,
        "score_statistics": {
            name: ({"min": float(column.min()), "mean": float(column.mean()),
                    "median": float(np.median(column)), "max": float(column.max())}
                   if len(column) else None)
            for name, column in zip(SCORE_FIELDS, scored_values.T, strict=True)
        },
        "score_statistics_scope": "Scored directed edges only",
        "integration_fields": list(ROAD_FIELDS),
        "interpretation": "Partial scores describe the valid portion of an edge. Unknown scores are null.",
    }
    return summary, examples


def road_bundle():
    summary, examples = read_road_bundle(road_files())
    release = delivery(ROAD_FIELDS)
    return {**summary, "enhanced_publication": release}, examples


@app.get("/roads/summary")
def get_road_integration_summary():
    summary, _ = artifact_request(road_bundle)
    return summary


@app.get("/roads/example")
def get_road_example(coverage_status: Literal["full", "partial", "unknown"] = "full"):
    _, examples = artifact_request(road_bundle)
    if coverage_status not in examples:
        raise HTTPException(status_code=404, detail=f"No V1 road with {coverage_status} coverage.")
    return examples[coverage_status]


def verify_mapping_handoff():
    path = MAP_RUN / "reproducibility.json"
    signature = artifacts.signature(path)
    record = manifest(signature)
    entries = {entry["filename"]: entry for entry in record["outputs"]}
    expected = {f"{hazard}_{kind}.tif" for hazard in ("flood", "landslide", "multi_hazard")
                for kind in ("continuous", "classified")}
    require(set(entries) == expected and len(record["outputs"]) == len(expected),
            "The mapping bundle does not describe all six published rasters.")
    checked = [signature]
    for name in expected:
        entry = entries[name]
        checked.append(artifacts.signature(MAP_RUN / name))
        verify_digest(checked[-1], entry["sha256"], entry["size_bytes"])
    for hazard in MODEL_RUNS:
        record_sig, _, _, model_sig, _ = model_files(hazard)
        checked.extend((model_sig, record_sig))
        reference = record["models"][hazard]
        require(reference["model"] == artifacts.FILES[hazard + ".model"]["path"]
                and reference["reproducibility_record"] == artifacts.FILES[hazard + ".manifest"]["path"],
                f"The mapping manifest references a different {hazard} bundle.")
        verify_digest(model_sig, reference["model_sha256"])
        verify_digest(record_sig, reference["reproducibility_record_sha256"])
    checked.append(road_files()[0])
    road = manifest(checked[-1])
    require(artifacts.provenance(road, path) == checksum(signature)
            and road["common_mask_sha256"] == record["validity"]["common_mask_sha256"],
            "The road bundle does not reference the current mapping manifest and valid mask.")
    for name in record["notebook_08_primary_inputs"] + ["multi_hazard_continuous.tif"]:
        require(artifacts.provenance(road, MAP_RUN / name) == entries[name]["sha256"],
                f"Road raster provenance mismatch: {name}.")
    unchanged(checked)


def verify_live_dependencies():
    with road_network.publication() as (signatures, metadata):
        manifest_sig, _, gpkg_sig = road_files()
        require(signatures == (manifest_sig, gpkg_sig),
                "Road services use different publications.")
        with road_assessment.INITIALIZE_MAPS:
            bundle = hazard_map.current_bundle()
        require(bundle["stamps"][0] == artifacts.signature(MAP_RUN / "reproducibility.json"),
                "Map services use different publications.")
        road_assessment.verify_inputs(signatures[0], bundle)
        with road_network.INDEX_LOCK:
            road_network.road_ids(signatures[1], metadata["directed_edges"])
        hazard_map.stamps_match(bundle["stamps"])


@lru_cache(maxsize=1)
def verify_evidence_files(signatures):
    evidence = research_evidence
    require(json.loads(signatures[0][0].read_bytes()) == evidence.CATALOGUE and bool(evidence.EVIDENCE),
            "The research catalogue differs from the loaded version.")
    for item in evidence.EVIDENCE:
        evidence.research_evidence(item)
    require(all(file_signature(sig[0]) == sig for sig in signatures),
            "Saved evidence changed during verification.")


def verify_evidence():
    evidence = research_evidence
    files = [evidence.BACKEND / "research_catalogue.json",
             *(evidence.NOTEBOOKS / stage["notebook"] for stage in evidence.CATALOGUE)]
    verify_evidence_files(tuple(map(file_signature, files)))


@app.get("/validation/summary")
def get_validation_summary():
    checks = (
        ("Flood model and primary outer folds", lambda: read_importance("flood", model_files("flood"))),
        ("Landslide model and primary outer folds", lambda: read_importance("landslide", model_files("landslide"))),
        ("Published V1 road bundle and coverage", road_bundle),
        ("Published maps and V1 mapping provenance", verify_mapping_handoff),
        ("Authoritative boundary, native grids and live V1 network", verify_live_dependencies),
        ("Saved research evidence", verify_evidence),
    )
    results = []
    for name, verify in checks:
        try:
            artifact_request(verify)
        except HTTPException as exc:
            results.append({"check": name, "status": "FAIL", "detail": exc.detail})
        except Exception:
            # Malformed files and estimator loader errors must fail closed.
            LOG.exception("Readiness failed for %s", name)
            results.append({"check": name, "status": "FAIL", "detail": "Artifact verification failed."})
        else:
            results.append({"check": name, "status": "PASS"})
    passed = sum(row["status"] == "PASS" for row in results)
    return {"ready": passed == len(results), "passed": passed, "total": len(results),
            "checks": results, "scope": "Published artifact integrity and integration consistency"}
