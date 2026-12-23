"""Write a broken ``string_table.xml`` again from the entries that can still be read in it.

The game's tool and this program refuse a table with one bad character, and then every text in it shows
as a blue ``<id>``. The entries are found by their tags, not by the XML structure, so one bad entry
does not take the others along. Comments and spacing are not kept.
"""
from dataclasses import dataclass, field
from html import unescape
import re

from dd_viewer.backend.localization.loc2 import Loc2Error, table_entries
from dd_viewer.backend.localization.loc2_import import _FORBIDDEN, write_table
from dd_viewer.backend.parser.formats import MAX_BYTES

FIXES = ("ENCODING", "BAD_CHARACTER", "TAG", "NO_ID", "NO_LANGUAGE", "NO_CDATA_END", "NO_ENTRY_END", "NO_LANGUAGE_END",
    "SPECIAL_CHARACTER", "STRUCTURE")
MAX_FIXES = 200
_PART = re.compile(r"(?P<comment><!--.*?-->)|<(?P<tag>language|entry)\b(?P<attributes>[^<>]*)(?P<end>>?)|(?P<close></language\s*>?)",
    re.S | re.I)
_ID = re.compile("""\\bid\\s*=\\s*(?:"([^"]*)"|'([^']*)'|[\u201c\u201d]([^\u201c\u201d]*)[\u201c\u201d]|["']?([^\\s"'/]+))""", re.I)
_CDATA = re.compile(r"\s*<!?\[?\s*CDATA\s*\[", re.I)
_STOP = re.compile(r"</?\s*(?:entry|language|root)\b", re.I)
_CLOSE_ENTRY = re.compile(r"\s*</\s*entry\s*>", re.I)
_MARKUP = re.compile(r"<|&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9A-Fa-f]+);)")


@dataclass(frozen=True, slots=True)
class Repair:
    tables: dict                             # {language: [(id, text), ...]}
    fixes: tuple                             # (code, line number, id)
    fixes_total: int
    content: bytes = field(repr=False)


def _decode(raw):
    """(text, clean). Tables saved by an editor in another encoding are the usual reason for broken letters."""
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace"), False
    for encoding in ("utf-8-sig", "cp949", "gb18030"):
        try:
            return raw.decode(encoding), encoding == "utf-8-sig"
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), False


def needs_repair(raw):
    try:
        table_entries(raw)
    except Loc2Error:
        return True
    return False


def repair_table(raw, language="english"):
    """``language``: used for entries that stand outside any language block."""
    if len(raw) > MAX_BYTES:
        raise Loc2Error("INVALID_XML", "input limit")
    text, clean = _decode(raw)
    fixes, total = [], 0

    def fix(code, at, key=""):
        nonlocal total
        total += 1
        if len(fixes) < MAX_FIXES:
            fixes.append((code, text.count("\n", 0, at) + 1, key))
    if not clean:
        fix("ENCODING", 0)
    tables, current, at = {}, None, 0
    while match := _PART.search(text, at):
        at = match.end()
        if match["comment"]:
            continue
        if match["close"]:
            current = None
            continue
        found = _ID.search(match["attributes"])
        name = next((unescape(g) for g in found.groups() if g is not None), "").strip() if found else ""
        if not match["end"] or found and found[1] is None and found[2] is None:
            fix("TAG", match.start(), name)
        if match["tag"].casefold() == "language":
            if current is not None:
                fix("NO_LANGUAGE_END", match.start(), name)
            if not re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*", name):
                fix("NO_LANGUAGE", match.start())
                name = language
            current = tables.setdefault(name.casefold(), [])
            continue
        value, at = _value(text, match, lambda code, where, name=name: fix(code, where, name))
        if not name:
            fix("NO_ID", match.start())          # nothing in the game could ask for it
            continue
        if current is None:
            fix("NO_LANGUAGE", match.start(), name)
            current = tables.setdefault(language, [])
        if _FORBIDDEN.search(value):
            fix("BAD_CHARACTER", match.start(), name)
            value = _FORBIDDEN.sub("", value)
        current.append((name, value))
    tables = {name: rows for name, rows in tables.items() if rows}
    if not tables:
        raise Loc2Error("NO_ENTRIES")
    if not total and needs_repair(raw):
        fix("STRUCTURE", len(text))              # the rest of the file, e.g. a missing </root>
    content = write_table(tables)
    if {k: v for k, v in table_entries(content).items()} != tables:
        raise Loc2Error("INVALID_XML", "not repaired")
    return Repair(tables, tuple(fixes), total, content)


def _value(text, match, fix):
    """(text of the entry, position after it)."""
    start = match.end()
    if match["attributes"].rstrip().endswith("/") and match["end"]:
        return "", start
    opened = _CDATA.match(text, start)
    if opened is None:
        stop = _STOP.search(text, start)
        end = stop.start() if stop else len(text)
        value = text[start:end]
        if _MARKUP.search(value):
            fix("SPECIAL_CHARACTER", start)
        value = unescape(value)
    else:
        if opened.group().strip() != "<![CDATA[":
            fix("TAG", start)
        value, end = "", opened.end()
        while True:
            close = text.find("]]>", end)
            stop = _STOP.search(text, end)
            # A stop word before "]]>" belongs to the text only when the entry really ends right after "]]>".
            if close < 0 or stop and stop.start() < close and re.match(r"</?\s*(?:entry|language|root)\b[^<>]*>", stop.group() + text[stop.end():close], re.I):
                last = stop.start() if stop else len(text)
                fix("NO_CDATA_END", start)
                value += re.sub(r"\]{1,2}>?\s*\Z", "", text[end:last].rstrip())
                end = last
                break
            value += text[end:close]
            end = close + 3
            if not text.startswith("<![CDATA[", end):
                break
            end += 9
    closed = _CLOSE_ENTRY.match(text, end)
    if closed is None:
        fix("NO_ENTRY_END", end)
    return value, closed.end() if closed else end
