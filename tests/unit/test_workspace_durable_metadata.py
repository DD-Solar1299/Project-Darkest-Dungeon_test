"""Isolated metadata and restart classification; not product disk durability."""
from dataclasses import replace
from hashlib import sha256
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.workspace.durable_metadata import (
    encode_metadata, decode_metadata, inspect_restart,
)
from dd_viewer.shared.models.identity import (
    Fingerprint, SourceRef, SourceType, SourceStatus, RecordRef,
)
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.workspace import (
    WorkspaceRef, WorkspaceOrigin, WorkspaceFile, WorkspaceSnapshot,
)
from dd_viewer.shared.models.transaction import (
    CurrentPointer, CommitPlan, JournalEntry, JournalState as S, CommitReceipt,
)


def fixture(previous=None):
    uid = previous.ref.workspace_id if previous else uuid4()
    tx = uuid4()
    source = SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 3, SourceStatus.VALID, "mod")
    ref = FileRef("heroes/a.info.darkest", file_type=FileType.INFO_DARKEST,
                  source=source.source_type, source_id=source.source_id,
                  exists=True, read_status=ReadStatus.PRESENT,
                  fingerprint=Fingerprint(sha256(b"original").hexdigest()))
    record = RecordRef("hero_class", uuid4(), "a", source.source_type,
                       source.source_id, source.mod_id, 7)
    file = WorkspaceFile(uuid4(), ref.path, b"edited\x00\xff",
                         WorkspaceOrigin(source, ref, record))
    rev = previous.ref.revision + 1 if previous else 0
    snap = WorkspaceSnapshot(WorkspaceRef(uid, rev), rev - 1 if rev else None, tx, (file,))
    pointer = CurrentPointer(snap.ref, tx, snap.fingerprint)
    plan = CommitPlan(uuid4(), tx, uid, previous, 2, Fingerprint("a" * 64),
                      pointer, 9, "candidate")
    return snap, pointer, JournalEntry(plan, S.COMPLETED, uuid4())


def test_metadata_roundtrip_independent_fixture_reopen(tmp_path):
    snap, pointer, journal = fixture()
    receipt = CommitReceipt(journal.plan, S.COMPLETED, pointer)
    for value in (snap, pointer, journal, receipt):
        path = tmp_path / type(value).__name__
        path.write_bytes(encode_metadata(value))
        decoded = decode_metadata(path.read_bytes(), type(value))
        assert decoded == value
        assert encode_metadata(decoded) == path.read_bytes()
    assert inspect_restart(journal, pointer, snap) is S.COMPLETED


@pytest.mark.parametrize("variant", ["truncated", "digest", "schema", "kind", "noncanonical", "file", "duplicate"])
def test_corruption_and_unsupported_schema_fail_closed(variant):
    snap, _, _ = fixture()
    raw = encode_metadata(snap)
    payload, digest = json.loads(raw)
    if variant == "truncated":
        raw = raw[:-1]
    elif variant == "noncanonical":
        raw += b" "
    elif variant == "digest":
        raw = json.dumps([payload, "0" * 64], separators=(",", ":")).encode()
    else:
        if variant == "schema":
            payload[0] = 2
        elif variant == "kind":
            payload[1] = "pointer"
        elif variant == "file":
            payload[2][3][0][4] = "0" * 64
        elif variant == "duplicate":
            payload[2][3].append(payload[2][3][0])
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), sort_keys=True).encode()
        raw = json.dumps([payload, sha256(body).hexdigest()], ensure_ascii=False,
                         separators=(",", ":"), sort_keys=True).encode()
    with pytest.raises(ValueError):
        decode_metadata(raw, WorkspaceSnapshot)


@pytest.mark.parametrize("state", [S.PREPARING, S.PREPARED, S.PROMOTED, S.ABORTED])
def test_precommit_old_pointer_only_with_verified_prior_journal(state):
    old, prior, prior_journal = fixture()
    _, _, new = fixture(prior)
    journal = replace(new, state=state)
    assert inspect_restart(journal, prior, old, previous_journal=prior_journal) is S.ABORTED
    assert inspect_restart(journal, prior, old) is S.RECOVERY_REQUIRED
    assert inspect_restart(journal, None, None) is S.RECOVERY_REQUIRED


@pytest.mark.parametrize("state", [S.PREPARING, S.PREPARED, S.PROMOTED, S.ABORTED, S.RECOVERY_REQUIRED])
def test_proposed_pointer_without_commit_confirmation_requires_recovery(state):
    snap, pointer, journal = fixture()
    assert inspect_restart(replace(journal, state=state), pointer, snap) is S.RECOVERY_REQUIRED


def test_initial_absence_and_postcommit_index_pending():
    snap, pointer, journal = fixture()
    assert inspect_restart(replace(journal, state=S.PREPARING), None, None) is S.ABORTED
    assert inspect_restart(journal, None, None) is S.RECOVERY_REQUIRED
    for state in (S.COMMITTED, S.INDEX_PENDING):
        assert inspect_restart(replace(journal, state=state), pointer, snap) is S.INDEX_PENDING
    assert inspect_restart(journal, pointer, replace(snap, files=())) is S.RECOVERY_REQUIRED
    assert inspect_restart(journal, pointer, None) is S.RECOVERY_REQUIRED


def test_invalid_plan_lineage_and_receipt_rejected():
    _, pointer, journal = fixture()
    with pytest.raises(ValueError):
        encode_metadata(replace(journal, plan=replace(journal.plan, workspace_id=uuid4())))
    with pytest.raises(ValueError):
        encode_metadata(CommitReceipt(journal.plan, S.ABORTED, pointer))
    with pytest.raises(ValueError):
        encode_metadata(replace(journal, validation_report_id=None))
