"""Bytes of a registered sound or video file, for playback."""
from hashlib import sha256
from dd_viewer.backend.io_readonly import read_scope


class MediaChanged(ValueError):
    """The file is not the one that was registered."""


def read_media(scope, ref, *, max_bytes):
    """The file as registered: OSError or ValueError when unreadable, MediaChanged when it differs."""
    data = read_scope(scope, ref, max_bytes=max_bytes)
    if ref.fingerprint is None or sha256(data).hexdigest() != ref.fingerprint.digest:
        raise MediaChanged("stale fingerprint")
    return data
