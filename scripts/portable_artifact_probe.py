"""Isolated CI evidence only: no game assets, no product export or import authority."""
import hashlib
import json
import os
from pathlib import Path
import sys
import stat
import tempfile
from uuid import UUID

from dd_viewer.backend.io_readonly import checked_path, UnsafePath
from dd_viewer.backend.discovery.sources import inspect_root
from dd_viewer.backend.index.checkpoint_codec import encode_checkpoint, decode_checkpoint
from dd_viewer.shared.models.identity import SourceType, SourceStatus, RecordKey, Fingerprint
from dd_viewer.shared.models.index_state import IdentityEntry, IdentityCheckpoint
from dd_viewer.shared.models.workspace import WorkspaceFile, files_fingerprint, validated_files


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def path_probe():
    # Only CI-created temporary fixture roots may be resolved here.
    # The product boundary still rejects symlinks, including ancestors.
    with tempfile.TemporaryDirectory(prefix="dd-path-probe-") as tmp:
        raw = Path(tmp)
        actual = raw.resolve(strict=True)
        root = actual / "source"
        (root / "effects").mkdir(parents=True)
        (root / "effects" / "probe.effects.darkest").write_bytes(b'effect: .name "probe"')
        assert inspect_root(root, SourceType.USER_CUSTOM).status is SourceStatus.CANDIDATE
        def linked(p):
            info = p.lstat()
            return stat.S_ISLNK(info.st_mode) or bool(
                getattr(info, "st_file_attributes", 0) & 0x400)

        # Textual differences (e.g. Windows short names) do not prove a link.
        # Independently observe each path component before asserting rejection.
        has_link = any(linked(p) for p in (*reversed(raw.parents), raw))
        if has_link:
            try:
                checked_path(raw, directory=True)
            except UnsafePath as exc:
                print("Default temp alias rejected:", str(exc))
            else:
                raise AssertionError("linked temporary path accepted")
            assert inspect_root(raw / "source", SourceType.USER_CUSTOM).status is SourceStatus.INVALID
        else:
            assert raw.samefile(actual)
            checked_path(raw, directory=True)
            print("No link/reparse component observed; same fixture identity PASS")
        print("Raw/canonical temp differ:", raw != actual)
        print("Observed link/reparse component:", has_link)
        print("Canonical fixture source candidate PASS")
        if os.name != "nt":
            alias = actual / "alias"
            alias.symlink_to(root, target_is_directory=True)
            try:
                checked_path(alias, directory=True)
            except UnsafePath:
                pass
            else:
                raise AssertionError("explicit symlink accepted")
            assert inspect_root(alias, SourceType.USER_CUSTOM).status is SourceStatus.INVALID
            print("Explicit linked source rejection PASS")


def fixtures():
    files = validated_files((
        WorkspaceFile(UUID(int=2), "localization/probe.string_table.xml",
                      '<root><language id="koreana"><entry id="probe">시험</entry></language></root>'.encode("utf-8")),
        WorkspaceFile(UUID(int=1), "effects/probe.effects.darkest",
                      b'effect: .name "probe"\r\n'),
    ))
    key = RecordKey(UUID(int=3), "effect", "probe", "synthetic")
    checkpoint = IdentityCheckpoint((IdentityEntry(key, UUID(int=4), 0,
        Fingerprint(sha(files[0].content)), False),), 1)
    raw, fp = encode_checkpoint(checkpoint)
    assert decode_checkpoint(raw, expected_fingerprint=fp) == checkpoint
    manifest = {"schema_version": 1, "fixture_only": True,
                "workspace_fingerprint": files_fingerprint(files).digest,
                "checkpoint_sha256": fp.digest,
                "files": [{"path": f.path, "sha256": f.fingerprint.digest,
                           "byte_count": len(f.content)} for f in files]}
    # This manifest is a test projection, not an approved product format.
    out = {"checkpoint.json": raw,
           "fixture-manifest.json": json.dumps(manifest, ensure_ascii=False,
               sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")}
    out.update({"payload/" + f.path: f.content for f in files})
    return out


def emit(root):
    root.mkdir(parents=True, exist_ok=False)
    for rel, raw in fixtures().items():
        dest = root.joinpath(*rel.split("/"))
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(raw)
    print("Synthetic portable fixture generation PASS")


def verify(root):
    expected = fixtures()
    names = {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    assert names == set(expected), (names, set(expected))
    for rel, raw in expected.items():
        assert root.joinpath(*rel.split("/")).read_bytes() == raw, rel
    checkpoint = (root / "checkpoint.json").read_bytes()
    fp = Fingerprint(sha(expected["checkpoint.json"]))
    assert encode_checkpoint(decode_checkpoint(checkpoint, expected_fingerprint=fp))[0] == checkpoint
    print("Synthetic cross-host byte comparison and checkpoint round-trip PASS:", root.name)


if __name__ == "__main__":
    command = sys.argv[1]
    if command == "path":
        path_probe()
    elif command == "emit":
        emit(Path(sys.argv[2]))
    elif command == "verify":
        verify(Path(sys.argv[2]))
    else:
        raise ValueError("unknown probe command")
