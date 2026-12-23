"""Dungeon maps (``maps/<name>.dm``): rooms on a grid, halls between neighbours, and what stands in them.

The file has the binary layout the reader ``backend/save/dson.py`` describes. This writer makes maps
only: it always writes the root ``version`` + ``map`` and takes no other tree, so it cannot make or
change a Save file. The fields, their order and the numbers below were read from the seven maps of the
base game; what no map shows is not offered.
"""
from collections import deque
import struct

from dd_viewer.backend.save.dson import HEADER_LENGTH, MAGIC, string_hash

VERSION = 5
# What stands in a room or in the middle of a hall, as the base maps number it.
ROOMS = {"empty": 0, "battle": 1, "battle_curio": 6, "curio": 7, "treasure": 9, "battle_treasure": 10}
HALLS = {"open": 0, "battle": 1, "trap": 3, "obstacle": 4, "curio": 7}
ROOM, HALL = 0, 1                                               # area kinds
TILE_HALL, TILE_DOOR, TILE_ROOM = 1, 2, 3
NO_FIGHT, NAMED_FIGHT = 5, 3                                    # mash_type
RIGHT, UP, LEFT, DOWN = 0, 2, 4, 6                              # door numbers; the odd ones are never used
STEP = 720.0                                                    # width of a hall tile in the side view


def _name_id(name):
    """Areas are named with four letters, and the letters are the number other fields point with."""
    return struct.unpack("<i", name.encode("ascii"))[0]


NONE = _name_id("none")


def _int(value):
    return struct.pack("<i", value)


def _floats(*values):
    return struct.pack(f"<{len(values)}f", *values)


def _bool(value):
    return b"\1" if value else b"\0"


def _text(raw):
    return _int(len(raw) + 1) + raw + b"\0"


def _encode(name, tree):
    """``tree``: {field: dict | bytes}. Bytes are the finished value of a field."""
    objects, fields, data = [], [], bytearray()

    def add(field, value, parent):
        raw, start = field.encode("ascii") + b"\0", len(data)
        data.extend(raw)
        info = len(raw) << 2
        if isinstance(value, dict):
            number = len(objects)
            objects.append(None)
            first = len(fields)
            fields.append((string_hash(field), start, info | 1 | number << 11))
            for key, child in value.items():
                add(key, child, number)
            objects[number] = (parent, first, len(value), len(fields) - first - 1)
        else:
            fields.append((string_hash(field), start, info))
            if len(value) > 1:
                data.extend(bytes(-len(data) % 4))
            data.extend(value)

    add(name, tree, -1)
    after_objects = HEADER_LENGTH + 16 * len(objects)
    after_fields = after_objects + 12 * len(fields)
    return b"".join((MAGIC, struct.pack("<iiiiiiqqiiiii", 0, HEADER_LENGTH, 0, 16 * len(objects), len(objects), HEADER_LENGTH, 0, 0,
                                        len(fields), after_objects, 0, len(data), after_fields),
                     *(struct.pack("<iiii", *x) for x in objects), *(struct.pack("<iiI", *x) for x in fields), bytes(data)))


def _door(area=NONE, tile=0, implied=True):
    return {"area_to": _int(area), "tile_to": _int(tile), "implied": _bool(implied), "type": _int(0)}


def _tile(area, kind, x, y, side, curio="", door=None):
    prop = {"curio_prop": _int(string_hash(curio)), "cur": _int(0)} if curio else {}
    return {"type": _int(kind), **prop, "obstacle": _int(0), "area_id": _int(area), "door_to": door or _door(), "mappos": _floats(x, y),
            "texture_id": _int(0), "is_texture_override_valid": _bool(True), "front_texture_id": _int(0), "sidepos": _floats(side, 0),
            "hd_always_accessible": _bool(False)}


def _content(content, fight=""):
    return {"light": _int(1), "content": _int(content), "knowledge": _int(0), "trap": _int(0), "mash_index": _int(0 if fight else -1),
            "mash_type": _int(NAMED_FIGHT if fight else NO_FIGHT), **({"mash_name": _text(fight.encode("ascii"))} if fight else {}),
            "crit_scout": _bool(False)}


def _area(area, kind, bounds, doors, tiles):
    return {"id": _int(area), "kind": _int(kind), "bounds": _floats(*bounds), "name": _text(b""), "torch": _bool(True),
            **{f"door{i}": doors.get(i) or _door() for i in range(8)}, "tiles": {f"tile{i}": t for i, t in enumerate(tiles)}}


def _state(tiles):
    return {"knowledge": _int(0), "reversed": _bool(False), "tiles": {f"tile{i}": t for i, t in enumerate(tiles)}}


def links(rooms):
    """[(room, room, "right"|"up", content)] of the halls whose far room exists."""
    at = {(r["x"], r["y"]): i for i, r in enumerate(rooms)}
    return [(i, at[there], way, r[way]) for i, r in enumerate(rooms)
            for way, there in (("right", (r["x"] + 1, r["y"])), ("up", (r["x"], r["y"] + 1))) if r[way] != "none" and there in at]


def unreachable(rooms, start):
    near = {}
    for a, b, *_ in links(rooms):
        near.setdefault(a, []).append(b)
        near.setdefault(b, []).append(a)
    seen, queue = {start}, deque([start])
    while queue:
        for other in near.get(queue.popleft(), ()):
            if other not in seen:
                seen.add(other)
                queue.append(other)
    return [i for i in range(len(rooms)) if i not in seen]


def build(rooms, start, length):
    """The bytes of one map.

    ``rooms``: {"x", "y" (from 1), "room", "curio", "fight", "right", "up", "right_fight", "right_curio", "up_fight",
    "up_curio"}; a fight is the name of a ``named:`` line. ``length`` = tiles of every hall."""
    room_id = [_name_id("roo" + chr(65 + i)) for i in range(len(rooms))]
    place = [((r["x"] - 1) * (length + 1) + 1, (r["y"] - 1) * (length + 1) + 1) for r in rooms]
    halls, doors = [], [{} for _ in rooms]
    for n, (a, b, way, content) in enumerate(links(rooms)):
        hall, (dx, dy) = _name_id("cor" + chr(65 + n)), ((1, 0) if way == "right" else (0, 1))
        doors[a][RIGHT if way == "right" else UP] = _door(hall, 0)
        doors[b][LEFT if way == "right" else DOWN] = _door(hall, length - 1)
        middle, tiles, state = length // 2, [], []
        for i in range(length):
            end = a if i == 0 else b if i == length - 1 else None
            here = content if i == middle else "open"
            curio = rooms[a][way + "_curio"] if here == "curio" else ""
            fight = rooms[a][way + "_fight"] if here == "battle" else ""
            tiles.append(_tile(hall, TILE_HALL if end is None else TILE_DOOR, place[a][0] + dx * (i + 1), place[a][1] + dy * (i + 1), STEP * i, curio,
                               None if end is None else _door(room_id[end], 0, False)))
            state.append(_content(HALLS[here], fight))
        halls.append(("cor" + chr(65 + n), _area(hall, HALL, (0, 0), {}, tiles), _state(state)))
    fixed, live = {}, {}
    for i, r in enumerate(rooms):
        name = "roo" + chr(65 + i)
        curio = r["curio"] if "curio" in r["room"] or "treasure" in r["room"] else ""
        fixed[name] = _area(room_id[i], ROOM, (-960, 960), doors[i], [_tile(room_id[i], TILE_ROOM, *place[i], 960, curio)])
        live[name] = _state([_content(ROOMS[r["room"]], r["fight"] if "battle" in r["room"] else "")])
    for name, area, state in halls:
        fixed[name], live[name] = area, state
    order = sorted(fixed, key=lambda name: (name[3], name[0] != "r"))      # rooA, corA, rooB, ... as in the base maps
    fixed, live = {n: fixed[n] for n in order}, {n: live[n] for n in order}
    inner = _encode("base_root", {"areas": fixed, "ext_data": {"tile_textures": {}}})
    return _encode("base_root", {"version": _int(VERSION), "map": {
        "bounds": _floats(0, 0, 0, 0), "populated": _bool(False), "entrance_id": _int(room_id[start]), "final_room_id": _int(0),
        "static_dynamic": {"static_save": _text(inner), "areas": live}}})


def drawing(rooms, start):
    """The map as text: [S] start, letters say what stands there."""
    marks = {"empty": " ", "battle": "B", "battle_curio": "b", "curio": "C", "treasure": "T", "battle_treasure": "t"}
    halls = {"open": "-", "battle": "B", "trap": "^", "obstacle": "#", "curio": "C"}
    at, there = {(r["x"], r["y"]): i for i, r in enumerate(rooms)}, {(a, way): c for a, _, way, c in links(rooms)}
    width, out = max(r["x"] for r in rooms), []
    for y in range(max(r["y"] for r in rooms), 0, -1):
        row, below = "", ""
        for x in range(1, width + 1):
            i, under = at.get((x, y)), at.get((x, y - 1))
            row += "   " if i is None else f"[{'S' if i == start else marks[rooms[i]['room']]}]"
            row += "   " if (i, "right") not in there else f"-{halls[there[i, 'right']]}-"
            up = there.get((under, "up"))
            below += f" {'|' if up == 'open' else halls[up]}    " if up else "      "
        out += [row.rstrip(), below.rstrip()]
    return "\n".join(out).rstrip() + "\n"
