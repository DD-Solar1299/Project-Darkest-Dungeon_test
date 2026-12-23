"""Resource Manager > image edit (CR-V2-RES-001 R004): one PNG, applied in a fixed order.

Order: crop, then size, then one colour for another, then hue and the like, then opacity, then the
other picture laid over or under it. Neutral values change nothing.
"""
from dataclasses import dataclass, field

LAYER_MODES = ("over", "under", "multiply", "screen")
MAX_LAYER_BYTES = 32 * 1024 * 1024


def _rgb(value):
    return type(value) is tuple and len(value) == 3 and all(type(v) is int and 0 <= v <= 255 for v in value)


@dataclass(frozen=True, slots=True)
class ColourSwap:
    """Colours near ``old`` move by the same step that turns ``old`` into ``new``, so shading stays."""
    old: tuple[int, int, int]
    new: tuple[int, int, int]
    reach: int = 40                                 # how far each of red, green and blue may be from ``old``

    def __post_init__(self):
        if not _rgb(self.old) or not _rgb(self.new) or type(self.reach) is not int or not 0 <= self.reach <= 255:
            raise ValueError("colours and reach required")


@dataclass(frozen=True, slots=True)
class ImageLayer:
    """Another PNG put on the result. The result keeps its own size; what sticks out is cut off."""
    raw: bytes = field(repr=False)
    x: int = 0
    y: int = 0
    scale: int = 100                                # percent, 1..1000
    opacity: int = 100                              # percent, 0..100
    mode: str = "over"

    def __post_init__(self):
        if type(self.raw) is not bytes or not self.raw or len(self.raw) > MAX_LAYER_BYTES or self.mode not in LAYER_MODES:
            raise ValueError("picture and mode required")
        if any(type(v) is not int for v in (self.x, self.y, self.scale, self.opacity)) or not 1 <= self.scale <= 1000 \
                or not 0 <= self.opacity <= 100:
            raise ValueError("value out of range")


@dataclass(frozen=True, slots=True)
class ImageEdit:
    crop: tuple[int, int, int, int] | None = None   # x, y, width, height in the original pixels
    size: tuple[int, int] | None = None             # width, height of the result
    hue: int = 0                                    # degrees, -180..180
    saturation: int = 100                           # percent, 0..200
    brightness: int = 100                           # percent, 0..200
    opacity: int = 100                              # percent, 0..100
    swap: ColourSwap | None = None
    layer: ImageLayer | None = None

    def __post_init__(self):
        for value, count in ((self.crop, 4), (self.size, 2)):
            if value is not None and (type(value) is not tuple or len(value) != count
                    or any(type(v) is not int for v in value)):
                raise ValueError("whole pixels required")
        if self.crop is not None and (min(self.crop[:2]) < 0 or min(self.crop[2:]) < 1):
            raise ValueError("crop outside the image")
        if self.size is not None and min(self.size) < 1:
            raise ValueError("size must be at least 1")
        for value, low, high in ((self.hue, -180, 180), (self.saturation, 0, 200), (self.brightness, 0, 200),
                (self.opacity, 0, 100)):
            if type(value) is not int or not low <= value <= high:
                raise ValueError("value out of range")
