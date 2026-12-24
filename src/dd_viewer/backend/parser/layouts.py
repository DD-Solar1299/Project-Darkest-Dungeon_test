"""``*.layout.darkest``: ``name:`` starts an element, ``.field`` is followed by its values.

Only the changed values are rewritten; every other byte (comments, spacing, line ends) stays.
"""
import re
from dd_viewer.shared.models.game_layouts import LayoutField, LayoutValue

MAX_LAYOUT = 1024 * 1024
MAX_FIELDS = 20000
_TOKEN = re.compile(r'//[^\r\n]*|"[^"\r\n]*"|(?:(?!//)[^\s"])+')
_FIELD = re.compile(r"\.[A-Za-z_]\w*")
_HEAD = re.compile(r"[A-Za-z_][\w.\-]*:")


def read_fields(raw):
    """Every field in file order. ValueError when the bytes are not such a text file."""
    if len(raw) > MAX_LAYOUT or b"\0" in raw:
        raise ValueError("not a layout file")
    text = raw.decode("latin-1")            # one character per byte: places in the text are places in the file
    out, element, name, values = [], "", None, []

    def close():
        if name is not None:
            out.append(LayoutField(element, name, tuple(values)))
    for m in _TOKEN.finditer(text, 3 if raw.startswith(b"\xef\xbb\xbf") else 0):
        token = m.group()
        if token.startswith("//"):
            continue
        if _HEAD.fullmatch(token):
            close()
            element, name, values = token[:-1], None, []
        elif _FIELD.fullmatch(token):
            close()
            name, values = token[1:], []
        elif name is not None:
            values.append(LayoutValue(token.encode("latin-1").decode("utf-8", "replace"), m.start()))
        if len(out) > MAX_FIELDS:
            raise ValueError("too many fields")
    close()
    return tuple(out)


def write_values(raw, changes):
    """``changes``: {(field number, value number): text}. ValueError for a value that may not take the text."""
    fields, spots = read_fields(raw), []
    for (i, j), text in changes.items():
        if not (0 <= i < len(fields) and 0 <= j < len(fields[i].values)) or not fields[i].allows(j, text):
            raise ValueError("value not allowed")
        value = fields[i].values[j]
        if value.number is not None and "." in value.text and "." not in text:
            text += ".0"                    # else the value would count as a whole number from now on
        spots.append((value.start, len(value.text), text))
    for start, length, text in sorted(spots, reverse=True):
        raw = raw[:start] + text.encode("ascii") + raw[start + length:]
    return raw
