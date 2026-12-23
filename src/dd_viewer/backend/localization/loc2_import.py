"""Turn compiled ``.loc2`` files back into an editable ``string_table.xml``.

A .loc2 holds only a hash of each id (loc2.py), so names come from a list of known ids. An id nobody
knows gets a made-up name with the same hash (``unknown_text_...``): the game looks texts up by hash,
so a .loc2 built from it still shows the text in the right place. Colour names work the same way.
"""
from collections import namedtuple
from dataclasses import dataclass
import re
from xml.sax.saxutils import quoteattr

from dd_viewer.backend.localization.loc2 import Loc2Error, _SHARED, encode_text, key_hash, read_loc2
from dd_viewer.backend.localization.xml_edit import cdata

UNKNOWN_KEY, UNKNOWN_COLOUR = "unknown_text_", "unknown_colour_"
_NAME = re.compile(r"(?:(?P<stem>.*)_)?(?P<language>[A-Za-z]+)\.loc2\Z", re.I | re.S)
_COLOUR = re.compile(rb"<c>([A-\x80]{6})|</c>")
_FORBIDDEN = re.compile("[^\t\n\r\x20-\ud7ff\ue000-\ufffd\U00010000-\U0010ffff]")
# 53 consecutive characters give every hash; those with a meaning in ids or texts are skipped.
_DIGITS = [chr(c) if chr(c).isalpha() or chr(c) == "_" else None for c in range(65, 65 + 53)]

ImportedText = namedtuple("ImportedText", "key text exact")      # exact: building it again gives the same bytes


@dataclass(frozen=True, slots=True)
class ImportedTable:
    language: str
    texts: tuple                      # ImportedText in file order
    unknown: int                      # ids that got a made-up name


def name_parts(path):
    """(folder, stem, language) of ``<folder>/<stem>_<language>.loc2``; None for another name."""
    folder, _, name = path.replace("\\", "/").rpartition("/")
    found = _NAME.match(name)
    return (folder, found["stem"] or "", found["language"].casefold()) if found else None


def name_with_hash(value, prefix):
    """A readable name whose key hash is ``value``."""
    size = 7
    base = key_hash(prefix) * pow(53, size, 1 << 32) + sum(65 * 53 ** i for i in range(size))
    rest = (value - base) % (1 << 32)
    while rest < 53 ** size:
        digits, left = [], rest
        for _ in range(size):
            left, digit = divmod(left, 53)
            digits.append(_DIGITS[digit])
        if None not in digits:
            return prefix + "".join(reversed(digits))
        rest += 1 << 32
    raise Loc2Error("NO_NAME", str(value))      # not seen for any of 2 million tried values


def colour_names(names):
    """{hash: name}; a shared colour is stored under the name it shares."""
    return {key_hash(_SHARED.get(n, n)): _SHARED.get(n, n) for n in names}


def decode_text(raw, colours):
    """(text as written in XML, exact). Not exact: bytes that XML cannot hold were replaced."""
    out, end = [], 0

    def plain(part):
        return _FORBIDDEN.sub("\ufffd", part.decode("utf-8", errors="replace"))
    for m in _COLOUR.finditer(raw):
        out.append(plain(raw[end:m.start()]))
        if m[1] is None:
            out.append("{colour_end}")
        else:
            value = sum(byte - 65 << 6 * i for i, byte in enumerate(m[1])) & 0xFFFFFFFF
            out.append("{colour_start|" + (colours.get(value) or name_with_hash(value, UNKNOWN_COLOUR)) + "}")
        end = m.end()
    text = "".join(out) + plain(raw[end:])
    return text, encode_text(text) == raw


def import_loc2(raw, language, known, colours):
    """``known``: {hash: id}; ``colours``: {hash: colour name}."""
    texts, unknown = [], 0
    for value, strings in read_loc2(raw).items():
        key = known.get(value)
        if key is None:
            key, unknown = name_with_hash(value, UNKNOWN_KEY), unknown + 1
        texts += [ImportedText(key, *decode_text(s.raw, colours)) for s in strings]
    # The file is in hash order; by name, the texts of one hero or item stand together. Repeats keep their order.
    texts.sort(key=lambda t: (t.key.startswith(UNKNOWN_KEY), t.key))
    return ImportedTable(language, tuple(texts), unknown)


def write_table(tables, note=""):
    """string_table.xml bytes. ``tables``: {language: [(id, text), ...]}."""
    out = ['<?xml version="1.0" encoding="utf-8"?>\n']
    if note:
        out.append(f"<!-- {note.replace('--', '- -')} -->\n")
    out.append("<root>\n")
    for language, rows in tables.items():
        out.append(f"\t<language id={quoteattr(language)}>\n")
        out += [f"\t\t<entry id={quoteattr(key)}>{cdata(text)}</entry>\n" for key, text in rows]
        out.append("\t</language>\n")
    out.append("</root>\n")
    return "".join(out).encode("utf-8")
