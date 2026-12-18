"""T02-01B: synthetic contract tests. No filesystem/game authority inferred."""
from dataclasses import FrozenInstanceError
from uuid import UUID, uuid4

import pytest

from dd_viewer.shared.models import (
    DataRecord, HeroData, SourceRef, SourceStatus, SourceType, RecordRef, RecordKey,
    FileRef, ReadStatus, Fingerprint, RevisionContext, Evidence, EvidenceType, Verification, Relation,
)
from dd_viewer.shared.contracts import (
    Query, PageRequest, PageCursor, Page, Resolution, ResolutionKind,
    Result, ResultStatus, RecordSnapshot, TaskRef, TaskEvent, TaskState, is_current,
    RequestContext, ChangePreview, ApprovalRef, NavigationContext,
)
from dd_viewer.shared.contracts.services import LocalizationReadService, LocalizationEditPreviewService
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity


def record(source_id=None, data_id="crusader"):
    return RecordRef("hero", uuid4(), data_id, SourceType.BASE_GAME, source_id or uuid4(), record_revision=0)


def diagnostic():
    return ErrorInfo(ErrorCode.NOT_FOUND, ErrorCategory.IDENTITY, Severity.ERROR, "record.missing")


def test_exact_ref_requires_id_and_type():
    ref = record()
    assert ref.data_type == ref.entity_type
    assert ref.record_revision == 0
    with pytest.raises(ValueError):
        RecordRef("hero", uuid4(), "crusader", SourceType.BASE_GAME, None)
    with pytest.raises(ValueError):
        RecordRef("hero", UUID(int=0), "crusader", SourceType.BASE_GAME, ref.source_id)
    with pytest.raises(ValueError):
        RecordRef("hero", uuid4(), "", SourceType.BASE_GAME, ref.source_id)
    with pytest.raises(ValueError):
        RecordRef("hero", uuid4(), "crusader", SourceType.BASE_GAME, ref.source_id, record_revision=True)
    with pytest.raises(FrozenInstanceError):
        ref.data_id = "other"


def test_source_and_record_keys_keep_context():
    first = SourceRef(uuid4(), SourceType.BASE_GAME, uuid4(), 0, SourceStatus.VALID)
    second = SourceRef(uuid4(), SourceType.LOCAL_MOD, uuid4(), 0, SourceStatus.VALID)
    save = SourceRef(uuid4(), SourceType.SAVE, uuid4(), 0, SourceStatus.CANDIDATE)
    assert save.source_type is SourceType.SAVE
    keys = {
        RecordKey(first.source_id, "hero", "crusader", "base"),
        RecordKey(first.source_id, "hero", "crusader", "dlc"),
        RecordKey(second.source_id, "hero", "crusader", "base"),
    }
    assert len(keys) == 3
    with pytest.raises(ValueError):
        RecordKey(first.source_id, "hero", "crusader", "")


def test_ambiguous_never_selects_winner():
    a, b = record(), record()
    resolution = Resolution(ResolutionKind.AMBIGUOUS, [a, b])
    assert resolution.candidates == (a, b)
    assert resolution.exact_ref is None
    assert Resolution(ResolutionKind.EXACT, [a]).exact_ref == a
    assert Resolution(ResolutionKind.MISSING).candidates == ()
    assert Resolution(ResolutionKind.UNKNOWN, [a]).exact_ref is None
    with pytest.raises(ValueError):
        Resolution(ResolutionKind.EXACT, [a, b])
    with pytest.raises(ValueError):
        Resolution(ResolutionKind.AMBIGUOUS, [a, a])


def test_file_status_distinguishes_unknown_and_missing():
    source_id = uuid4()
    unknown = FileRef("heroes/a.info.darkest", source_id=source_id)
    missing = FileRef("heroes/a.info.darkest", source_id=source_id, exists=False)
    unreadable = FileRef("heroes/a.info.darkest", source_id=source_id, read_status=ReadStatus.INACCESSIBLE)
    unsupported = FileRef("heroes/a.info.darkest", source_id=source_id, exists=True, read_status=ReadStatus.UNSUPPORTED)
    assert unknown.exists is None and unknown.read_status is ReadStatus.UNKNOWN
    assert missing.exists is False and missing.read_status is ReadStatus.MISSING
    assert unreadable.exists is None and unreadable.read_status is ReadStatus.INACCESSIBLE
    assert unsupported.exists is True and unsupported.read_status is ReadStatus.UNSUPPORTED
    with pytest.raises(ValueError):
        FileRef("a", source_id=source_id, exists=False, read_status=ReadStatus.INACCESSIBLE)
    with pytest.raises(ValueError):
        FileRef("a", source_id=source_id, exists=None, read_status=ReadStatus.PRESENT)
    with pytest.raises(ValueError):
        FileRef("legacy").require_exact()


@pytest.mark.parametrize("path", ["../a", "a/../b", "/a", "C:/a", "//host/share", "a//b", "a/./b", "a/NUL.txt", "a/b.", "a/file:stream", "a\\b"])
def test_exact_file_rejects_noncanonical_path(path):
    with pytest.raises(ValueError):
        FileRef(path, source_id=uuid4())


def test_fingerprint_is_evidence_not_identity():
    digest = Fingerprint("a" * 64)
    a, b = uuid4(), uuid4()
    f1 = FileRef("a", source_id=a, exists=True, fingerprint=digest)
    f2 = FileRef("a", source_id=b, exists=True, fingerprint=digest)
    assert f1.fingerprint == f2.fingerprint and f1.source_id != f2.source_id
    with pytest.raises(ValueError):
        Fingerprint("not-a-digest")


def test_evidence_requires_exact_source_span_and_defensive_copy():
    source_id = uuid4()
    f = FileRef("heroes/a.info.darkest", source_id=source_id, exists=True)
    raw = {"skill": [0, None]}
    e = Evidence(source_id, f, "line:2", raw, EvidenceType.DIRECT_ID, confidence=1.0)
    raw["skill"].append(9)
    assert e.raw_value["skill"] == (0, None)
    assert e.verification is Verification.UNKNOWN
    with pytest.raises(TypeError):
        e.raw_value["skill"] = ()
    with pytest.raises(ValueError):
        Evidence(uuid4(), f, "line:2", raw, EvidenceType.DIRECT_ID)
    with pytest.raises(ValueError):
        Evidence(source_id, f, " ", raw, EvidenceType.DIRECT_ID)
    with pytest.raises(ValueError):
        Evidence(source_id, FileRef("a"), "field", raw, EvidenceType.DIRECT_ID)


def test_legacy_relation_rejects_empty_evidence_and_target():
    with pytest.raises(ValueError):
        Relation(uuid4(), to_data_id="a").validate_phase1()
    with pytest.raises(ValueError):
        Relation(uuid4(), evidence_source="a", evidence_detail="line:1").validate_phase1()


def test_query_filter_omitted_is_not_explicit_empty():
    assert Query("hero", "ko").source_filter is None
    assert Query("hero", "ko", []).source_filter == ()
    source_id = uuid4()
    sources = [source_id]
    filters = {"skill": [1]}
    query = Query("hero", "ko", sources, filters=filters)
    sources.clear()
    filters["skill"].append(2)
    assert query.source_filter == (source_id,)
    assert query.filters["skill"] == (1,)
    with pytest.raises(ValueError):
        Query("hero", "ko", [source_id, source_id])
    with pytest.raises(ValueError):
        PageRequest(0)


def test_page_revision_and_cursor_scope():
    fp = Fingerprint("a" * 64)
    cursor = PageCursor("opaque-test-cursor", 7, fp)
    assert cursor.matches(7, fp)
    assert not cursor.matches(8, fp)
    assert not cursor.matches(7, Fingerprint("b" * 64))
    page = Page([record()], 7, total=1, next_cursor=cursor)
    assert len(page.items) == 1
    with pytest.raises(ValueError):
        Page([], 8, next_cursor=cursor)
    with pytest.raises(ValueError):
        Page([record()], 7, total=0)


def test_result_empty_zero_null_error_and_partial():
    assert Result(ResultStatus.OK, []).data == ()
    assert Result(ResultStatus.OK, 0).data == 0
    assert Result(ResultStatus.OK, None).data is None
    err = diagnostic()
    assert Result(ResultStatus.ERROR, errors=[err]).data is None
    assert Result(ResultStatus.PARTIAL, [0], errors=[err]).status is ResultStatus.PARTIAL
    assert Result(ResultStatus.OK).verification is Verification.UNKNOWN
    with pytest.raises(ValueError):
        Result(ResultStatus.OK, errors=[err])
    with pytest.raises(ValueError):
        Result(ResultStatus.ERROR, [], errors=[err])
    with pytest.raises(ValueError):
        Result(ResultStatus.PARTIAL, [])
    with pytest.raises(TypeError):
        Result(ResultStatus.OK, HeroData(data_id="crusader"))


def test_record_projection_copies_raw_parsed_changes_separately():
    raw = {"skill": [0, None]}
    parsed = {"skill": [0, None]}
    changed = {"skill": [1]}
    projection = RecordSnapshot(record(), raw, parsed, changed)
    raw["skill"].append(2)
    parsed["skill"].append(3)
    changed["skill"].append(4)
    assert projection.raw_data["skill"] == (0, None)
    assert projection.parsed_data["skill"] == (0, None)
    assert projection.user_changes["skill"] == (1,)
    assert Result(ResultStatus.OK, projection).data is projection
    draft = DataRecord(raw_data={"a": 0})
    assert draft.source_id is None and draft.user_changes == {}
    assert not draft.is_modified()


def test_revision_and_task_generation_are_independent():
    revisions = RevisionContext(source_revision=0, index_revision=1, record_revision=2, workspace_revision=3)
    operation = uuid4()
    current = TaskRef(operation, TaskState.RUNNING, 2, revisions)
    incoming = TaskRef(operation, TaskState.SUCCEEDED, 2, revisions)
    assert is_current(incoming, current)
    assert not is_current(TaskRef(operation, TaskState.SUCCEEDED, 1, revisions), current)
    assert not is_current(TaskRef(operation, TaskState.SUCCEEDED, 2, RevisionContext(index_revision=2)), current)
    assert not TaskState.CANCEL_REQUESTED.terminal
    assert TaskState.CANCELLED.terminal
    assert TaskEvent(current, 0, "scan", None).progress is None
    with pytest.raises(ValueError):
        TaskEvent(current, 1, "scan", 1.1)
    with pytest.raises(ValueError):
        RevisionContext(index_revision=-1)


def test_diagnostic_and_preview_defensive_values_and_no_authority():
    ctx = {"count": [1]}
    err = ErrorInfo(ErrorCode.IO_ERROR, ErrorCategory.IO, Severity.ERROR, "io.error", ctx)
    ctx["count"].append(2)
    assert err.safe_context["count"] == (1,)
    file_ref = FileRef("a", absolute_path="C:/synthetic/private/a", source_id=uuid4())
    assert "synthetic/private" not in repr(file_ref)
    operation = uuid4()
    request = RequestContext("ui", "preview", "workspace", operation)
    preview = ChangePreview(uuid4(), uuid4(), 0, [{"value": 0}], [], Verification.UNVERIFIED, "workspace")
    assert preview.changes[0]["value"] == 0
    approval = ApprovalRef("opaque-test", "preview", operation, preview.workspace_id, 0, Fingerprint("c" * 64), request)
    assert "opaque-test" not in repr(approval)
    with pytest.raises(ValueError):
        ApprovalRef("opaque-test", "preview", uuid4(), preview.workspace_id, 0, Fingerprint("c" * 64), request)
    # Constructing these DTOs does not validate, grant, or consume any authorization.
    assert not hasattr(approval, "authorize")
    assert not hasattr(request, "apply")
    assert not hasattr(LocalizationReadService, "preview")
    assert not hasattr(LocalizationEditPreviewService, "resolve")
    nav = NavigationContext("hero", selected_ref=record())
    assert nav.origin_route == "hero"


def test_legacy_discovery_does_not_register_save_scope(tmp_path):
    from backend.discovery.source_discovery import SourceDiscovery
    with pytest.raises(ValueError):
        SourceDiscovery().register_root(SourceType.SAVE, tmp_path)


def test_result_accepts_only_recursively_immutable_frozen_sets():
    from dd_viewer.shared.models.snapshot import freeze
    selected=frozenset((uuid4(),uuid4()))
    assert Result(ResultStatus.OK,selected).data is selected
    assert freeze(frozenset())==frozenset()
    assert freeze({"nested":frozenset((("slot",1),))})["nested"]==frozenset((("slot",1),))
    # Neither an ordinary mutable set nor a hashable mutable object inside
    # a frozenset is admissible at the response boundary.
    with pytest.raises(TypeError):
        Result(ResultStatus.OK,set(selected))
    with pytest.raises(TypeError):
        Result(ResultStatus.OK,frozenset((object(),)))
    with pytest.raises(ValueError):
        Result(ResultStatus.OK,frozenset((float("nan"),)))
