"""Crop, resize, recolour and combine one PNG in memory with Pillow (MIT-CMU). No file access.

The result keeps the pixel size rules of the preview (shared.models.hero_images). Text and other
extra PNG chunks are not carried over; the colour profile is.
"""
from io import BytesIO
from dd_viewer.backend.resources.metadata import png_size
from dd_viewer.shared.models.hero_images import MAX_DIMENSION, MAX_PIXELS


class ImageToolMissing(RuntimeError):
    """Pillow is not installed."""


def _fits(width, height):
    return max(width, height) <= MAX_DIMENSION and width * height <= MAX_PIXELS


def _swap(image, swap):
    """RGB image with the colours near ``swap.old`` moved towards ``swap.new``."""
    from PIL import Image, ImageChops
    mask, moved = None, []
    for channel, old, new in zip(image.split(), swap.old, swap.new):
        near = channel.point([255 if abs(i - old) <= swap.reach else 0 for i in range(256)])
        mask = near if mask is None else ImageChops.darker(mask, near)
        moved.append(channel.point([min(255, max(0, i + new - old)) for i in range(256)]))
    return Image.composite(Image.merge("RGB", moved), image, mask)


def _lay(image, layer):
    """RGBA ``image`` with another picture over or under it, or mixed into its colours."""
    from PIL import Image, ImageChops
    width, height = png_size(layer.raw)
    if not _fits(width, height):
        raise ValueError("other picture too large")
    try:
        with Image.open(BytesIO(layer.raw), formats=("PNG",)) as source:
            top = source.convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValueError("unreadable other picture") from error
    if layer.scale != 100:
        size = max(1, round(width * layer.scale / 100)), max(1, round(height * layer.scale / 100))
        if not _fits(*size):
            raise ValueError("other picture too large")
        top = top.resize(size, Image.Resampling.LANCZOS)
    if layer.opacity != 100:
        top.putalpha(top.getchannel("A").point([round(i * layer.opacity / 100) for i in range(256)]))
    sheet = Image.new("RGBA", image.size, (0, 0, 0, 0))
    sheet.paste(top, (layer.x, layer.y))
    if layer.mode == "under":
        return Image.alpha_composite(sheet, image)
    if layer.mode == "over":
        return Image.alpha_composite(image, sheet)
    # Mixed colours stay inside the picture: its own transparency is kept.
    base = image.convert("RGB")
    mixed = (ImageChops.multiply if layer.mode == "multiply" else ImageChops.screen)(base, sheet.convert("RGB"))
    out = Image.composite(mixed, base, sheet.getchannel("A")).convert("RGBA")
    out.putalpha(image.getchannel("A"))
    return out


def edit_png(raw, edit):
    """PNG bytes after ``edit``. ValueError for an unreadable image or a request outside it."""
    width, height = png_size(raw)
    if not _fits(width, height):
        raise ValueError("image too large to edit")
    if raw[24] == 16:
        raise ValueError("16-bit PNG is not edited, because it would lose colour depth")
    if edit.crop is not None:
        x, y, w, h = edit.crop
        if x + w > width or y + h > height:
            raise ValueError("crop outside the image")
    if edit.size is not None and not _fits(*edit.size):
        raise ValueError("result too large")
    try:
        from PIL import Image, ImageEnhance
    except ImportError as error:
        raise ImageToolMissing from error
    try:
        with Image.open(BytesIO(raw), formats=("PNG",)) as source:
            profile = source.info.get("icc_profile")
            has_alpha = "A" in source.getbands() or "transparency" in source.info
            image = source.convert("RGBA")
    except (OSError, SyntaxError, ValueError, Image.DecompressionBombError) as error:
        raise ValueError("unreadable PNG") from error
    if edit.crop is not None:
        image = image.crop((x, y, x + w, y + h))
    if edit.size is not None and edit.size != image.size:
        image = image.resize(edit.size, Image.Resampling.LANCZOS)      # Pillow weights RGBA by its alpha
    alpha = image.getchannel("A")
    if edit.hue or edit.saturation != 100 or edit.brightness != 100 or edit.swap is not None:
        colour = image.convert("RGB")
        if edit.swap is not None:
            colour = _swap(colour, edit.swap)
        if edit.hue:
            h, s, v = colour.convert("HSV").split()
            shift = round(edit.hue * 256 / 360)
            colour = Image.merge("HSV", (h.point([(i + shift) % 256 for i in range(256)]), s, v)).convert("RGB")
        if edit.saturation != 100:
            colour = ImageEnhance.Color(colour).enhance(edit.saturation / 100)
        if edit.brightness != 100:
            colour = ImageEnhance.Brightness(colour).enhance(edit.brightness / 100)
        image = colour.convert("RGBA")
    if edit.opacity != 100:
        alpha = alpha.point([round(i * edit.opacity / 100) for i in range(256)])
        has_alpha = True
    image.putalpha(alpha)
    if edit.layer is not None:
        image = _lay(image, edit.layer)
        has_alpha = has_alpha or image.getextrema()[3][0] < 255
    out = BytesIO()
    (image if has_alpha else image.convert("RGB")).save(out, "PNG", icc_profile=profile)
    return out.getvalue()
