"""S01 technical read boundary, shared by read adapters.

Conservative lexical and stat checks, NOT Windows handle/TOCTOU certification.
Only explicit roots; no game auto-search, no writes, no following reparse points.
"""
from pathlib import Path
import os
import stat
import hashlib

from dd_viewer.shared.models.file_ref import _relative_path


class UnsafePath(ValueError):
    pass


def picked_path(path) -> Path:
    """The real folder behind a path the person chose. Linux and macOS reach many folders through links
    (~/.steam/steam, /home on some systems); the checks below then run on the real path, which is also the one
    shown and registered. Windows paths stay as they are."""
    p = Path(path)
    if os.name == "nt":
        return p
    if p.parts[:1] == ("~",):
        p = Path.home().joinpath(*p.parts[1:])
    return Path(os.path.realpath(p)) if p.is_absolute() and ".." not in p.parts else p


def checked_path(path: Path, *, directory: bool) -> Path:
    p = Path(path)
    if not p.is_absolute() or ".." in p.parts:
        raise UnsafePath("explicit absolute path required")
    if os.name == "nt" and (str(p).startswith("\\\\") or not p.drive):
        raise UnsafePath("UNC/device path not enabled")
    for ancestor in (*reversed(p.parents), p):
        info = ancestor.lstat()
        if stat.S_ISLNK(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
            raise UnsafePath("link or reparse point not allowed")
        if ancestor != p and not stat.S_ISDIR(info.st_mode):
            raise UnsafePath("invalid ancestor")
    info = p.lstat()
    if directory:
        if not stat.S_ISDIR(info.st_mode):
            raise UnsafePath("not a directory")
    elif not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise UnsafePath("not an unaliased regular file")
    return p


def under(root: Path, relative: str, *, directory: bool = False) -> Path:
    if not _relative_path(relative):
        raise UnsafePath("unsafe relative path")
    root = checked_path(root, directory=True)
    return checked_path(root.joinpath(*relative.split("/")), directory=directory)


def signature(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns


def read_checked(root: Path, relative: str, *, max_bytes: int, expected_digest: str | None = None) -> bytes:
    path = under(root, relative)
    before = path.lstat()
    if before.st_size > max_bytes:
        raise ValueError("read limit exceeded")
    with path.open("rb") as stream:
        if signature(os.fstat(stream.fileno())) != signature(before):
            raise UnsafePath("file identity changed before read")
        data = stream.read(max_bytes + 1)
        if len(data) > max_bytes or signature(os.fstat(stream.fileno())) != signature(before):
            raise UnsafePath("file changed or exceeds limit")
    if signature(under(root, relative).lstat()) != signature(before):
        raise UnsafePath("file changed after read")
    if expected_digest is not None and hashlib.sha256(data).hexdigest() != expected_digest:
        raise UnsafePath("stale fingerprint")
    return data


def digest_checked(root: Path, relative: str, *, cancelled=lambda: False, keep=None):
    """(sha256, stat). ``keep`` is an optional list that receives the hashed blocks, so that a caller
    that also needs the bytes does not read the file twice."""
    path = under(root, relative)
    before = path.lstat()
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        if signature(os.fstat(stream.fileno())) != signature(before):
            raise UnsafePath("file identity changed before hash")
        while True:
            if cancelled():
                raise InterruptedError("cancelled")
            block = stream.read(1024 * 1024)
            if not block:
                break
            digest.update(block)
            if keep is not None:
                keep.append(block)
        if signature(os.fstat(stream.fileno())) != signature(before):
            raise UnsafePath("file changed during hash")
    if signature(under(root, relative).lstat()) != signature(before):
        raise UnsafePath("file changed after hash")
    return digest.hexdigest(), before


def read_scope(scope, ref, *, max_bytes):
    """Check exact source binding, excluded scope and registered root identity."""
    ref.require_exact()
    if ref.source_id != scope.ref.source_id or ref.source != scope.ref.source_type:
        raise UnsafePath("source mismatch")
    path_key = ref.path.casefold()
    if any(path_key == x or path_key.startswith(x + "/") for x in scope.read_exclusions):
        raise UnsafePath("excluded source path")
    st = checked_path(scope.root, directory=True).lstat()
    if scope.root_identity is not None and scope.root_identity != (st.st_dev, st.st_ino):
        raise UnsafePath("source root changed")
    data = read_checked(scope.root, ref.path, max_bytes=max_bytes)
    after = checked_path(scope.root, directory=True).lstat()
    if (st.st_dev, st.st_ino) != (after.st_dev, after.st_ino):
        raise UnsafePath("source root changed during read")
    return data
