"""I10 isolated document projection candidate; no file I/O or export authority.

Only explicit single/selected A06 record results are supported. A future trusted
snapshot issuer must handle complete query scopes, source authorization, freshness,
field registry, localization, and approval. This is not the shared wire DTO.
"""
from collections.abc import Mapping
from dataclasses import dataclass
from enum import Enum
from math import isfinite

from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, require_text
from dd_viewer.shared.models.snapshot import Verification


class FieldStatus(str, Enum):
    PRESENT = "PRESENT"
    MISSING = "MISSING"
    UNKNOWN = "UNKNOWN"
    UNSUPPORTED = "UNSUPPORTED"


class ValueForm(str, Enum):
    IDENTITY = "IDENTITY"
    RAW = "RAW"
    PARSED = "PARSED"


@dataclass(frozen=True, slots=True)
class FieldSpec:
    """Backend-owned allowlist entry, not a user-controlled arbitrary path."""
    key: str
    form: ValueForm
    path: tuple[str, ...]
    unit: str | None = None

    def __post_init__(self):
        require_text(self.key, "field key")
        if not isinstance(self.form, ValueForm) or type(self.path) is not tuple or not self.path:
            raise ValueError("typed form and nonempty immutable path required")
        for part in self.path:
            require_text(part, "field path")
        if self.form is ValueForm.IDENTITY and self.path not in (
            ("data_id",), ("entity_type",), ("source",), ("source_mod_id",)
        ):
            raise ValueError("unsupported identity field")
        if self.unit is not None:
            require_text(self.unit, "unit")


@dataclass(frozen=True, slots=True)
class FieldValue:
    spec: FieldSpec
    status: FieldStatus
    value: str | int | float | bool | None


@dataclass(frozen=True, slots=True)
class DocumentRow:
    ref: RecordRef
    revision: RevisionContext
    fields: tuple[FieldValue, ...]
    verification: Verification
    # Keep evidence location only; never disclose unselected raw evidence values.
    evidence_locations: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True, slots=True)
class DocumentDatasetCandidate:
    scope: str
    index_revision: int
    language: str
    selected_fields: tuple[FieldSpec, ...]
    rows: tuple[DocumentRow, ...]
    schema_version: int = 1
    # Not a product receipt, authorization or claim of verified semantics.


def _value(record, spec):
    if spec.form is ValueForm.IDENTITY:
        value = getattr(record.ref, spec.path[0])
        if spec.path == ("source",):
            value = value.value
    else:
        value = record.raw_data if spec.form is ValueForm.RAW else record.parsed_data
        for part in spec.path:
            if not isinstance(value, Mapping):
                return FieldValue(spec, FieldStatus.UNSUPPORTED, None)
            if part not in value:
                return FieldValue(spec, FieldStatus.MISSING, None)
            value = value[part]
    if value is None:
        return FieldValue(spec, FieldStatus.UNKNOWN, None)
    if type(value) not in (str, int, float, bool) or (type(value) is float and not isfinite(value)):
        return FieldValue(spec, FieldStatus.UNSUPPORTED, None)
    return FieldValue(spec, FieldStatus.PRESENT, value)


def project_selected(*, scope, ordered_refs, results, index_revision, language,
                     field_catalog, selected_keys):
    """Freeze a bounded ordered projection from already authorized record results.

    Cannot validate origin or freshness itself: A18 must enforce those before use.
    Incomplete/partial results are rejected; a later adapter must preserve diagnostics.
    No all/filtered-all claims, no arbitrary traversal or image resolution.
    """
    if scope not in ("single", "selected"):
        raise ValueError("complete query scopes not supported by isolated candidate")
    if type(index_revision) is not int or index_revision < 0:
        raise ValueError("nonnegative index revision required")
    require_text(language, "language")
    # Materialize once so caller mutation cannot change the projection.
    refs, inputs, catalog, keys = map(tuple, (ordered_refs, results, field_catalog, selected_keys))
    if not refs or (scope == "single" and len(refs) != 1):
        raise ValueError("invalid record selection")
    if any(not isinstance(ref, RecordRef) or ref.record_revision is None for ref in refs):
        raise ValueError("exact revision-bound record required")
    if len({ref.record_id for ref in refs}) != len(refs):
        raise ValueError("duplicate record selection")
    if not keys or any(type(key) is not str or not key.strip() for key in keys) or len(set(keys)) != len(keys):
        raise ValueError("unique nonempty field selection required")
    if any(not isinstance(spec, FieldSpec) for spec in catalog):
        raise TypeError("typed field catalog required")
    by_key = {spec.key: spec for spec in catalog}
    if len(by_key) != len(catalog) or any(key not in by_key for key in keys):
        raise ValueError("duplicate catalog or unsupported field")
    fields = tuple(by_key[key] for key in keys)
    if len(inputs) != len(refs):
        raise ValueError("incomplete selection")
    by_ref = {}
    for result in inputs:
        if not isinstance(result, Result) or result.status is not ResultStatus.OK or result.warnings:
            raise ValueError("complete warning-free record result required")
        record, revision = result.data, result.revision
        if not isinstance(record, RecordSnapshot) or not isinstance(revision, RevisionContext):
            raise TypeError("record snapshot and typed revision required")
        if (revision.index_revision != index_revision or revision.source_revision is None
                or revision.record_revision is None or revision.record_revision != record.ref.record_revision):
            raise ValueError("stale or incomplete revision")
        if record.ref in by_ref:
            raise ValueError("duplicate record result")
        by_ref[record.ref] = result
    if set(by_ref) != set(refs):
        raise ValueError("selection/result mismatch")
    rows = []
    for ref in refs:
        result = by_ref[ref]
        # Evidence locations are retained only if explicitly selected in a later
        # approved field adapter; this candidate deliberately does not export them.
        rows.append(DocumentRow(ref, result.revision,
                    tuple(_value(result.data, spec) for spec in fields), result.verification))
    return DocumentDatasetCandidate(scope, index_revision, language, fields, tuple(rows))
