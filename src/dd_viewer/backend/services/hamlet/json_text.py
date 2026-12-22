"""Lexical JSON editing: change single values, copy or remove array items, keep every other byte.

Game JSON is edited as text, so spacing, field order, number spelling and fields the
program does not know stay exactly as they were. Only strict JSON is accepted.
"""
from dataclasses import dataclass
import json
from json.decoder import scanstring
import math
import re

_WS = re.compile(r"[ \t\r\n]*")
_NUMBER = re.compile(r"-?(?:0|[1-9]\d*)(?:\.\d+)?(?:[eE][+-]?\d+)?")
_WORDS = {"true": ("bool", True), "false": ("bool", False), "null": ("null", None)}
MAX_DEPTH = 64


@dataclass(frozen=True, slots=True)
class JsonNode:
    pointer: tuple                 # ("events", 0, "id")
    start: int
    end: int
    kind: str                      # object | array | string | number | bool | null
    value: object = None           # decoded scalar; None for containers


def scan(text):
    """Every value of a strict JSON document in document order, with its character span."""
    out = []
    start = 1 if text.startswith("\ufeff") else 0
    end = _value(text, _WS.match(text, start).end(), (), out, 0)
    if _WS.match(text, end).end() != len(text):
        raise ValueError(f"unexpected text at {end}")
    return out


def _value(text, i, pointer, out, depth):
    if depth > MAX_DEPTH:
        raise ValueError("nesting too deep")
    ch = text[i:i + 1]
    if ch in ("{", "["):
        slot = len(out)
        out.append(None)
        closing, keys, n = ("}" if ch == "{" else "]"), set(), 0
        j = _WS.match(text, i + 1).end()
        if text[j:j + 1] != closing:
            while True:
                if ch == "{":
                    if text[j:j + 1] != '"':
                        raise ValueError(f"key expected at {j}")
                    key, j = scanstring(text, j + 1, True)
                    if key in keys:
                        raise ValueError(f"duplicate key {key!r}")
                    keys.add(key)
                    j = _WS.match(text, j).end()
                    if text[j:j + 1] != ":":
                        raise ValueError(f"':' expected at {j}")
                    j = _WS.match(text, j + 1).end()
                else:
                    key = n
                n += 1
                j = _WS.match(text, _value(text, j, pointer + (key,), out, depth + 1)).end()
                if text[j:j + 1] == ",":
                    j = _WS.match(text, j + 1).end()
                    continue
                if text[j:j + 1] == closing:
                    break
                raise ValueError(f"',' or {closing!r} expected at {j}")
        out[slot] = JsonNode(pointer, i, j + 1, "object" if ch == "{" else "array")
        return j + 1
    if ch == '"':
        value, end = scanstring(text, i + 1, True)
        out.append(JsonNode(pointer, i, end, "string", value))
        return end
    for word, (kind, value) in _WORDS.items():
        if text.startswith(word, i):
            out.append(JsonNode(pointer, i, i + len(word), kind, value))
            return i + len(word)
    m = _NUMBER.match(text, i)
    if m is None:
        raise ValueError(f"value expected at {i}")
    out.append(JsonNode(pointer, i, m.end(), "number", m.group()))
    return m.end()


def find(nodes, pointer):
    pointer = tuple(pointer)
    node = next((n for n in nodes if n.pointer == pointer), None)
    if node is None:
        raise ValueError("no such value")
    return node


def literal(kind, value):
    """User text → JSON literal of the same type as the value it replaces."""
    if kind == "string":
        return json.dumps(value, ensure_ascii=False)
    value = value.strip()
    if kind == "number" and _NUMBER.fullmatch(value) and math.isfinite(float(value)):
        return value
    if kind == "bool" and value in ("true", "false"):
        return value
    raise ValueError(f"{kind} expected")


def set_value(text, pointer, value):
    node = find(scan(text), pointer)
    if node.kind in ("object", "array", "null"):
        raise ValueError("only single values can be changed")
    return text[:node.start] + literal(node.kind, value) + text[node.end:]


def copy_item(text, pointer):
    """Duplicate one array item right after itself."""
    nodes = scan(text)
    node = _item(nodes, pointer)
    line = text.rfind("\n", 0, node.start) + 1
    lead = text[line:node.start]
    gap = "\n" + lead if line and not lead.strip() else " "
    return text[:node.end] + "," + gap + text[node.start:node.end] + text[node.end:]


def remove_item(text, pointer):
    nodes = scan(text)
    node = _item(nodes, pointer)
    after = _WS.match(text, node.end).end()
    if text[after:after + 1] == ",":
        return text[:node.start] + text[_WS.match(text, after + 1).end():]
    before = node.start
    while text[before - 1] in " \t\r\n":
        before -= 1
    if text[before - 1] == ",":
        before -= 1
    return text[:before] + text[node.end:]


def _item(nodes, pointer):
    pointer = tuple(pointer)
    if not pointer or type(pointer[-1]) is not int or find(nodes, pointer[:-1]).kind != "array":
        raise ValueError("only list items can be copied or removed")
    return find(nodes, pointer)
