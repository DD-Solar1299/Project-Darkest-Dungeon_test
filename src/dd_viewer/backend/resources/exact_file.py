"""One file's bytes, exactly as inventoried: bounded read, same source, same fingerprint."""
import hashlib

from dd_viewer.backend.io_readonly import read_scope


def exact_bytes(scope, file, *, max_bytes):
    """Bytes of ``file`` (FileRef); ValueError/OSError when unreadable or changed since the refresh."""
    raw = read_scope(scope, file, max_bytes=max_bytes)
    if file.fingerprint is None or hashlib.sha256(raw).hexdigest() != file.fingerprint.digest:
        raise ValueError("file changed since the last refresh")
    return raw
