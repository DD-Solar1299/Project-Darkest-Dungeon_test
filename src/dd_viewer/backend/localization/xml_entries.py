"""Supported XML localization read subset. LOC/LOC2 are explicitly unsupported."""
from dataclasses import dataclass, field
from enum import Enum
import hashlib

from dd_viewer.backend.parser.formats import parse_xml, MAX_BYTES
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.file_ref import FileRef


class LocalizationStatus(str, Enum):
    OK = "OK"
    ERROR = "ERROR"
    UNSUPPORTED = "UNSUPPORTED"
    STALE = "STALE"
    MISSING = "MISSING"
    AMBIGUOUS = "AMBIGUOUS"
    UNKNOWN = "UNKNOWN"
    FALLBACK_ID = "FALLBACK_ID"


@dataclass(frozen=True, slots=True)
class LocalizationEntry:
    file_ref: FileRef
    language_raw: str
    language: str
    key: str
    occurrence: int
    text: str
    span: str
    fingerprint: Fingerprint


@dataclass(frozen=True, slots=True)
class LocalizationReport:
    file_ref: FileRef
    status: LocalizationStatus
    entries: tuple[LocalizationEntry, ...] = ()
    raw: bytes = field(default=b"", repr=False)
    diagnostics: tuple[str, ...] = ()


def read_localization(ref, raw):
    ref.require_exact()
    if not isinstance(raw, bytes):
        raise TypeError("immutable bytes required")
    if len(raw) > MAX_BYTES:
        return LocalizationReport(ref, LocalizationStatus.ERROR, diagnostics=("input limit",))
    fingerprint = Fingerprint(hashlib.sha256(raw).hexdigest())
    if ref.fingerprint is not None and ref.fingerprint != fingerprint:
        return LocalizationReport(ref, LocalizationStatus.STALE, raw=raw, diagnostics=("fingerprint changed",))
    if not ref.path.casefold().endswith(".string_table.xml"):
        return LocalizationReport(ref, LocalizationStatus.UNSUPPORTED, raw=raw, diagnostics=("unverified binary or XML format",))
    try:
        root = parse_xml(raw.decode("utf-8-sig"))
        if root["tag"] != "root":
            raise ValueError("unsupported localization root")
        entries, counts = [], {}
        for li, language in enumerate(root["children"]):
            lang = language["attributes"].get("id")
            if language["tag"] != "language" or not lang or not lang.strip():
                raise ValueError("unsupported language node")
            for ei, entry in enumerate(language["children"]):
                key = entry["attributes"].get("id")
                if entry["tag"] != "entry" or not key or not key.strip() or entry["children"]:
                    raise ValueError("unsupported entry shape")
                ident = (lang.casefold(), key)
                occurrence = counts.get(ident, 0)
                counts[ident] = occurrence + 1
                entries.append(LocalizationEntry(ref, lang, lang.casefold(), key, occurrence, entry["text"] or "",
                    f"language[{li}]/entry[{ei}]", fingerprint))
        return LocalizationReport(ref, LocalizationStatus.OK, tuple(entries), raw)
    except (ValueError, UnicodeError, RecursionError):
        return LocalizationReport(ref, LocalizationStatus.ERROR, raw=raw, diagnostics=("invalid or unsupported XML",))
    except Exception as exc:
        # ElementTree ParseError only; unexpected errors should propagate.
        import xml.etree.ElementTree as ET
        if not isinstance(exc, ET.ParseError):
            raise
        return LocalizationReport(ref, LocalizationStatus.ERROR, raw=raw, diagnostics=("invalid XML",))


@dataclass(frozen=True, slots=True)
class LocalizedValue:
    status: LocalizationStatus
    entries: tuple[LocalizationEntry, ...] = ()
    language: str | None = None
    fallback_step: int | None = None
    display_id: str | None = None


def resolve_localization(reports, *, source_id, key, selected, reference=None, data_id=None, coverage_complete=False):
    """Caller supplies exact source scope and coverage, no engine override or stored fallback."""
    reports = tuple(r for r in reports if r.file_ref.source_id == source_id)
    by_path = {}
    for report in reports:
        # A repeated identical report is not a second dialogue occurrence.
        previous = by_path.get(report.file_ref.path)
        if previous is not None and previous != report:
            return LocalizedValue(LocalizationStatus.UNKNOWN)
        by_path[report.file_ref.path] = report
    reports = tuple(by_path.values())
    languages = tuple(dict.fromkeys(x.casefold() for x in (selected, reference, "english") if x))
    incomplete = not coverage_complete or any(r.status is not LocalizationStatus.OK for r in reports)
    for step, language in enumerate(languages):
        candidates = tuple(e for r in reports for e in r.entries if e.language == language and e.key == key)
        if candidates:
            files = {(e.file_ref.source_id, e.file_ref.path) for e in candidates}
            if len(files) != 1:
                return LocalizedValue(LocalizationStatus.AMBIGUOUS, candidates, language, step)
            if incomplete:
                return LocalizedValue(LocalizationStatus.UNKNOWN, candidates, language, step)
            return LocalizedValue(LocalizationStatus.OK, candidates, language, step)
        if incomplete:
            return LocalizedValue(LocalizationStatus.UNKNOWN)
    return LocalizedValue(LocalizationStatus.FALLBACK_ID if data_id is not None else LocalizationStatus.MISSING,
        fallback_step=len(languages), display_id=data_id)


def read_entry(scope, entry):
    from dd_viewer.backend.io_readonly import read_scope
    if entry.ref.fingerprint is None:
        return LocalizationReport(entry.ref, LocalizationStatus.STALE, diagnostics=("fingerprint missing",))
    try:
        raw = read_scope(scope, entry.ref, max_bytes=MAX_BYTES)
    except (ValueError, OSError):
        return LocalizationReport(entry.ref, LocalizationStatus.ERROR, diagnostics=("read failure",))
    return read_localization(entry.ref, raw)


def resolve_entry(report, *, language, key, occurrence, expected_fingerprint):
    """Exact entry lookup in one pinned file; never applies display fallback."""
    if type(occurrence) is not int or occurrence < 0:
        raise ValueError("nonnegative occurrence required")
    if not isinstance(expected_fingerprint, Fingerprint):
        raise TypeError("expected fingerprint required")
    if report.status is not LocalizationStatus.OK:
        return LocalizedValue(report.status)
    actual = Fingerprint(hashlib.sha256(report.raw).hexdigest())
    if actual != expected_fingerprint:
        return LocalizedValue(LocalizationStatus.STALE)
    matches = tuple(e for e in report.entries if e.language == language.casefold()
        and e.key == key and e.occurrence == occurrence and e.fingerprint == actual)
    if len(matches) > 1:
        return LocalizedValue(LocalizationStatus.AMBIGUOUS, matches, language.casefold())
    if not matches:
        return LocalizedValue(LocalizationStatus.MISSING)
    return LocalizedValue(LocalizationStatus.OK, matches, matches[0].language, 0)
