"""I10 logical template foundation. No renderer, file I/O, or authority.

Format, document type and layout are separate. Only the read-only generic detail
fixture is registered; V2 domain templates, custom CRUD and physical page rules
are intentionally not enabled. Logical blocks are not pages or sheets.
"""
from dataclasses import dataclass
from enum import Enum
from math import isfinite

from dd_viewer.backend.services.common.document_dataset import (
    DocumentDatasetCandidate, DocumentRow, FieldSpec, FieldStatus, FieldValue,
)
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, require_text
from dd_viewer.shared.models.snapshot import Verification


class DocumentFormat(str, Enum):
    PPTX = "pptx"
    XLSX = "xlsx"
    DOCX = "docx"
    TXT = "txt"


class DocumentType(str, Enum):
    GUIDE = "guide"
    DETAIL = "detail"
    COMPARISON = "comparison"
    VALIDATION = "validation"


class LayoutKind(str, Enum):
    CARD = "card"
    TABLE = "table"
    SECTION = "section"
    TEXT = "text"


@dataclass(frozen=True, slots=True)
class TemplateSpec:
    template_id: str
    version: int
    document_type: DocumentType
    format: DocumentFormat
    layout: LayoutKind
    records_per_block: int


# Internal fixture budgets, not approved physical pagination or document limits.
# Tuple + frozen specs: no external template loading, registration or editing.
_BUILTINS = (
    TemplateSpec("generic-detail", 1, DocumentType.DETAIL, DocumentFormat.PPTX, LayoutKind.CARD, 1),
    TemplateSpec("generic-detail", 1, DocumentType.DETAIL, DocumentFormat.XLSX, LayoutKind.TABLE, 100),
    TemplateSpec("generic-detail", 1, DocumentType.DETAIL, DocumentFormat.DOCX, LayoutKind.SECTION, 1),
    TemplateSpec("generic-detail", 1, DocumentType.DETAIL, DocumentFormat.TXT, LayoutKind.TEXT, 20),
)


def available_templates():
    """Read-only internal capability inventory; not a product UI binding."""
    return _BUILTINS


def resolve_template(*, template_id, version, document_type, format):
    require_text(template_id, "template ID")
    if type(version) is not int or version < 1:
        raise ValueError("positive exact template version required")
    if not isinstance(document_type, DocumentType) or not isinstance(format, DocumentFormat):
        raise TypeError("typed document type and format required")
    for spec in _BUILTINS:
        if (spec.template_id, spec.version, spec.document_type, spec.format) == (
            template_id, version, document_type, format
        ):
            return spec
    raise ValueError("unsupported template/type/format/version; no fallback")


@dataclass(frozen=True, slots=True)
class LogicalBlock:
    ordinal: int
    first_row: int
    stop_row: int
    layout: LayoutKind


@dataclass(frozen=True, slots=True)
class FieldStatusCount:
    status: FieldStatus
    count: int


@dataclass(frozen=True, slots=True)
class RenderPlanCandidate:
    template: TemplateSpec
    dataset: DocumentDatasetCandidate
    blocks: tuple[LogicalBlock, ...]
    status_counts: tuple[FieldStatusCount, ...]
    unverified_rows: int
    # Physical size, overflow, font, locale fallback, image rights and output
    # validation belong to later renderers and product orchestration.
    physical_page_count: int | None = None
    physical_sheet_count: int | None = None


def _validate_dataset(dataset):
    """Structural recheck at the internal candidate boundary, not origin proof."""
    if not isinstance(dataset, DocumentDatasetCandidate):
        raise TypeError("document dataset candidate required")
    if type(dataset.schema_version) is not int or dataset.schema_version != 1:
        raise ValueError("unsupported dataset version")
    if dataset.scope not in ("single", "selected"):
        raise ValueError("unsupported scope")
    if type(dataset.index_revision) is not int or dataset.index_revision < 0:
        raise ValueError("invalid index revision")
    require_text(dataset.language, "language")
    specs, rows = dataset.selected_fields, dataset.rows
    if type(specs) is not tuple or not specs or any(not isinstance(s, FieldSpec) for s in specs):
        raise ValueError("immutable selected fields required")
    if len({s.key for s in specs}) != len(specs):
        raise ValueError("duplicate selected fields")
    if type(rows) is not tuple or not rows or (dataset.scope == "single" and len(rows) != 1):
        raise ValueError("immutable nonempty row selection required")
    seen = set()
    for row in rows:
        if not isinstance(row, DocumentRow) or not isinstance(row.ref, RecordRef):
            raise TypeError("typed document row and record required")
        if row.ref.record_id in seen:
            raise ValueError("duplicate record")
        seen.add(row.ref.record_id)
        rev = row.revision
        if (not isinstance(rev, RevisionContext) or rev.index_revision != dataset.index_revision
                or rev.source_revision is None or rev.record_revision is None
                or rev.record_revision != row.ref.record_revision):
            raise ValueError("stale or incomplete revision")
        if not isinstance(row.verification, Verification):
            raise TypeError("typed verification required")
        # Current projection deliberately does not support evidence output.
        if type(row.evidence_locations) is not tuple or row.evidence_locations:
            raise ValueError("evidence adapter not supported")
        if type(row.fields) is not tuple or any(not isinstance(f, FieldValue) for f in row.fields):
            raise TypeError("immutable field values required")
        if tuple(f.spec for f in row.fields) != specs:
            raise ValueError("field selection/order mismatch")
        for cell in row.fields:
            if not isinstance(cell.status, FieldStatus):
                raise TypeError("typed field status required")
            if cell.status is FieldStatus.PRESENT:
                if type(cell.value) not in (str, int, float, bool):
                    raise ValueError("present scalar required")
                if type(cell.value) is float and not isfinite(cell.value):
                    raise ValueError("finite scalar required")
            elif cell.value is not None:
                raise ValueError("unavailable field must not contain a value")


def plan_document(dataset, *, template_id, version, document_type, format):
    """Create deterministic logical blocks without dropping or reordering cells."""
    spec = resolve_template(template_id=template_id, version=version,
                            document_type=document_type, format=format)
    _validate_dataset(dataset)
    count = len(dataset.rows)
    blocks = tuple(LogicalBlock(i + 1, start, min(count, start + spec.records_per_block), spec.layout)
                   for i, start in enumerate(range(0, count, spec.records_per_block)))
    totals = {status: 0 for status in FieldStatus}
    for row in dataset.rows:
        for cell in row.fields:
            totals[cell.status] += 1
    return RenderPlanCandidate(spec, dataset, blocks,
        tuple(FieldStatusCount(status, totals[status]) for status in FieldStatus),
        sum(row.verification is not Verification.VERIFIED for row in dataset.rows))
