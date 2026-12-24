"""Reader for the .skel files Darkest Dungeon 1 ships (Spine 2.1 binary data), written from the file layout.

No Spine Runtime code is used or included. It reads what one still picture needs: bones, slots, the
pictures and meshes of the default skin, and the key values at the first frame of each animation.
"""
from dataclasses import dataclass, field
import struct

MAX_ITEMS = 20_000
VERSION = "2.1.27"


@dataclass(slots=True)
class Bone:
    name: str
    parent: int                 # -1 = none
    x: float
    y: float
    scale_x: float
    scale_y: float
    rotation: float
    flip_x: bool
    flip_y: bool
    inherit_scale: bool
    inherit_rotation: bool


@dataclass(slots=True)
class Slot:
    name: str
    bone: int
    color: int                  # RGBA
    attachment: str | None
    additive: bool


@dataclass(slots=True)
class Attachment:
    """``kind`` is region, box, mesh or skinned. Mesh points are (u, v)."""
    kind: str
    path: str
    color: int = 0xFFFFFFFF
    place: tuple = ()           # region: x, y, scale x, scale y, rotation, width, height
    uvs: tuple = ()
    triangles: tuple = ()
    points: tuple = ()          # mesh: (x, y); skinned: ((bone, x, y, weight), ...) for each point


@dataclass(slots=True)
class FirstFrame:
    """Key values at time 0; a value whose first key comes later keeps the setup pose, as the format says."""
    attachments: dict = field(default_factory=dict)     # slot -> name | None
    colors: dict = field(default_factory=dict)          # slot -> RGBA
    rotations: dict = field(default_factory=dict)       # bone -> degrees added
    moves: dict = field(default_factory=dict)           # bone -> (x, y) added
    scales: dict = field(default_factory=dict)          # bone -> (x, y) multiplied
    flips: dict = field(default_factory=dict)           # bone -> [x, y]
    bends: dict = field(default_factory=dict)           # (slot, attachment) -> offsets of the points
    order: tuple | None = None                          # slots from back to front


@dataclass(slots=True)
class Skeleton:
    version: str
    bones: list
    slots: list
    has_ik: bool
    skin: dict                  # (slot, name) -> Attachment
    animations: dict            # name -> FirstFrame


class _Reader:
    def __init__(self, raw):
        self.raw = raw
        self.pos = 0

    def take(self, count):
        end = self.pos + count
        if count < 0 or end > len(self.raw):
            raise ValueError("skeleton file ends early")
        part = self.raw[self.pos:end]
        self.pos = end
        return part

    def byte(self):
        return self.take(1)[0]

    def flag(self):
        return self.byte() != 0

    def floats(self, count):
        return struct.unpack(f">{count}f", self.take(4 * count))

    def color(self):
        return struct.unpack(">I", self.take(4))[0]

    def number(self):
        value = 0
        for shift in range(0, 35, 7):
            b = self.byte()
            value |= (b & 127) << shift
            if not b & 128:
                return value
        raise ValueError("bad number in skeleton file")

    def count(self):
        value = self.number()
        if value > MAX_ITEMS:
            raise ValueError("skeleton file is too large")
        return value

    def text(self):
        size = self.count()
        return None if size == 0 else self.take(size - 1).decode("utf-8")

    def ease(self):
        if self.byte() == 2:
            self.take(16)

    def index(self, items):
        value = self.number()
        if value >= len(items):
            raise ValueError("bad index in skeleton file")
        return value


def _attachment(r, key, bones, details):
    name = r.text() or key
    kind = r.byte()
    if kind == 0:
        path = r.text() or name
        place = r.floats(7)
        return Attachment("region", path, r.color(), place)
    if kind == 1:
        r.floats(r.count())
        return Attachment("box", name)
    if kind not in (2, 3):
        raise ValueError("unknown attachment kind")
    path = r.text() or name
    flat = r.floats(r.count())
    uvs = tuple(zip(flat[::2], flat[1::2]))
    size = r.count()
    corners = struct.unpack(f">{size}H", r.take(2 * size))
    if size % 3 or any(i >= len(uvs) for i in corners):
        raise ValueError("bad mesh in skeleton file")
    size = r.count()
    if kind == 2:
        flat = r.floats(size)
        points = tuple(zip(flat[::2], flat[1::2]))
    else:
        points, used = [], 0
        while used < size:
            n = int(r.floats(1)[0])
            if not 0 < n <= len(bones):
                raise ValueError("bad mesh in skeleton file")
            point = []
            for _ in range(n):
                bone, x, y, weight = r.floats(4)
                if not 0 <= int(bone) < len(bones):
                    raise ValueError("bad mesh in skeleton file")
                point.append((int(bone), x, y, weight))
            points.append(tuple(point))
            used += 1 + 4 * n
    if len(points) != len(uvs):
        raise ValueError("bad mesh in skeleton file")
    color = r.color()
    r.number()                                  # outline length
    if details:
        for _ in range(r.count()):
            r.number()
        r.floats(2)
    return Attachment("mesh" if kind == 2 else "skinned", path, color, (), uvs,
                      tuple(zip(corners[::3], corners[1::3], corners[2::3])), tuple(points))


def _skin(r, slots, bones, details):
    out = {}
    for _ in range(r.count()):
        slot = r.index(slots)
        for _ in range(r.count()):
            key = r.text()
            out[(slot, key)] = _attachment(r, key, bones, details)
    return out


def _animation(r, slots, bones, iks, skins, events):
    first = FirstFrame()

    def keys(read, eased=True):
        """Reads one timeline; returns its value at time 0, or None."""
        n, value = r.count(), None
        for i in range(n):
            time = r.floats(1)[0]
            now = read()
            if i == 0 and time <= 0:
                value = (now,)
            if eased and i < n - 1:
                r.ease()
        return value

    for _ in range(r.count()):
        slot = r.index(slots)
        for _ in range(r.count()):
            kind = r.byte()
            if kind == 3:
                store, value = first.attachments, keys(r.text, False)
            elif kind == 4:
                store, value = first.colors, keys(r.color)
            else:
                raise ValueError("unknown slot timeline")
            if value:
                store[slot] = value[0]
    for _ in range(r.count()):
        bone = r.index(bones)
        for _ in range(r.count()):
            kind = r.byte()
            if kind == 1:
                store, value = first.rotations, keys(lambda: r.floats(1)[0])
            elif kind in (0, 2):
                store, value = (first.scales if kind == 0 else first.moves), keys(lambda: r.floats(2))
            elif kind in (5, 6):
                value = keys(r.flag, False)
                if value:
                    first.flips.setdefault(bone, [bones[bone].flip_x, bones[bone].flip_y])[kind - 5] = value[0]
                continue
            else:
                raise ValueError("unknown bone timeline")
            if value:
                store[bone] = value[0]
    for _ in range(r.count()):
        r.index(iks)
        keys(lambda: (r.floats(1), r.byte()))
    for _ in range(r.count()):
        skin = skins[r.index(skins)]
        for _ in range(r.count()):
            slot = r.index(slots)
            for _ in range(r.count()):
                name = r.text()
                target = skin.get((slot, name))
                if target is None or target.kind not in ("mesh", "skinned"):
                    raise ValueError("bend timeline without a mesh")
                length = 2 * (len(target.points) if target.kind == "mesh" else sum(map(len, target.points)))

                def offsets():
                    size = r.count()
                    if size == 0:
                        return (0.0,) * length
                    start = r.number()
                    if start + size > length:
                        raise ValueError("bad bend timeline")
                    return (0.0,) * start + r.floats(size) + (0.0,) * (length - start - size)
                value = keys(offsets)
                if value and skin is skins[0]:
                    first.bends[(slot, name)] = value[0]
    for i in range(r.count()):
        moved = {}
        for _ in range(r.count()):
            slot = r.index(slots)
            moved[slot + r.number()] = slot
        time = r.floats(1)[0]
        if i == 0 and time <= 0:
            if len(set(moved.values())) != len(moved) or any(p >= len(slots) for p in moved):
                raise ValueError("bad draw order")
            rest = iter(s for s in range(len(slots)) if s not in set(moved.values()))
            first.order = tuple(moved[p] if p in moved else next(rest) for p in range(len(slots)))
    for _ in range(r.count()):
        r.floats(1)
        r.index(events)
        r.number()
        r.floats(1)
        if r.flag():
            r.text()
    return first


def read_skeleton(raw):
    """Raises ValueError for anything that is not a complete, known file."""
    r = _Reader(raw)
    r.text()
    version = r.text() or ""
    if version != VERSION:
        raise ValueError("unsupported skeleton version")
    r.floats(2)
    details = r.flag()
    if details:
        r.text()
    bones = []
    for i in range(r.count()):
        name, parent = r.text(), r.number() - 1
        if parent >= i or (parent < 0) != (i == 0):
            raise ValueError("bad bone parent")
        x, y, scale_x, scale_y, rotation, _length = r.floats(6)
        bones.append(Bone(name, parent, x, y, scale_x, scale_y, rotation, r.flag(), r.flag(), r.flag(), r.flag()))
        if details:
            r.color()
    iks = []
    for _ in range(r.count()):
        iks.append(r.text())
        for _ in range(r.count()):
            r.index(bones)
        r.index(bones)
        r.floats(1)
        r.byte()
    slots = []
    for _ in range(r.count()):
        slots.append(Slot(r.text(), r.index(bones), r.color(), r.text(), r.flag()))
    skins = [_skin(r, slots, bones, details)]
    for _ in range(r.count()):
        r.text()
        skins.append(_skin(r, slots, bones, details))
    events = []
    for _ in range(r.count()):
        events.append(r.text())
        r.number()
        r.floats(1)
        r.text()
    animations = {}
    for _ in range(r.count()):
        name = r.text()
        animations[name] = _animation(r, slots, bones, iks, skins, events)
    if r.pos != len(raw):
        raise ValueError("unread data in skeleton file")
    return Skeleton(version, bones, slots, bool(iks), skins[0], animations)
