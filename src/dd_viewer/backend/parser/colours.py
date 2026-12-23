"""Reads and edits *.colours.darkest line by line, as loosely as the game's own file needs.

The original base.colours.darkest has a stray quote, an unquoted name, a lone "." and names defined
twice, so nothing here refuses a file: a line that is no colour is left alone. The last definition of
a name in a file is taken as the one that counts.
"""
import re
from dd_viewer.shared.models.text_colours import ColourDef

SUFFIX = ".colours.darkest"
_LINE = re.compile(r'\s*colour:\s.*?\.id\s+"?([^"\s]+)"?', re.I)
_RGBA = re.compile(r"\.rgba\s+(#[0-9A-Fa-f]{3,8}\b|\d{1,3}(?:\s+\d{1,3}){2,3})")
_SHARED = re.compile(r'\.shared_id\s+"?([^"\s]+)"?')


def is_colours(path):
    return path.casefold().endswith(SUFFIX)


def decode(raw):
    return raw.decode("utf-8", errors="surrogateescape")


def encode(text):
    return text.encode("utf-8", errors="surrogateescape")


def rgba_of(text):
    """(r, g, b, a) of "#rgb", "#rrggbb", "#rrggbbaa" or three or four numbers; None when out of range."""
    if text.startswith("#"):
        digits = text[1:]
        if len(digits) in (3, 4):
            digits = "".join(c * 2 for c in digits)
        if len(digits) not in (6, 8):
            return None
        values = [int(digits[i:i + 2], 16) for i in range(0, len(digits), 2)]
    else:
        values = [int(v) for v in text.split()]
    values += [255] * (4 - len(values))
    return tuple(values) if max(values) <= 255 else None


def _lines(text):
    """(index, line, name) of every colour line that is not switched off by // or /* */."""
    block = False
    for index, line in enumerate(text.splitlines(keepends=True)):
        code = line.split("//", 1)[0]
        if block:
            block = "*/" not in code
            continue
        if "/*" in code:
            block = "*/" not in code.split("/*", 1)[1]
            code = code.split("/*", 1)[0]
        found = _LINE.match(code.lstrip("\ufeff"))
        if found:
            yield index, code, found[1]


def read(raw, path="", **where):
    """The colours of one file in file order; a repeated name keeps its last definition."""
    out = {}
    for _, code, name in _lines(decode(raw)):
        rgba, shared = _RGBA.search(code), _SHARED.search(code)
        value = rgba_of(rgba[1]) if rgba else None
        kind = "RGBA" if value else "SHARED" if shared else "EFFECT"
        out[name] = ColourDef(name, kind, value, shared[1] if shared and not value else None, path, **where)
    return tuple(out.values())


def with_colour(raw, name, rgba):
    """The file with ``name`` set to ``rgba``: its lines changed in place, or one line added at the end."""
    text = decode(raw)
    lines = text.splitlines(keepends=True)
    value, found = ".rgba " + " ".join(map(str, rgba)), False
    for index, code, line_name in _lines(text):
        if line_name != name:
            continue
        found = True
        rest = lines[index][len(code):]
        body = code.rstrip()
        gap = code[len(body):]
        for old in (_RGBA, _SHARED):
            if old.search(body):
                body = old.sub(value, body, count=1)
                break
        else:
            body += " " + value
        lines[index] = body + gap + rest
    if not found:
        end = "\r\n" if "\r\n" in text else "\n"
        if lines and not lines[-1].endswith(("\n", "\r")):
            lines[-1] += end
        lines.append(f'colour: .id "{name}" {value}{end}')
    return encode("".join(lines))


def without_colour(raw, name):
    """The file without the lines that define ``name``."""
    text = decode(raw)
    gone = {index for index, _, line_name in _lines(text) if line_name == name}
    return encode("".join(line for i, line in enumerate(text.splitlines(keepends=True)) if i not in gone))
