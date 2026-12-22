"""Resource Manager > image edit (CR-V2-RES-001 R004): one PNG, applied in a fixed order.

Order: crop, then size, then colour, then opacity. Neutral values change nothing.
"""
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class ImageEdit:
    crop: tuple[int, int, int, int] | None = None   # x, y, width, height in the original pixels
    size: tuple[int, int] | None = None             # width, height of the result
    hue: int = 0                                    # degrees, -180..180
    saturation: int = 100                           # percent, 0..200
    brightness: int = 100                           # percent, 0..200
    opacity: int = 100                              # percent, 0..100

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
