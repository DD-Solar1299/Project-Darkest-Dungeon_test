"""Test-only DSON encoder for synthetic fixtures. Never used by the product (no Save writes)."""
import struct
from dd_viewer.backend.save.dson import MAGIC, string_hash


def I(v): return ("int", v)
def F(v): return ("float", v)
def B(v): return ("bool", v)
def S(v): return ("str", v)
def IV(v): return ("ivec", v)
def FILE(v): return ("file", v)


def _payload(kind, value):
    if kind == "int": return struct.pack("<i", value), True
    if kind == "float": return struct.pack("<f", value), True
    if kind == "bool": return bytes([1 if value else 0]), False
    if kind == "str":
        raw = value.encode("utf-8") + b"\0"
        return struct.pack("<i", len(raw)) + raw, True
    if kind == "file":
        raw = encode(value) + b"\0"
        return struct.pack("<i", len(raw)) + raw, True
    if kind == "ivec": return struct.pack("<%di" % (len(value) + 1), len(value), *value), True
    raise ValueError(kind)


def encode(root):
    """root: {"base_root": {name: dict | (kind, value)}}"""
    meta1, meta2, data = [], [], bytearray()

    def count_all(obj):
        return sum(1 + (count_all(v) if isinstance(v, dict) else 0) for v in obj.values())

    def emit(name, value, parent_index):
        offset = len(data)
        data.extend(name.encode("utf-8") + b"\0")
        name_len = len(name.encode("utf-8")) + 1
        if isinstance(value, dict):
            index = len(meta1)
            meta1.append([parent_index, len(meta2), len(value), count_all(value)])
            meta2.append((string_hash(name), offset, 1 | (name_len << 2) | (index << 11)))
            for child_name, child in value.items():
                emit(child_name, child, index)
            return
        meta2.append((string_hash(name), offset, name_len << 2))
        raw, aligned = _payload(*value)
        if aligned:
            data.extend(b"\0" * ((4 - len(data) % 4) % 4))
        data.extend(raw)

    for name, value in root.items():
        emit(name, value, -1)
    meta1_offset = 64
    meta2_offset = meta1_offset + 16 * len(meta1)
    data_offset = meta2_offset + 12 * len(meta2)
    header = MAGIC + b"\0\0\x55\x5e" + struct.pack("<iiiiiqqiiiii", 64, 0, len(meta1) << 4, len(meta1), meta1_offset,
                                                0, 0, len(meta2), meta2_offset, 0, len(data), data_offset)
    body = b"".join(struct.pack("<iiii", *m) for m in meta1) + b"".join(struct.pack("<iii", *m) for m in meta2)
    return header + body + bytes(data)
