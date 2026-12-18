"""Isolated I10 human-readable display candidate, not a product issuer or wire DTO.

The caller supplies a backend-owned fixture catalog and source observations.
No domain inference, game calculations, title lookup, images or filesystem access.
"""
from dataclasses import dataclass, replace

from dd_viewer.backend.services.common.document_dataset import (
    DocumentDatasetCandidate, FieldSpec, FieldStatus, FieldValue,
)
from dd_viewer.backend.services.common.document_template import _validate_dataset
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

TITLE = "문서 출력 (표시 검토용)"
MAX_RECORDS = 512
MAX_FIELDS = 20000
MAX_TEXT = 160000
SOURCE_LABELS = {
    SourceType.BASE_GAME: "원본 게임",
    SourceType.LOCAL_MOD: "로컬 모드",
    SourceType.STEAM_MOD: "Steam 모드",
    SourceType.USER_CUSTOM: "커스텀 모드",
}
UNAVAILABLE = {
    FieldStatus.MISSING: "미기록",
    FieldStatus.UNKNOWN: "미확인",
    FieldStatus.UNSUPPORTED: "미지원",
}


def visible_text(value):
    """Render literal text, visibly escaping control and line formatting characters."""
    if type(value) is not str:
        raise TypeError("text required")
    value.encode("utf-8", errors="strict")
    if any(ord(c) in (0xFFFE, 0xFFFF) for c in value):
        raise ValueError("unsupported XML character")
    return "".join(
        "\\\\" if c == "\\" else "\\u%04x" % ord(c)
        if ord(c) < 32 or 0x7F <= ord(c) <= 0x9F or ord(c) in (
            0x061C, 0x200E, 0x200F, *range(0x2028, 0x202F), *range(0x2066, 0x206A), 0xFEFF,
        ) else c for c in value
    )


@dataclass(frozen=True, slots=True)
class DisplayField:
    spec: FieldSpec
    label: str
    group: str
    requires: tuple[str, ...] = ()


@dataclass(frozen=True, slots=True)
class SourceTitle:
    """Revision-bound fixture observation, not independently authenticated metadata."""
    source_id: object
    source: SourceType
    revision: int
    title: str | None = None
    folder: str | None = None


@dataclass(frozen=True, slots=True)
class DisplayPlan:
    dataset: DocumentDatasetCandidate
    fields: tuple[DisplayField, ...]
    name_key: str
    sources: tuple[SourceTitle, ...] = ()


@dataclass(frozen=True, slots=True)
class DisplayBatchPlan:
    """Ordered independently shaped single-record plans; not an issuer."""
    plans: tuple[DisplayPlan, ...]


@dataclass(frozen=True, slots=True)
class DisplayCell:
    group: str
    label: str
    field: FieldValue

    @property
    def text(self):
        f = self.field
        if f.status is not FieldStatus.PRESENT:
            return "[" + UNAVAILABLE[f.status] + "]"
        v = f.value
        if type(v) is str:
            value = visible_text(v) if v else "[빈 문자열]"
        elif type(v) is bool:
            value = "true" if v else "false"
        else:
            value = repr(v)
        return value + (" " + visible_text(f.spec.unit) if f.spec.unit else "")


@dataclass(frozen=True, slots=True)
class DisplayRecord:
    number: int
    name: str
    source: str
    title: str
    warning: str
    cells: tuple[DisplayCell, ...]

    @property
    def context(self):
        return f"출처: {self.source} / {self.title}" + (
            f" | {self.warning}" if self.warning else ""
        )


def display_records(plan):
    """Rebuild display from immutable selected data at each renderer boundary.

    Not a proof of authorization, source authenticity, or verified game semantics.
    """
    if isinstance(plan, DisplayBatchPlan):
        return _batch_records(plan)
    if not isinstance(plan, DisplayPlan):
        raise TypeError("display plan required")
    data = plan.dataset
    _validate_dataset(data)
    if len(data.rows) > MAX_RECORDS or len(data.rows) * len(data.selected_fields) > MAX_FIELDS:
        raise ValueError("display fixture limit")
    if type(plan.fields) is not tuple or type(plan.sources) is not tuple:
        raise TypeError("immutable display catalog and source observations required")
    if any(not isinstance(f, DisplayField) or not isinstance(f.spec, FieldSpec) for f in plan.fields):
        raise TypeError("typed display catalog required")
    catalog = {f.spec.key: f for f in plan.fields}
    if len(catalog) != len(plan.fields):
        raise ValueError("duplicate display field")
    selected = {s.key: s for s in data.selected_fields}
    if plan.name_key not in selected or any(
        key not in catalog or catalog[key].spec != spec for key, spec in selected.items()
    ):
        raise ValueError("unapproved display selection")
    for f in plan.fields:
        if not f.label.strip() or not f.group.strip() or type(f.requires) is not tuple:
            raise ValueError("invalid display definition")
        visible_text(f.label)
        visible_text(f.group)
        if f.spec.key in selected and any(k not in selected for k in f.requires):
            raise ValueError("required context not selected")
    titles = {}
    for source in plan.sources:
        if not isinstance(source, SourceTitle) or source.source not in SOURCE_LABELS:
            raise ValueError("invalid source title observation")
        key = (source.source_id, source.source, source.revision)
        if key in titles or type(source.revision) is not int or source.revision < 0:
            raise ValueError("duplicate or invalid source observation")
        for v in (source.title, source.folder):
            if v is not None:
                visible_text(v)
        if source.folder and any(c in source.folder for c in ("/", "\\", ":")):
            raise ValueError("folder fallback must be a name, not a path")
        titles[key] = source
    expected_keys = {(r.ref.source_id, r.ref.source, r.revision.source_revision) for r in data.rows}
    if not set(titles).issubset(expected_keys):
        raise ValueError("unbound or stale source observation")
    records = []
    total = 0
    for i, row in enumerate(data.rows, 1):
        if row.ref.source not in SOURCE_LABELS:
            raise ValueError("unsupported display source")
        cells = {c.spec.key: c for c in row.fields}
        name = cells[plan.name_key]
        if name.status is not FieldStatus.PRESENT or type(name.value) is not str or not name.value.strip():
            raise ValueError("display name required")
        for key in selected:
            if any(cells[k].status is not FieldStatus.PRESENT for k in catalog[key].requires):
                raise ValueError("required context unavailable")
        observation = titles.get((row.ref.source_id, row.ref.source, row.revision.source_revision))
        if row.ref.source is SourceType.BASE_GAME:
            title = "Darkest Dungeon"
        elif observation and observation.title and observation.title.strip():
            title = visible_text(observation.title)
        elif observation and observation.folder and observation.folder.strip():
            title = visible_text(observation.folder) + " (폴더명; 모드명 미확인)"
        else:
            title = "모드명 미확인"
        result = DisplayRecord(i, visible_text(name.value), SOURCE_LABELS[row.ref.source], title,
            "" if row.verification is Verification.VERIFIED else "검증 미완료",
            tuple(DisplayCell(visible_text(catalog[c.spec.key].group),
                visible_text(catalog[c.spec.key].label), c)
                for c in row.fields if c.spec.key != plan.name_key))
        total += len(result.name) + len(result.context)
        total += sum(len(c.group) + len(c.label) + len(c.text) for c in result.cells)
        if total > MAX_TEXT:
            raise ValueError("display fixture text limit")
        records.append(result)
    return tuple(records)


def record_lines(record):
    """Ordered visible lines shared by page and text layouts."""
    lines = []
    previous = None
    for cell in record.cells:
        if cell.group != previous:
            lines.append(f"[{cell.group}]")
            previous = cell.group
        lines.append(f"{cell.label}: {cell.text}")
    return tuple(lines)


def _batch_records(batch):
    if type(batch.plans) is not tuple or not 1 <= len(batch.plans) <= MAX_RECORDS:
        raise ValueError("invalid batch size or immutable plan sequence")
    seen, revisions, titles = set(), {}, {}
    context = None
    records = []
    field_count = text_count = 0
    for plan in batch.plans:
        if not isinstance(plan, DisplayPlan):
            raise TypeError("batch requires single display plans")
        data = plan.dataset
        _validate_dataset(data)
        if data.scope != "single" or len(data.rows) != 1:
            raise ValueError("batch requires exact single-record plans")
        key = (data.index_revision, data.language)
        if context is None:
            context = key
        elif key != context:
            raise ValueError("batch index or language mismatch")
        row = data.rows[0]
        if row.ref.record_id in seen:
            raise ValueError("duplicate batch record")
        seen.add(row.ref.record_id)
        revision = (row.ref.source, row.revision.source_revision, row.revision.workspace_revision)
        source_id = row.ref.source_id
        if source_id in revisions and revisions[source_id] != revision:
            raise ValueError("batch source revision mismatch")
        revisions[source_id] = revision
        record, = display_records(plan)
        observation = plan.sources[0] if plan.sources else None
        if source_id in titles and titles[source_id] != observation:
            raise ValueError("batch source title mismatch")
        titles[source_id] = observation
        field_count += len(data.selected_fields)
        text_count += len(record.name) + len(record.context) + sum(
            len(c.group) + len(c.label) + len(c.text) for c in record.cells)
        if field_count > MAX_FIELDS or text_count > MAX_TEXT:
            raise ValueError("batch aggregate display limit")
        records.append(replace(record, number=len(records) + 1))
    return tuple(records)


def display_counts(plan):
    """After layout validation: scalar column count or batch occurrence count."""
    if isinstance(plan, DisplayBatchPlan):
        return len(plan.plans), sum(len(p.dataset.selected_fields) for p in plan.plans)
    if not isinstance(plan, DisplayPlan):
        raise TypeError("display plan required")
    return len(plan.dataset.rows), len(plan.dataset.selected_fields)
