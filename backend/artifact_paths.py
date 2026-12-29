"""Process-wide V1 locations. Historical Windows keys are data, never I/O paths."""

from hashlib import sha256
import json
import os
from pathlib import Path, PureWindowsPath
import stat

from backend.artifact_hash import checksum

SOURCE = Path(__file__).resolve().parents[1]
INVENTORY_SHA256 = "0efbddc8afeb0979aff234321e83f576f6a000dfa742859380221e8ca09f2fe2"


def check(condition):
    if not condition:
        raise OSError("Invalid or unavailable V1 artifact.")


def inspect_path(path, *, directory=False):
    """Inspect every component before following any descendant."""
    for parent in reversed(path.parents):
        info = parent.lstat()
        check(stat.S_ISDIR(info.st_mode) and not redirected(info))
    info = path.lstat()
    check(not redirected(info))
    if directory:
        check(stat.S_ISDIR(info.st_mode))
    else:
        check(stat.S_ISREG(info.st_mode) and info.st_nlink == 1)
    return path, info.st_size, info.st_mtime_ns, info.st_ctime_ns, info.st_ino


def redirected(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def explicit(value, *, directory):
    path = Path(value)
    check(path.is_absolute() and ".." not in path.parts and "\0" not in value)
    if os.name == "nt":
        import ctypes
        check(len(path.drive) == 2 and path.drive[0].isalpha() and path.drive[1] == ":")
        check(all(not part.endswith((" ", ".")) and ":" not in part and
                  not PureWindowsPath(part).is_reserved() for part in path.parts[1:]))
        check(ctypes.windll.kernel32.GetDriveTypeW(path.anchor) in (2, 3, 6))
    inspect_path(path, directory=directory)
    return path


def locations(env, source=SOURCE):
    try:
        configured = "C01_ARTIFACT_ROOT" in env
        root = explicit(env["C01_ARTIFACT_ROOT"], directory=True) if configured else source
        paths = {role: root / entry["path"] for role, entry in FILES.items()}
        check(all(path.is_relative_to(root) and ".." not in path.parts for path in paths.values()))
        if "C01_STUDY_BOUNDARY" in env:
            paths["boundary"] = explicit(env["C01_STUDY_BOUNDARY"], directory=False)
        elif not configured:
            paths["boundary"] = source.parent / FILES["boundary"]["path"]
        check(len(set(paths.values())) == len(FILES))
        return paths
    except (OSError, ValueError, TypeError):
        raise RuntimeError("Invalid C01 artifact configuration.") from None


def inventory():
    path = Path(__file__).with_name("v1_artifact_inventory.json")
    inspect_path(path)
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    check(sha256(raw).hexdigest() == INVENTORY_SHA256)
    return json.loads(raw)["files"]


FILES = inventory()
PATHS = locations(os.environ)
ROLES = {path: role for role, path in PATHS.items()}


def signature(path):
    check(path in ROLES)
    entry = FILES[ROLES[path]]
    stamp = inspect_path(path)
    check(stamp[1] == entry["bytes"] and checksum(stamp) == entry["sha256"])
    return stamp


def verified_bytes(stamp):
    """Bind parsing and deserialization to independently authenticated bytes."""
    path = stamp[0]
    check(signature(path) == stamp)
    raw = path.read_bytes()
    check(sha256(raw).hexdigest() == FILES[ROLES[path]]["sha256"])
    check(inspect_path(path) == stamp)
    return raw


def historical_key(record, role):
    expected = FILES[role]["historical_key"]
    matches = [key for key in record["input_sha256"]
               if sha256(str(PureWindowsPath(key)).lower().encode()).hexdigest() == expected]
    check(len(matches) == 1)
    return matches[0]


def provenance(record, path):
    role = ROLES[path]
    key = historical_key(record, role)
    digest = record["input_sha256"][key]
    check(digest == FILES[role]["sha256"])
    return digest
