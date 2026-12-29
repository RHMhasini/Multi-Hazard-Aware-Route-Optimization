"""Share SHA-256 work across the publication, map and network readers."""

from functools import lru_cache
from hashlib import file_digest


@lru_cache(maxsize=64)
def checksum(signature):
    path = signature[0]
    with path.open("rb") as stream:
        value = file_digest(stream, "sha256").hexdigest()
    stat = path.stat()
    if signature != (path, stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns, stat.st_ino):
        raise OSError("Publication changed during hashing.")
    return value
