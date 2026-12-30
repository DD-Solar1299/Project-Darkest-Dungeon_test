"""One still picture of a standing hero, put together from the game's own idle animation files.

DD1 has no finished standing picture: ``anim/<id>.sprite.idle.skel`` says where each body part goes,
the ``.atlas`` file where it is on the sheet, and the skin folder's PNG holds the parts. Only the first
frame is drawn, without playback, and nothing is written to the game folder.
"""
from io import BytesIO
import math

from PIL import Image, ImageDraw

from dd_viewer.backend.resources.metadata import atlas_pages
from dd_viewer.backend.resources.skeleton_file import read_skeleton

HEIGHT = 420                    # of the finished picture; the card shows it smaller
MAX_WIDTH = 840
OVERSAMPLE = 2
MAX_SHEET_PIXELS = 16 * 1024 * 1024
MAX_TRIANGLES = 6000


def _bone_places(skeleton, frame):
    """World place of every bone as (a, b, c, d, x, y): point = (a*px + b*py + x, c*px + d*py + y)."""
    places, turned = [], []     # turned = (rotation, scale x, scale y, flip x, flip y) in the world
    for i, bone in enumerate(skeleton.bones):
        move = frame.moves.get(i, (0.0, 0.0))
        size = frame.scales.get(i, (1.0, 1.0))
        x, y = bone.x + move[0], bone.y + move[1]
        scale_x, scale_y = bone.scale_x * size[0], bone.scale_y * size[1]
        rotation = bone.rotation + frame.rotations.get(i, 0.0)
        flip_x, flip_y = frame.flips.get(i, (bone.flip_x, bone.flip_y))
        if bone.parent >= 0:
            a, b, c, d, px, py = places[bone.parent]
            up = turned[bone.parent]
            x, y = a * x + b * y + px, c * x + d * y + py
            if bone.inherit_scale:
                scale_x, scale_y = scale_x * up[1], scale_y * up[2]
            if bone.inherit_rotation:
                rotation += up[0]
            flip_x, flip_y = flip_x != up[3], flip_y != up[4]
        turned.append((rotation, scale_x, scale_y, flip_x, flip_y))
        cos, sin = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
        side, rise = (-1 if flip_x else 1), (-1 if flip_y else 1)
        places.append((side * cos * scale_x, -side * sin * scale_y, rise * sin * scale_x, rise * cos * scale_y, x, y))
    return places


def _parts(skeleton, frame, lights=False):
    """Visible parts from back to front: (part name, color, corners, triangles).

    A corner is (x, y, u, v); u and v run 0..1 over the part, v downwards.
    """
    places = _bone_places(skeleton, frame)
    out = []
    for index in frame.order or range(len(skeleton.slots)):
        slot = skeleton.slots[index]
        name = frame.attachments.get(index, slot.attachment)
        part = skeleton.skin.get((index, name)) if name else None
        if part is None or part.kind == "box" or slot.additive and not lights:     # additive = light effects
            continue
        tint = frame.colors.get(index, slot.color)
        color = tuple(((tint >> s) & 255) * ((part.color >> s) & 255) // 255 for s in (24, 16, 8, 0))
        if not color[3]:
            continue
        a, b, c, d, bx, by = places[slot.bone]
        bend = frame.bends.get((index, name), ())
        if part.kind == "region":
            x, y, scale_x, scale_y, rotation, width, height = part.place
            cos, sin = math.cos(math.radians(rotation)), math.sin(math.radians(rotation))
            points = []
            for u, v in ((0, 0), (1, 0), (1, 1), (0, 1)):
                px, py = (u - .5) * width * scale_x, (.5 - v) * height * scale_y
                points.append((px * cos - py * sin + x, px * sin + py * cos + y, u, v))
            corners = [(a * px + b * py + bx, c * px + d * py + by, u, v) for px, py, u, v in points]
            triangles = ((0, 1, 2), (0, 2, 3))
        else:
            corners, used = [], 0
            for (u, v), point in zip(part.uvs, part.points):
                pairs = ((slot.bone, *point, 1.0),) if part.kind == "mesh" else point
                x = y = 0.0
                for bone, px, py, weight in pairs:
                    if bend:
                        px, py = px + bend[used], py + bend[used + 1]
                        used += 2
                    a, b, c, d, bx, by = places[bone]
                    x += (a * px + b * py + bx) * weight
                    y += (c * px + d * py + by) * weight
                corners.append((x, y, u, v))
            triangles = part.triangles
        out.append((part.path, color, part.kind == "region", corners, triangles))
    return out


def _cut(sheet, page, region, whole):
    """One part upright, cut from the sheet. ``whole`` adds the empty border the packer trimmed."""
    values = dict(region[1])
    pair = lambda key: tuple(int(v) for v in values[key].split(","))
    (x, y), (w, h) = pair("xy"), pair("size")
    turned = values.get("rotate", "false").casefold() == "true"
    if min(x, y) < 0 or min(w, h) < 1 or w * h > MAX_SHEET_PIXELS:
        raise ValueError("bad part on the sheet")
    # The game uses shares of the sheet, so a skin with a larger or smaller PNG still fits.
    kx, ky = sheet.width / page.size[0], sheet.height / page.size[1]
    right, low = x + (h if turned else w), y + (w if turned else h)
    part = sheet.crop((round(x * kx), round(y * ky), round(right * kx), round(low * ky)))
    if turned:
        part = part.transpose(Image.Transpose.ROTATE_270)
    if whole and "orig" in values and "offset" in values:
        (full_w, full_h), (left, bottom) = pair("orig"), pair("offset")
        if (full_w, full_h) != (w, h):
            if not (0 <= left <= full_w - w and 0 <= bottom <= full_h - h) or full_w * full_h > MAX_SHEET_PIXELS:
                raise ValueError("bad part on the sheet")
            canvas = Image.new("RGBA", (max(1, round(full_w * part.width / w)), max(1, round(full_h * part.height / h))))
            canvas.paste(part, (round(left * part.width / w), round((full_h - h - bottom) * part.height / h)))
            part = canvas
    return part


def _tinted(part, color):
    if color == (255, 255, 255, 255):
        return part
    return Image.merge("RGBA", [band.point([v * c // 255 for v in range(256)]) for band, c in zip(part.split(), color)])


def _draw(canvas, part, corners, triangles):
    """Stretch each triangle of the part onto the canvas; corners are canvas pixels with u, v."""
    left = max(0, math.floor(min(p[0] for p in corners)) - 2)
    top = max(0, math.floor(min(p[1] for p in corners)) - 2)
    right = min(canvas.width, math.ceil(max(p[0] for p in corners)) + 2)
    low = min(canvas.height, math.ceil(max(p[1] for p in corners)) + 2)
    if right <= left or low <= top:
        return
    layer = Image.new("RGBA", (right - left, low - top))
    soft = part.convert("RGBa")             # so that clear pixels do not leave light edges
    for triangle in triangles:
        (x0, y0, u0, v0), (x1, y1, u1, v1), (x2, y2, u2, v2) = (corners[i] for i in triangle)
        area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
        if abs(area) < 1e-6:
            continue
        x_from, y_from = max(left, math.floor(min(x0, x1, x2)) - 1), max(top, math.floor(min(y0, y1, y2)) - 1)
        x_to, y_to = min(right, math.ceil(max(x0, x1, x2)) + 1), min(low, math.ceil(max(y0, y1, y2)) + 1)
        if x_to <= x_from or y_to <= y_from:
            continue
        found = []
        for s0, s1, s2 in ((u0 * part.width, u1 * part.width, u2 * part.width),
                           (v0 * part.height, v1 * part.height, v2 * part.height)):
            across = ((s1 - s0) * (y2 - y0) - (s2 - s0) * (y1 - y0)) / area
            down = ((s2 - s0) * (x1 - x0) - (s1 - s0) * (x2 - x0)) / area
            found += [across, down, s0 + across * (x_from - x0) + down * (y_from - y0)]
        size = (x_to - x_from, y_to - y_from)
        piece = soft.transform(size, Image.Transform.AFFINE, found, Image.Resampling.BILINEAR).convert("RGBA")
        mask = Image.new("L", size)
        shape = [(x - x_from, y - y_from) for x, y in ((x0, y0), (x1, y1), (x2, y2))]
        ImageDraw.Draw(mask).polygon(shape, fill=255, outline=255)
        layer.paste(piece, (x_from - left, y_from - top), mask)
    canvas.alpha_composite(layer, (left, top))


def standing_png(skel, atlas, sheets, animation="idle", *, lights=False):
    """PNG bytes and size of the standing picture. ``sheets`` maps an atlas page name to PNG bytes.
    ``lights`` also draws the parts the game adds as light, as if they were solid.

    Raises ValueError when the files are not complete or use something this reader does not know.
    """
    skeleton = read_skeleton(skel)
    if skeleton.has_ik:
        raise ValueError("bone chains with a target are not supported")
    frame = skeleton.animations.get(animation) or next(iter(skeleton.animations.values()), None)
    if frame is None:
        raise ValueError("no animation in the skeleton file")
    regions, loaded = {}, {}
    try:
        for page in atlas_pages(atlas):
            for region in page.regions:
                regions.setdefault(region[0], (page, region))
        parts = [p for p in _parts(skeleton, frame, lights) if p[0] in regions]
        if not parts:
            raise ValueError("no visible part")
        if sum(len(p[4]) for p in parts) > MAX_TRIANGLES:
            raise ValueError("too many triangles")
        xs, ys = ([p[axis] for part in parts for p in part[3]] for axis in (0, 1))
        if not all(map(math.isfinite, xs + ys)):
            raise ValueError("bad part place")
        width, height = max(xs) - min(xs), max(ys) - min(ys)
        if min(width, height) <= 1e-3:
            raise ValueError("empty picture")
        scale = OVERSAMPLE * min(HEIGHT / height, MAX_WIDTH / width)
        canvas = Image.new("RGBA", (math.ceil(width * scale) + 4, math.ceil(height * scale) + 4))
        for name, color, whole, corners, triangles in parts:
            page, region = regions[name]
            if page.name not in loaded:
                with Image.open(BytesIO(sheets[page.name]), formats=("PNG",)) as sheet:
                    if sheet.width * sheet.height > MAX_SHEET_PIXELS:
                        raise ValueError("sheet is too large")
                    loaded[page.name] = sheet.convert("RGBA")
            part = _tinted(_cut(loaded[page.name], page, region, whole), color)
            _draw(canvas, part, [((x - min(xs)) * scale + 2, (max(ys) - y) * scale + 2, u, v) for x, y, u, v in corners], triangles)
        box = canvas.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
        if box is None:
            raise ValueError("empty picture")
        picture = canvas.crop(box).convert("RGBa")
        size = tuple(max(1, round(v / OVERSAMPLE)) for v in picture.size)
        picture = picture.resize(size, Image.Resampling.BOX).convert("RGBA")
        out = BytesIO()
        picture.save(out, "PNG")
        return out.getvalue(), size
    except (KeyError, OSError, SyntaxError, IndexError, OverflowError, Image.DecompressionBombError) as error:
        raise ValueError("standing picture could not be made") from error
