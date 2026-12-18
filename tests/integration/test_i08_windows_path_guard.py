"""I08 candidate adapter integration, isolated temporary NTFS fixtures only."""
import os
import subprocess
import sys

import pytest

from dd_viewer.backend.workspace.windows_path_guard import (
    PathSafetyError, guard_existing, hold_coordination, observe_root, _relative_parts,
    observe_existing_content,
)

WINDOWS = pytest.mark.skipif(sys.platform != "win32", reason="native Windows guard")


def test_guard_rejects_raw_unsafe_names_without_opening_paths():
    for name in ("../leaf", "a/../leaf", "/root", "C:/root", r"a\b",
                 "a//b", "a/NUL.txt", "COM¹.txt", "foo:stream", "x. ", "a/./b"):
        with pytest.raises(PathSafetyError):
            _relative_parts(name)
    for name in (r"\\server\share", r"\\?\C:\root", r"\\.\C:\root", "C:\\",
                 r"C:\root\..\other", r"C:relative", r"C:\root\\child", r"C:\root\NUL"):
        with pytest.raises(PathSafetyError, match="local_drive_path|required|unsafe_relative_path"):
            observe_root(name)


@pytest.fixture
def roots(tmp_path):
    # No real game, save or user path. Create before holding handles.
    managed = tmp_path / "managed"
    protected = tmp_path / "protected"
    (managed / "middle").mkdir(parents=True)
    protected.mkdir()
    (managed / "middle" / "leaf.txt").write_bytes(b"managed fixture")
    (protected / "leaf.txt").write_bytes(b"protected fixture")
    return managed, protected


@WINDOWS
def test_existing_guard_holds_chain_and_requires_exact_observation(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        observed = held.verify()
        assert not observed.write_allowed
        assert observed.components[:len(root.components)] == root.components
        assert observed.components[-1].links == 1
        assert not observed.components[-1].directory
    with pytest.raises(PathSafetyError, match="observation_closed"):
        held.verify()
    with guard_existing(root, "middle/leaf.txt", protected=(source,), expected=observed) as second:
        assert second.verify() == observed
    assert (managed / "middle" / "leaf.txt").read_bytes() == b"managed fixture"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_existing_guard_rejects_changed_leaf_and_changed_root(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        observed = held.observation
    leaf = managed / "middle" / "leaf.txt"
    leaf.rename(leaf.with_name("previous.txt"))
    leaf.write_bytes(b"replacement fixture")
    with pytest.raises(PathSafetyError, match="path_observation_changed"):
        with guard_existing(root, "middle/leaf.txt", protected=(source,), expected=observed):
            pytest.fail("stale file accepted")
    old = managed.with_name("previous-managed")
    managed.rename(old)
    (managed / "middle").mkdir(parents=True)
    (managed / "middle" / "leaf.txt").write_bytes(b"new root fixture")
    with pytest.raises(PathSafetyError, match="workspace_root_changed"):
        with guard_existing(root, "middle/leaf.txt", protected=(source,)):
            pytest.fail("stale root accepted")
    assert (old / "middle" / "previous.txt").read_bytes() == b"managed fixture"


@WINDOWS
def test_existing_guard_rejects_overlap_and_missing_protected_inventory(roots):
    managed, protected = roots
    root = observe_root(str(managed))
    child = observe_root(str(managed / "middle"))
    parent = observe_root(str(managed.parent))
    for source in (root, child, parent):
        with pytest.raises(PathSafetyError, match="protected_root_overlap"):
            with guard_existing(root, "middle/leaf.txt", protected=(source,)):
                pytest.fail("overlapping protection accepted")
    with pytest.raises(PathSafetyError, match="protected_root_inventory_required"):
        with guard_existing(root, "middle/leaf.txt", protected=()):
            pytest.fail("empty protection accepted")
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_existing_guard_rejects_hardlink_to_protected_leaf(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    alias = managed / "middle" / "alias.txt"
    try:
        os.link(protected / "leaf.txt", alias)
    except OSError as e:
        if e.winerror in (5, 50, 1314):
            pytest.skip(f"hardlink fixture unavailable: {e.winerror}")
        raise
    try:
        with pytest.raises(PathSafetyError, match="aliased_file"):
            with guard_existing(root, "middle/alias.txt", protected=(source,)):
                pytest.fail("hardlink accepted")
    finally:
        alias.unlink()
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_existing_guard_rejects_intermediate_junction(roots):
    import _winapi
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    alias = managed / "redirect"
    create = getattr(_winapi, "CreateJunction", None)
    if create is None:
        pytest.skip("junction fixture helper unavailable")
    try:
        create(str(protected), str(alias))
    except OSError as e:
        if e.winerror in (5, 50, 1314):
            pytest.skip(f"junction fixture unavailable: {e.winerror}")
        raise
    try:
        with pytest.raises(PathSafetyError, match="reparse_point"):
            with guard_existing(root, "redirect/leaf.txt", protected=(source,)):
                pytest.fail("intermediate junction accepted")
    finally:
        os.rmdir(alias)
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


_RENAME = """
import sys
from pathlib import Path
try:
    Path(sys.argv[1]).rename(Path(sys.argv[2]))
except OSError as e:
    if e.winerror in (5, 32, 33):
        sys.exit(23)
    raise
"""


@WINDOWS
def test_guard_denies_intermediate_rename_until_handles_released(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    middle = managed / "middle"
    moved = managed / "moved"

    def rename():
        return subprocess.run([sys.executable, "-c", _RENAME, str(middle), str(moved)],
                              capture_output=True, timeout=15, check=False).returncode

    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        assert rename() == 23
        assert middle.exists() and not moved.exists()
        held.verify()
    assert rename() == 0
    assert (moved / "leaf.txt").read_bytes() == b"managed fixture"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_guard_fails_closed_on_missing_path_and_changed_protected_root(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with pytest.raises(PathSafetyError, match="handle_open_failed"):
        with guard_existing(root, "missing.txt", protected=(source,)):
            pytest.fail("missing target accepted")
    protected.rename(protected.with_name("previous-protected"))
    protected.mkdir()
    with pytest.raises(PathSafetyError, match="protected_root_changed"):
        with guard_existing(root, "middle/leaf.txt", protected=(source,)):
            pytest.fail("changed protected root accepted")
    assert (managed / "middle" / "leaf.txt").read_bytes() == b"managed fixture"
    assert (protected.with_name("previous-protected") / "leaf.txt").read_bytes() == b"protected fixture"


def test_coordination_rejects_missing_exact_observation_and_nonboolean_mode():
    for exclusive, expected, reason in (
        (True, None, "exact_coordination_observation_required"),
        (1, None, "exact_coordination_mode_required"),
        ("shared", None, "exact_coordination_mode_required"),
    ):
        with pytest.raises(PathSafetyError, match=reason):
            with hold_coordination(None, "coordination.bin", protected=(),
                                   expected=expected, exclusive=exclusive):
                pytest.fail("invalid coordination request accepted")


@pytest.fixture
def coordination(roots):
    managed, protected = roots
    leaf = managed / "coordination.bin"
    leaf.write_bytes(b"\x00")
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with guard_existing(root, "coordination.bin", protected=(source,)) as held:
        expected = held.observation
    return managed, protected, root, source, expected


_COORDINATION_CHILD = """
import sys, os
from dd_viewer.backend.workspace.windows_path_guard import (
    PathSafetyError, guard_existing, hold_coordination, observe_root,
)
root, source = observe_root(sys.argv[1]), observe_root(sys.argv[2])
with guard_existing(root, "coordination.bin", protected=(source,)) as held:
    expected = held.observation
try:
    with hold_coordination(root, "coordination.bin", protected=(source,),
                           expected=expected, exclusive=sys.argv[3] == "exclusive") as result:
        assert not result.write_allowed
        if len(sys.argv) == 5:
            print("LOCKED", os.getpid(), flush=True)
            sys.stdin.buffer.read(1)
except PathSafetyError as e:
    if e.reason == "coordination_busy":
        sys.exit(23)
    raise
"""


def _coordination_args(managed, protected, exclusive):
    # A Windows venv python.exe can be a redirector. Killing that wrapper does
    # not prove termination of the interpreter that owns LockFileEx.
    return [getattr(sys,'_base_executable',sys.executable), "-c", _COORDINATION_CHILD, str(managed), str(protected),
            "exclusive" if exclusive else "shared"]


def _coordination_env():
    # Preserve the test process import path in the separate Python process.
    return {**os.environ, "PYTHONPATH": os.pathsep.join(p for p in sys.path if p)}


def _attempt_coordination(managed, protected, exclusive):
    result = subprocess.run(_coordination_args(managed, protected, exclusive),
                            env=_coordination_env(), capture_output=True, timeout=20,
                            check=False)
    return result.returncode


@WINDOWS
def test_coordination_native_shared_and_exclusive_contention(coordination):
    managed, protected, root, source, expected = coordination

    def lock(exclusive):
        return hold_coordination(root, "coordination.bin", protected=(source,),
                                 expected=expected, exclusive=exclusive)

    def attempt(exclusive):
        return _attempt_coordination(managed, protected, exclusive)

    with lock(False) as observed:
        assert observed == expected and not observed.write_allowed
        assert attempt(False) == 0
        assert attempt(True) == 23
        with lock(False):
            assert attempt(True) == 23
        assert attempt(True) == 23
    assert attempt(True) == 0
    with lock(True):
        assert attempt(False) == 23
        assert attempt(True) == 23
    assert attempt(False) == 0
    assert (managed / "coordination.bin").read_bytes() == b"\x00"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_coordination_releases_on_exception_and_rejects_replacement(coordination):
    managed, protected, root, source, expected = coordination

    with pytest.raises(RuntimeError, match="synthetic_failure"):
        with hold_coordination(root, "coordination.bin", protected=(source,),
                               expected=expected, exclusive=True):
            raise RuntimeError("synthetic_failure")
    assert _attempt_coordination(managed, protected, True) == 0

    leaf = managed / "coordination.bin"
    previous = managed / "previous-coordination.bin"
    leaf.rename(previous)
    leaf.write_bytes(b"\x00")
    with pytest.raises(PathSafetyError, match="path_observation_changed"):
        with hold_coordination(root, "coordination.bin", protected=(source,),
                               expected=expected, exclusive=True):
            pytest.fail("replaced coordination identity accepted")
    assert leaf.read_bytes() == previous.read_bytes() == b"\x00"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_coordination_recovers_after_exact_child_termination(coordination):
    import queue
    import threading

    managed, protected, root, source, expected = coordination
    proc = subprocess.Popen(
        _coordination_args(managed, protected, True) + ["hold"],
        env=_coordination_env(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    ready = queue.Queue()
    reader = threading.Thread(target=lambda: ready.put(proc.stdout.readline()), daemon=True)
    reader.start()
    try:
        message=ready.get(timeout=20).split()
        assert message==[b'LOCKED',str(proc.pid).encode('ascii')]
        assert _attempt_coordination(managed, protected, False) == 23
        proc.kill()
        proc.wait(timeout=20)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=20)
        reader.join(timeout=20)
        proc.stdin.close()
        proc.stdout.close()
        proc.stderr.close()
    with hold_coordination(root, "coordination.bin", protected=(source,),
                           expected=expected, exclusive=True) as observed:
        assert not observed.write_allowed
    assert (managed / "coordination.bin").read_bytes() == b"\x00"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


def test_content_observation_rejects_unbounded_or_unbound_requests():
    for limit in (-1, True, 64 * 1024 * 1024 + 1):
        with pytest.raises(PathSafetyError, match="invalid_content_limit"):
            observe_existing_content(None, "leaf.txt", protected=(),
                                     expected_path=None, max_bytes=limit)
    with pytest.raises(PathSafetyError, match="exact_path_observation_required"):
        observe_existing_content(None, "leaf.txt", protected=(), expected_path=None)


@WINDOWS
def test_content_observation_matches_exact_bytes_and_detects_in_place_edit(roots):
    import hashlib
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    leaf = managed / "middle" / "leaf.txt"
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        path = held.observation
    def observe(**kwargs):
        return observe_existing_content(root, "middle/leaf.txt", protected=(source,),
                                        expected_path=path, **kwargs)
    result = observe(max_bytes=len(b"managed fixture"))
    assert result.size == len(b"managed fixture")
    assert result.sha256 == hashlib.sha256(b"managed fixture").hexdigest()
    assert not result.write_allowed
    assert observe(expected_content=result) == result
    leaf.write_bytes(b"changed fixture")
    # Same path, same file identity and same length: content must still differ.
    with guard_existing(root, "middle/leaf.txt", protected=(source,), expected=path):
        pass
    with pytest.raises(PathSafetyError, match="content_observation_changed"):
        observe(expected_content=result)
    assert leaf.read_bytes() == b"changed fixture"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_content_observation_handles_empty_multichunk_and_limit(roots):
    import hashlib
    managed, protected = roots
    leaf = managed / "middle" / "leaf.txt"
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        path = held.observation
    def observe(limit):
        return observe_existing_content(root, "middle/leaf.txt", protected=(source,),
                                        expected_path=path, max_bytes=limit)
    for payload in (b"", bytes(range(256)) * 513):
        leaf.write_bytes(payload)
        result = observe(len(payload))
        assert result.size == len(payload)
        assert result.sha256 == hashlib.sha256(payload).hexdigest()
        if payload:
            with pytest.raises(PathSafetyError, match="content_limit_exceeded"):
                observe(len(payload) - 1)
    assert leaf.read_bytes() == payload
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"


@WINDOWS
def test_content_observation_rejects_path_replacement_and_wrong_binding(roots):
    managed, protected = roots
    root, source = observe_root(str(managed)), observe_root(str(protected))
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        path = held.observation
    result = observe_existing_content(root, "middle/leaf.txt", protected=(source,),
                                      expected_path=path)
    leaf = managed / "middle" / "leaf.txt"
    leaf.rename(leaf.with_name("previous.txt"))
    leaf.write_bytes(b"managed fixture")
    with guard_existing(root, "middle/leaf.txt", protected=(source,)) as held:
        replacement = held.observation
    with pytest.raises(PathSafetyError, match="content_path_mismatch"):
        observe_existing_content(root, "middle/leaf.txt", protected=(source,),
                                 expected_path=replacement, expected_content=result)
    with pytest.raises(PathSafetyError, match="path_observation_changed"):
        observe_existing_content(root, "middle/leaf.txt", protected=(source,),
                                 expected_path=path, expected_content=result)
    assert leaf.read_bytes() == b"managed fixture"
    assert (protected / "leaf.txt").read_bytes() == b"protected fixture"
