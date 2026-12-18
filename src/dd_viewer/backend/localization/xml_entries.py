"""Supported XML localization read subset. LOC/LOC2 are explicitly unsupported."""
import hashlib

from dd_viewer.backend.parser.formats import parse_xml, MAX_BYTES
from dd_viewer.shared.models.identity import Fingerprint


from dd_viewer.shared.models.localization import LocalizationStatus, LocalizationEntry, LocalizationReport, LocalizedValue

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


# R06/R07 observed subset, not the full native token grammar. Unknown syntax
# deliberately requires review. XML text has parser-normalized line endings.
import re
from collections import Counter, defaultdict
from dd_viewer.shared.models.localization import LocalizationIntegrity, LocalizationIssue

_PROTECTED = re.compile(
    r'%\+d|%[sd%]|\{colour_start\|[^{}\r\n|]+\}|\{colour_end\}'
    r'|\\n|\n|%|\{[^{}\r\n]*\}|[{}]|<[^<>\r\n]*>|[<>]|\\[^\r\n]?'
)
_MAX_DIAGNOSTIC_ENTRIES = 25000
_MAX_DIAGNOSTIC_CHARS = 2 * 1024 * 1024
_MAX_DIAGNOSTIC_ISSUES = 500


def _protected_signature(text):
    tokens, unknown = [], False
    depth, unbalanced = 0, False
    for match in _PROTECTED.finditer(text):
        token = match.group()
        if token in ("%s", "%d", "%+d", "%%", "\\n", "\n"):
            tokens.append(token)
        elif re.fullmatch(r"\{colour_start\|[^{}\r\n|]+\}",token):
            tokens.append(token)
            depth += 1
        elif token == "{colour_end}":
            tokens.append(token)
            if not depth:unbalanced=True
            else:depth -= 1
        else:
            unknown = True
    return tuple(tokens), unknown, unbalanced or depth!=0


def diagnose_localization(report, *, source_language, target_language,
                          expected_fingerprint, cancelled=lambda:False):
    """R06/R07 exact single-file diagnostic; no fallback, edits or repair."""
    if not isinstance(report, LocalizationReport):
        raise TypeError("typed localization report required")
    if not isinstance(expected_fingerprint, Fingerprint):
        raise TypeError("expected fingerprint required")
    if any(not isinstance(v,str) or not v.strip() or len(v)>64
           for v in (source_language,target_language)):
        raise ValueError("explicit language pair required")
    source_language, target_language = source_language.casefold(), target_language.casefold()
    if source_language == target_language:
        raise ValueError("distinct languages required")
    ref=report.file_ref
    ref.require_exact()
    def result(status, **kwargs):
        return LocalizationIntegrity(ref,source_language,target_language,status,**kwargs)
    if cancelled():raise InterruptedError()
    if report.status is not LocalizationStatus.OK:
        return result(report.status.value)
    if ref.fingerprint!=expected_fingerprint or hashlib.sha256(report.raw).hexdigest()!=expected_fingerprint.digest:
        return result("STALE")
    if len(report.raw)>MAX_BYTES or len(report.entries)>_MAX_DIAGNOSTIC_ENTRIES:
        return result("LIMITED",truncated=True)
    # Re-read the pinned bytes using the existing strict reader. Never trust
    # caller-altered entries or infer absence from an incomplete report.
    checked=read_localization(ref,report.raw)
    if checked.status is not LocalizationStatus.OK or checked.entries!=report.entries:
        return result("UNAVAILABLE")
    if cancelled():raise InterruptedError()
    # Empty language blocks and duplicate blocks cannot be derived solely
    # from entry rows. Parse the same bytes, never another file or revision.
    root=parse_xml(report.raw.decode("utf-8-sig"))
    blocks=Counter(node["attributes"]["id"].casefold() for node in root["children"])
    issues=[]
    issue_count=0
    error_count=0
    def add(code,severity,key=None,a=(),b=()):
        nonlocal issue_count,error_count
        issue_count+=1
        error_count+=severity=="ERROR"
        if len(issues)<_MAX_DIAGNOSTIC_ISSUES:
            issues.append(LocalizationIssue(code,severity,key,len(a) if key is not None else None,
                len(b) if key is not None else None,tuple(e.span for e in a[:8]),tuple(e.span for e in b[:8])))
    for lang,side in ((source_language,"SOURCE"),(target_language,"TARGET")):
        if blocks[lang]==0:add(side+"_LANGUAGE_MISSING","ERROR")
        elif blocks[lang]>1:add(side+"_LANGUAGE_BLOCK_AMBIGUOUS","REVIEW")
    left,right=defaultdict(list),defaultdict(list)
    left_order,right_order=[],[]
    budget=0
    for entry in report.entries:
        if cancelled():raise InterruptedError()
        if entry.language==source_language:
            left[entry.key].append(entry);left_order.append(entry.key)
        elif entry.language==target_language:
            right[entry.key].append(entry);right_order.append(entry.key)
        else:continue
        budget+=len(entry.text)
        if budget>_MAX_DIAGNOSTIC_CHARS:
            return result("LIMITED",truncated=True)
    if any(blocks[lang]!=1 for lang in (source_language,target_language)):
        return result("LANGUAGE_UNAVAILABLE" if any(blocks[lang]==0 for lang in (source_language,target_language))
                      else "LANGUAGE_AMBIGUOUS",source_entries=len(left_order),target_entries=len(right_order),
                      issues=tuple(issues),issue_count=issue_count)
    if not left_order:add("SOURCE_LANGUAGE_EMPTY","REVIEW")
    if not right_order:add("TARGET_LANGUAGE_EMPTY","REVIEW")
    missing=extra=compared=0
    # Multiset counts in both directions. Repeated IDs are not errors per se,
    # but equal counts/order cannot prove which dialogue translation matches.
    for key in dict.fromkeys((*left_order,*right_order)):
        if cancelled():raise InterruptedError()
        a,b=left.get(key,()),right.get(key,())
        if len(a)>len(b):
            missing+=len(a)-len(b);add("MISSING_OCCURRENCES","ERROR",key,a,b)
        if len(b)>len(a):
            extra+=len(b)-len(a);add("EXTRA_OCCURRENCES","ERROR",key,a,b)
        if any(not e.text.strip() for e in a):add("SOURCE_EMPTY","REVIEW",key,a,b)
        if any(not e.text.strip() for e in b):add("TARGET_EMPTY","REVIEW",key,a,b)
        if len(a)>1 or len(b)>1:
            add("DUPLICATE_ALIGNMENT_UNVERIFIED","REVIEW",key,a,b)
            continue
        if len(a)!=1 or len(b)!=1:continue
        compared+=1
        sa,ua,ba=_protected_signature(a[0].text)
        sb,ub,bb=_protected_signature(b[0].text)
        if sa!=sb:add("PROTECTED_SIGNATURE_MISMATCH","ERROR",key,a,b)
        if ba or bb:add("COLOUR_BALANCE_INVALID","ERROR",key,a,b)
        if ua or ub:add("UNKNOWN_TOKEN_SYNTAX","REVIEW",key,a,b)
    if missing==0 and extra==0 and left_order!=right_order:
        add("KEY_ORDER_CHANGED","REVIEW")
    status=("ISSUES_OBSERVED" if error_count else "REVIEW_REQUIRED" if issue_count
            else "NO_ISSUES_IN_SUPPORTED_CHECKS")
    return result(status,source_entries=len(left_order),target_entries=len(right_order),
        compared_unique_keys=compared,missing_occurrences=missing,extra_occurrences=extra,
        issues=tuple(issues),issue_count=issue_count,truncated=issue_count>len(issues))
