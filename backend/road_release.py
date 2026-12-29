"""Verify the optional batch delivery separately from the 19 V1 runtime files."""

from hashlib import sha256
import json

from backend import artifact_paths as artifacts
from backend.artifact_hash import checksum
from backend.road_categories import DIRECTORY, FIELDS

# This source pin authenticates the manifest before it can name any payload.
MANIFEST_SHA256 = "f1733d88599d7b3688f91fe69117cdb479324b51485641992805bc4fd8fc3caf"
ROOT = artifacts.PATHS["roads.manifest"].parents[4] / DIRECTORY


def installed():
    # Fail closed for redirected components, including dangling links.
    try:
        artifacts.inspect_path(ROOT, directory=True)
    except FileNotFoundError:
        return False
    return True


REQUIRED = installed()


def delivery(original_fields):
    """Legacy V1-only installations still serve classifications from verified scores."""
    if not installed():
        artifacts.check(not REQUIRED)
        return None
    path = ROOT / "reproducibility.json"
    stamp = artifacts.inspect_path(path)
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    artifacts.check(sha256(raw).hexdigest() == MANIFEST_SHA256)
    record = json.loads(raw)
    artifacts.check(record["integration_fields"] == [*original_fields, *FIELDS])
    for role, entry in record["sources"].items():
        artifacts.check(entry["sha256"] == artifacts.FILES[role]["sha256"])
    stamps = [stamp]
    for entry in record["outputs"]:
        signature = artifacts.inspect_path(ROOT / entry["filename"])
        artifacts.check(signature[1] == entry["size_bytes"] and checksum(signature) == entry["sha256"])
        stamps.append(signature)
    artifacts.check(all(artifacts.inspect_path(sig[0]) == sig for sig in stamps))
    return {key: record[key] for key in ("component01_release", "integration_fields",
                                         "category_counts", "high_thresholds")}
