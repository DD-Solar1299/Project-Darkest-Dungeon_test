"""Compiled localization (.loc2) reader and writer.

The game reads ``<name>_<language>.loc2``; people edit ``<name>.string_table.xml``. Format, as
checked against the game's own files and published mods (docs/architecture/LOC2-FORMAT-20261222.md).
All integers are little-endian uint32:

    0x0000  3 offsets: value lists, string infos, string data
    0x000C  512 buckets (file offset of first record, record count), index = key hash >> 23
    0x100C  records (key hash, value list index, 1), ascending by hash
            value lists (first string index, string count): repeated ids keep their XML order
            string infos (offset in string data, byte length with NUL, flags)
            UTF-8 strings, NUL terminated

``{colour_start|name}`` becomes ``<c>`` + six bytes holding the name's hash (6 bits each, low
bits first, + 65, so a byte can be 0x80 and the string is not always valid UTF-8);
``{colour_end}`` becomes ``</c>``. ``{?name}`` only labels the ``%s``/``%d`` after it and is removed.
"""
from dataclasses import dataclass
import re
import struct
import xml.etree.ElementTree as ET

from dd_viewer.backend.parser.formats import MAX_BYTES, parse_xml

BUCKETS = 512
RECORDS = 12 + BUCKETS * 8
CLEAN, UNCLEAN = 0x100, 0
SUFFIX = ".string_table.xml"

_COLOUR = re.compile(r"\{colour_start\|([^{}]*)\}|\{colour_end\}")
_CDATA = re.compile(r"<!\[CDATA\[.*?\]\]>", re.S)
_LABEL = re.compile(r"\{\?([^{}]*)\}")
_FORMAT = re.compile(r"%[-+0#]*\d*(?:\.\d*)?[A-Za-z]")
# Colours that share another colour (.shared_id) are stored under the shared name. Only the pairs
# seen in the game's own files; any other name is stored as written.
_SHARED = {"town_activity_log_positive_result": "notable", "town_activity_log_building_name": "notable",
           "town_activity_log_negative_result": "harmful", "help_panel_controls": "notable",
           **{name + "NOT1": name for name in ("stress", "buff", "bleed", "blight", "disease", "afflicted")}}
_LANGUAGE = re.compile(r"[A-Za-z][A-Za-z0-9_]*")
_CR = "\ue00d"      # stands in for CR while the XML parser runs (it would drop CR)


class Loc2Error(ValueError):
    """``code`` is stable and safe to show; the message has the detail."""
    def __init__(self, code, detail=""):
        super().__init__(f"{code}: {detail}" if detail else code)
        self.code = code


@dataclass(frozen=True, slots=True)
class Loc2String:
    raw: bytes          # stored bytes without the final NUL
    flags: int


def key_hash(key):
    value = 0
    for byte in key.encode("utf-8"):
        value = (value * 53 + byte) & 0xFFFFFFFF
    return value


def encode_text(text):
    text = _LABEL.sub("", text)
    out, cursor = bytearray(), 0
    for match in _COLOUR.finditer(text):
        out += text[cursor:match.start()].encode("utf-8")
        if match.group(1) is None:
            out += b"</c>"
        else:
            value = key_hash(_SHARED.get(match.group(1), match.group(1)))
            out += b"<c>" + bytes((value >> 6 * i & 63) + 65 for i in range(6))
        cursor = match.end()
    return bytes(out + text[cursor:].encode("utf-8"))


def plain_text(raw):
    """Stored bytes as shown to people: colour marks (``<c>`` + six bytes, ``</c>``) removed."""
    return re.sub(rb"<c>.{6}|</c>", b"", raw, flags=re.S).decode("utf-8", errors="replace")


def text_flags(text):
    """0 for text with a line break or an unpaired '%' at its end, 0x100 otherwise (its use is unknown)."""
    return UNCLEAN if "\n" in text or text.replace("%%", "").endswith("%") else CLEAN


def restore_formats(text, reference):
    """Put back a format lost after a ``{?name}`` label, taken from the same label in the reference text.

    The game's own tool does this too: Korean ``{?hero_names}% 영웅`` is stored as ``%s영웅``.
    """
    formats = {}
    for match in _LABEL.finditer(reference):
        if found := _FORMAT.match(reference, match.end()):
            formats[match.group(1)] = found.group()

    def fix(match):
        found = formats.get(match.group(1))
        return match.group() if found is None else f"{{?{match.group(1)}}}{found}"
    return re.sub(r"\{\?([^{}]*)\}(?!%[-+0#]*\d*(?:\.\d*)?[A-Za-z])(?:% )?", fix, text)


def build_loc2(entries):
    """entries: (id, text) pairs in file order, one language."""
    texts, names = {}, {}
    for key, text in entries:
        value = key_hash(key)
        if names.setdefault(value, key) != key:
            raise Loc2Error("ID_HASH_COLLISION", f"{names[value]!r} and {key!r}")
        texts.setdefault(value, []).append(text)
    if not texts:
        raise Loc2Error("NO_ENTRIES")
    buckets = [[0, 0] for _ in range(BUCKETS)]
    records, lists, infos, data = bytearray(), bytearray(), bytearray(), bytearray()
    count = 0
    for index, value in enumerate(sorted(texts)):
        bucket = buckets[value >> 23]
        if not bucket[1]:
            bucket[0] = RECORDS + 12 * index
        bucket[1] += 1
        records += struct.pack("<3I", value, index, 1)
        lists += struct.pack("<2I", count, len(texts[value]))
        for text in texts[value]:
            raw = encode_text(text) + b"\0"
            infos += struct.pack("<3I", len(data), len(raw), text_flags(text))
            data += raw
            count += 1
    lists_at = RECORDS + len(records)
    infos_at = lists_at + len(lists)
    head = struct.pack("<3I", lists_at, infos_at, infos_at + len(infos))
    return b"".join((head, *(struct.pack("<2I", *b) for b in buckets), records, lists, infos, data))


def read_loc2(raw):
    """{key hash: (Loc2String, ...)}. Ids themselves are not stored in the file."""
    if len(raw) < RECORDS:
        raise Loc2Error("INVALID_LOC2", "too small")
    lists_at, infos_at, data_at = struct.unpack_from("<3I", raw)
    if not RECORDS <= lists_at <= infos_at <= data_at <= len(raw) \
            or (lists_at - RECORDS) % 12 or (infos_at - lists_at) % 8 or (data_at - infos_at) % 12:
        raise Loc2Error("INVALID_LOC2", "table offsets")
    lists = list(struct.iter_unpack("<2I", raw[lists_at:infos_at]))
    strings = []
    for start, size, flags in struct.iter_unpack("<3I", raw[infos_at:data_at]):
        text = raw[data_at + start:data_at + start + size]
        if len(text) != size or text[-1:] != b"\0":
            raise Loc2Error("INVALID_LOC2", "string range")
        strings.append(Loc2String(text[:-1], flags))
    out = {}
    for value, index, _ in struct.iter_unpack("<3I", raw[RECORDS:lists_at]):
        if index >= len(lists) or sum(lists[index]) > len(strings) or value in out:
            raise Loc2Error("INVALID_LOC2", "value list")
        first, size = lists[index]
        out[value] = tuple(strings[first:first + size])
    return out


def table_entries(raw):
    """{language: [(id, text), ...]} of string_table.xml bytes. CDATA keeps its CR line ends."""
    if len(raw) > MAX_BYTES:
        raise Loc2Error("INVALID_XML", "input limit")
    try:
        text = raw.decode("utf-8-sig")
        if _CR in text:
            raise Loc2Error("INVALID_XML", "reserved character U+E00D")
        root = parse_xml(_CDATA.sub(lambda m: m.group().replace("\r", _CR), text))
    except Loc2Error:
        raise
    except (ValueError, ET.ParseError, RecursionError) as exc:
        raise Loc2Error("INVALID_XML") from exc
    if root["tag"] != "root":
        raise Loc2Error("INVALID_XML", "root")
    out = {}
    for language in root["children"]:
        name = language["attributes"].get("id") or ""
        if language["tag"] != "language" or not _LANGUAGE.fullmatch(name):
            raise Loc2Error("INVALID_XML", "language")
        rows = out.setdefault(name.casefold(), [])
        for entry in language["children"]:
            key = entry["attributes"].get("id")
            if entry["tag"] != "entry" or not key or entry["children"]:
                raise Loc2Error("INVALID_XML", "entry")
            rows.append((key, (entry["text"] or "").replace(_CR, "\r")))
    return out


def compile_string_table(path, raw):
    """((path, bytes), ...): one ``<name>_<language>.loc2`` beside the XML per language with entries."""
    folder, slash, name = path.rpartition("/")
    if not name.casefold().endswith(SUFFIX):
        raise ValueError("string_table.xml path required")
    # The game looks for localization/[A-Za-z0-9_]*.loc2, so other characters cannot stay.
    stem = re.sub(r"[^A-Za-z0-9_]", "_", name[:-len(SUFFIX)])
    tables = table_entries(raw)
    reference = {}
    for key, text in tables.get("english", ()):
        reference.setdefault(key, text)
    out = tuple((f"{folder}{slash}{stem}_{language}.loc2",
                 build_loc2((key, restore_formats(text, reference.get(key, ""))) for key, text in rows))
                for language, rows in tables.items() if rows)
    if not out:
        raise Loc2Error("NO_ENTRIES")
    return out
