"""Read-only decoder for Darkest Dungeon 1 binary save files ("DSON").

Independent Python implementation written from the public format description in
robojumper/DarkestDungeonSaveEditor ``docs/dson.md`` (MIT License, Copyright (c) 2018 robojumper).
The hard-coded field-type table below is taken from that project's ``DsonTypes.java`` (same MIT
license), because some value types cannot be told apart from their bytes alone.

Decoding only: there is no encoder, so this module cannot produce or change a Save file.
Fields whose type cannot be determined are kept as ``Opaque`` bytes instead of guessed, and
plain-text JSON saves (e.g. installation ``starting_save`` templates) are accepted unchanged.
"""
from dataclasses import dataclass
import json
import struct

MAGIC = b"\x01\xb1\x00\x00"
HEADER_LENGTH = 64
MAX_DEPTH = 8  # embedded files nest (roster -> hero file); bound the recursion


class DsonError(ValueError):
    """The bytes are not a well-formed DSON file. ``reason`` is a stable key."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Opaque:
    """A field whose value type could not be established. Never interpreted."""
    data: bytes


def string_hash(text):
    """Game string hash (documented): h = h * 53 + byte, as signed 32-bit."""
    value = 0
    for byte in text.encode("utf-8"):
        value = (value * 53 + byte) & 0xFFFFFFFF
    return value - (1 << 32) if value & 0x80000000 else value


# Field-name paths (outermost .. field) whose type must be hard-coded. "*" matches any name.
_FLOAT = (("current_hp",), ("m_Stress",), ("actor", "buff_group", "*", "amount"),
          ("chapters", "*", "*", "percent"), ("non_rolled_additional_chances", "*", "chance"))
_INTVECTOR = (("read_page_indexes",), ("raid_read_page_indexes",), ("raid_unread_page_indexes",),
              ("dungeons_unlocked",), ("played_video_list",), ("trinket_retention_ids",),
              ("last_party_guids",), ("dungeon_history",), ("buff_group_guids",),
              ("result_event_history",), ("dead_hero_entries",),
              ("additional_mash_disabled_infestation_monster_class_ids",),
              ("mash", "valid_additional_mash_entry_indexes"), ("party", "heroes"),
              ("skill_cooldown_keys",), ("skill_cooldown_values",), ("bufferedSpawningSlotsAvailable",),
              ("curioGroups", "*", "curios"), ("curioGroups", "*", "curio_table_entries"),
              ("raid_finish_quirk_monster_class_ids",), ("narration_audio_event_queue_tags",),
              ("dispatched_events",), ("backer_heroes", "*", "combat_skills"),
              ("backer_heroes", "*", "camping_skills"), ("backer_heroes", "*", "quirks"), ("added_buffs",))
_STRINGVECTOR = (("goal_ids",), ("roaming_dungeon_2_ids", "*", "s"), ("quirk_group",), ("backgroundNames",),
                 ("backgroundGroups", "*", "backgrounds"), ("backgroundGroups", "*", "background_table_entries"))
_FLOATARRAY = (("map", "bounds"), ("areas", "*", "bounds"), ("areas", "*", "tiles", "*", "mappos"),
               ("areas", "*", "tiles", "*", "sidepos"))
_TWOINT = (("killRange",),)


def _matches(table, path):
    for pattern in table:
        if len(pattern) <= len(path) and all(p == "*" or p == n for p, n in zip(reversed(pattern), reversed(path))):
            return True
    return False


def _i32(data, offset):
    return struct.unpack_from("<i", data, offset)[0]


def _string(raw):
    """Length-prefixed string; ``None`` when the bytes are not exactly one string."""
    if len(raw) < 5:
        return None
    length = _i32(raw, 0)
    if length < 1 or len(raw) != 4 + length:
        return None
    return raw[4:4 + length - 1]


def _value(raw, path, depth):
    if _matches(_FLOATARRAY, path) and len(raw) % 4 == 0:
        return list(struct.unpack("<%df" % (len(raw) // 4), raw))
    if _matches(_INTVECTOR, path) and len(raw) >= 4 and len(raw) == (_i32(raw, 0) + 1) * 4:
        return list(struct.unpack_from("<%di" % _i32(raw, 0), raw, 4))
    if _matches(_STRINGVECTOR, path) and len(raw) >= 4:
        items, offset = [], 4
        for _ in range(max(0, _i32(raw, 0))):
            if offset + 4 > len(raw):
                return Opaque(bytes(raw))
            length = _i32(raw, offset)
            if length < 1 or offset + 4 + length > len(raw):
                return Opaque(bytes(raw))
            items.append(raw[offset + 4:offset + 4 + length - 1].decode("utf-8", "replace"))
            offset += 4 + length
            offset += (4 - offset % 4) % 4
        return items
    if _matches(_FLOAT, path) and len(raw) == 4:
        return struct.unpack("<f", raw)[0]
    if _matches(_TWOINT, path) and len(raw) == 8:
        return list(struct.unpack("<2i", raw))
    if len(raw) == 4:
        return _i32(raw, 0)
    if len(raw) == 8 and raw[0] in (0, 1) and raw[4] in (0, 1):
        return [bool(raw[0]), bool(raw[4])]
    text = _string(raw)
    if text is not None:
        if text.startswith(MAGIC) and depth < MAX_DEPTH:
            # Embedded file: the whole counted payload is the nested file (not a C string).
            return decode(raw[4:4 + _i32(raw, 0)], _depth=depth + 1)
        return text.decode("utf-8", "replace")
    return Opaque(bytes(raw))


def decode(data, *, _depth=0):
    """Decode DSON bytes into nested dicts (first of duplicate names wins)."""
    data = bytes(data)
    if len(data) < HEADER_LENGTH or data[:4] != MAGIC:
        raise DsonError("not_dson")
    (header_length, _zero, _meta1_size, meta1_count, meta1_offset, _z2, _z3, meta2_count, meta2_offset,
     _z4, data_length, data_offset) = struct.unpack_from("<iiiiiqqiiiii", data, 8)
    if (header_length != HEADER_LENGTH or meta1_offset != HEADER_LENGTH or meta1_count < 1 or meta2_count < 1
            or meta2_offset != meta1_offset + meta1_count * 16 or data_offset != meta2_offset + meta2_count * 12
            or data_length < 0 or data_offset + data_length > len(data)):
        raise DsonError("bad_header")
    meta1 = [struct.unpack_from("<iiii", data, meta1_offset + 16 * i) for i in range(meta1_count)]
    meta2 = [struct.unpack_from("<iii", data, meta2_offset + 12 * i) for i in range(meta2_count)]
    block = data[data_offset:data_offset + data_length]
    offsets = sorted({m[1] for m in meta2})
    next_offset = {o: (offsets[i + 1] if i + 1 < len(offsets) else len(block)) for i, o in enumerate(offsets)}

    root = None
    stack = []  # [name, dict, remaining_children]
    objects_seen = 0
    for name_hash, offset, info in meta2:
        is_object = bool(info & 1)
        name_length = (info >> 2) & 0x1FF
        if name_length < 1 or offset < 0 or offset + name_length > len(block):
            raise DsonError("bad_field")
        name_bytes = block[offset:offset + name_length - 1]
        name = name_bytes.decode("utf-8", "replace")
        if string_hash(name) != name_hash:
            raise DsonError("name_hash_mismatch")
        start = offset + name_length
        end = next_offset[offset]
        if end < start:
            raise DsonError("bad_field")
        path = tuple(s[0] for s in stack) + (name,)
        if is_object:
            index = (info >> 11) & 0xFFFFF  # documented 20-bit index; bit 31 is an extra flag in real files
            if not 0 <= index < meta1_count:
                raise DsonError("bad_object")
            value = {}
            remaining = meta1[index][2]
            objects_seen += 1
        else:
            skip = (4 - start % 4) % 4 if end - start > 1 else 0
            if end - start == 1:
                byte = block[start]
                value = chr(byte) if 0x20 <= byte <= 0x7E else bool(byte)
            else:
                value = _value(block[start + skip:end], path, _depth)
        if not stack:
            if not is_object:
                raise DsonError("no_top_level_object")
            root = {} if root is None else root
            root.setdefault(name, value)
        else:
            parent = stack[-1]
            if parent[2] <= 0:
                raise DsonError("too_many_children")
            parent[1].setdefault(name, value)
            parent[2] -= 1
        if is_object:
            stack.append([name, value, remaining])
        while stack and stack[-1][2] == 0:
            stack.pop()
    if stack or root is None or objects_seen != meta1_count:
        raise DsonError("incomplete")
    return root


def load(data):
    """Decode a save file's bytes: binary DSON, or plain JSON text as some templates are."""
    data = bytes(data)
    if data[:4] == MAGIC:
        return decode(data)
    try:
        value = json.loads(data.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise DsonError("not_dson") from None
    if not isinstance(value, dict):
        raise DsonError("not_dson")
    return value
