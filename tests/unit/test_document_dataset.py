from dataclasses import FrozenInstanceError, replace
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_dataset import (
    FieldSpec, FieldStatus, ValueForm, project_selected,
)
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture():
    refs = tuple(RecordRef("hero", uuid4(), "crusader", SourceType.BASE_GAME,
                          uuid4(), record_revision=3) for _ in range(2))
    raw = {"stats": {"hp": 0, "unknown": None, "label": "한글", "nested": [1, 2],
                     "false": False}, "private": "not selected"}
    results = tuple(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw,
                   parsed_data={"hp": 10}), revision=RevisionContext(2, 7, 3),
                   verification=Verification.UNVERIFIED) for ref in refs)
    catalog = (FieldSpec("id", ValueForm.IDENTITY, ("data_id",)),
               FieldSpec("raw.hp", ValueForm.RAW, ("stats", "hp")),
               FieldSpec("parsed.hp", ValueForm.PARSED, ("hp",)),
               FieldSpec("unknown", ValueForm.RAW, ("stats", "unknown")),
               FieldSpec("missing", ValueForm.RAW, ("stats", "missing")),
               FieldSpec("nested", ValueForm.RAW, ("stats", "nested")),
               FieldSpec("label", ValueForm.RAW, ("stats", "label")),
               FieldSpec("false", ValueForm.RAW, ("stats", "false")))
    return dict(scope="selected", ordered_refs=refs, results=results,
                index_revision=7, language="koreana", field_catalog=catalog,
                selected_keys=("label", "raw.hp", "parsed.hp", "unknown", "missing", "nested", "false"))


def test_exact_order_and_duplicate_game_id_across_sources():
    args = fixture()
    args["ordered_refs"] = args["ordered_refs"][::-1]
    dataset = project_selected(**args)
    assert tuple(row.ref for row in dataset.rows) == args["ordered_refs"]
    assert tuple(f.spec.key for f in dataset.rows[0].fields) == args["selected_keys"]
    assert dataset.rows[0].ref.source_id != dataset.rows[1].ref.source_id
    assert "private" not in repr(dataset)


def test_raw_parsed_zero_false_missing_unknown_and_unsupported():
    fields = project_selected(**fixture()).rows[0].fields
    assert [(f.status, f.value) for f in fields] == [
        (FieldStatus.PRESENT, "한글"), (FieldStatus.PRESENT, 0),
        (FieldStatus.PRESENT, 10), (FieldStatus.UNKNOWN, None),
        (FieldStatus.MISSING, None), (FieldStatus.UNSUPPORTED, None),
        (FieldStatus.PRESENT, False)]
    assert type(fields[1].value) is int and type(fields[6].value) is bool


def test_immutable_selection_and_unverified_semantics():
    args = fixture()
    keys = list(args["selected_keys"])
    args["selected_keys"] = keys
    dataset = project_selected(**args)
    keys.clear()
    assert len(dataset.selected_fields) == 7
    assert dataset.rows[0].verification is Verification.UNVERIFIED
    with pytest.raises(FrozenInstanceError):
        dataset.rows[0].fields[0].value = "changed"


@pytest.mark.parametrize("scope", ["all", "filtered-all", "single"])
def test_unproven_complete_scope_or_invalid_single_rejected(scope):
    with pytest.raises(ValueError):
        project_selected(**dict(fixture(), scope=scope))


@pytest.mark.parametrize("keys", [(), ("unknown-key",), ("id", "id")])
def test_invalid_fields_rejected(keys):
    with pytest.raises(ValueError):
        project_selected(**dict(fixture(), selected_keys=keys))


def test_stale_or_missing_revision_rejected():
    args = fixture()
    for revision in (RevisionContext(2, 6, 3), RevisionContext(None, 7, 3),
                     RevisionContext(2, 7, 2), None):
        results = (replace(args["results"][0], revision=revision), args["results"][1])
        with pytest.raises((ValueError, TypeError)):
            project_selected(**dict(args, results=results))


def test_incomplete_or_duplicate_records_rejected():
    args = fixture()
    for results in (args["results"][:1], (args["results"][0],)*2):
        with pytest.raises(ValueError):
            project_selected(**dict(args, results=results))
    with pytest.raises(ValueError):
        project_selected(**dict(args, ordered_refs=(args["ordered_refs"][0],)*2))


def test_single_selection_and_exact_source_binding():
    args = fixture()
    ref, result = args["ordered_refs"][0], args["results"][0]
    one = dict(args, scope="single", ordered_refs=(ref,), results=(result,))
    assert len(project_selected(**one).rows) == 1
    with pytest.raises(ValueError):
        project_selected(**dict(one, ordered_refs=(replace(ref, source_id=uuid4()),)))


def test_cancelled_result_and_unsafe_identity_catalog_rejected():
    args = fixture()
    with pytest.raises(ValueError):
        project_selected(**dict(args, results=(Result(ResultStatus.CANCELLED), args["results"][1])))
    with pytest.raises(ValueError):
        FieldSpec("private", ValueForm.IDENTITY, ("__dict__",))
