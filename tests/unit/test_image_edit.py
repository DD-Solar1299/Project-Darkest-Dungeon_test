"""PNG crop, resize and colour edits (CR-V2-RES-001 R004): synthetic images only."""
from io import BytesIO
import struct
import zlib
import pytest
from dd_viewer.backend.resources.image_edit import edit_png
from dd_viewer.backend.resources.metadata import png_size
from dd_viewer.shared.models.image_edit import ImageEdit
from tests.unit.test_saved_resources import FILES, make, refused

Image = pytest.importorskip("PIL.Image")


def image(size=(8, 4), color=(200, 40, 40, 255), mode="RGBA", paint=()):
    im = Image.new(mode, size, color)
    for xy, value in paint:
        im.putpixel(xy, value)
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


def pixels(raw):
    im = Image.open(BytesIO(raw))
    im.load()
    return im


def test_crop_then_size():
    raw = image(paint=[((2, 1), (0, 0, 255, 255))])
    cut = pixels(edit_png(raw, ImageEdit(crop=(2, 1, 3, 2))))
    assert cut.size == (3, 2) and cut.getpixel((0, 0)) == (0, 0, 255, 255) and cut.getpixel((1, 0)) == (200, 40, 40, 255)
    assert png_size(edit_png(raw, ImageEdit(crop=(0, 0, 4, 4), size=(16, 12)))) == (16, 12)


def test_resize_does_not_bleed_hidden_colour():
    raw = image((8, 8), (0, 255, 0, 0), paint=[((x, y), (255, 0, 0, 255)) for x in range(4) for y in range(8)])
    out = pixels(edit_png(raw, ImageEdit(size=(4, 4))))
    assert all(p[1] < 8 for p in (out.getpixel((x, y)) for x in range(4) for y in range(4)) if p[3] > 16)


def test_colour_keeps_transparency():
    raw = image(paint=[((0, 0), (200, 40, 40, 0)), ((1, 0), (200, 40, 40, 100))])
    turned = pixels(edit_png(raw, ImageEdit(hue=120)))
    r, g, b, a = turned.getpixel((5, 2))
    assert g > 180 and r < 60 and b < 60 and a == 255
    assert [turned.getpixel((x, 0))[3] for x in (0, 1)] == [0, 100]
    grey = pixels(edit_png(raw, ImageEdit(saturation=0))).getpixel((5, 2))
    assert grey[0] == grey[1] == grey[2]
    assert pixels(edit_png(raw, ImageEdit(brightness=0))).getpixel((5, 2)) == (0, 0, 0, 255)
    assert [pixels(edit_png(raw, ImageEdit(opacity=50))).getpixel((x, 0))[3] for x in (0, 1, 5)] == [0, 50, 128]


def test_modes():
    assert pixels(edit_png(image(mode="RGB", color=(1, 2, 3)), ImageEdit(size=(2, 2)))).mode == "RGB"
    assert pixels(edit_png(image(mode="RGB", color=(1, 2, 3)), ImageEdit(opacity=40))).mode == "RGBA"
    palette = BytesIO()
    indexed = Image.new("P", (4, 4), 1)
    indexed.putpalette([0, 0, 0, 255, 0, 0, 0, 255, 0])
    indexed.save(palette, "PNG", transparency=1)
    assert pixels(edit_png(palette.getvalue(), ImageEdit(crop=(0, 0, 2, 2)))).getpixel((0, 0))[3] == 0


def test_refused_edits():
    raw = image()
    for edit in (ImageEdit(crop=(6, 0, 4, 2)), ImageEdit(size=(5000, 10))):
        with pytest.raises(ValueError):
            edit_png(raw, edit)
    for bad in (dict(crop=(0, 0, 0, 1)), dict(crop=(-1, 0, 1, 1)), dict(size=(0, 1)), dict(hue=181), dict(opacity=101),
            dict(size=(1.5, 2)), dict(size=[1, 2])):
        with pytest.raises(ValueError):
            ImageEdit(**bad)
    noisy = image((32, 32), paint=[((x, y), (x * 7 % 256, y * 31 % 256, x * y % 256, 255)) for x in range(32) for y in range(32)])
    with pytest.raises(ValueError):
        edit_png(noisy[:len(noisy) // 2], ImageEdit(hue=10))
    chunk = lambda kind, data: struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    deep = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1, 1, 16, 2, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(b"\0" * 7)) + chunk(b"IEND", b"")
    with pytest.raises(ValueError):
        edit_png(deep, ImageEdit(hue=10))


def test_edit_in_a_saved_copy(tmp_path):
    saves, service, copy = make(tmp_path)
    token = service.open(copy).token
    change, shown = service.edit_image(copy, token, "fx/hit/hit.png", ImageEdit(crop=(0, 0, 4, 4)))
    assert change.warnings == ("SIZE_DIFFERS", "ATLAS_USES") and shown.dimensions == (4, 4) and shown.png == change.content
    assert saves.get(copy).generation == 0
    same_size, _ = service.edit_image(copy, token, "fx/hit/hit.png", ImageEdit(opacity=50))
    assert same_size.warnings == ()
    view = service.apply(change)
    assert {f.path: f.dimensions for f in view.files}["fx/hit/hit.png"] == (4, 4)
    service.undo(copy, view.token)
    assert {f.path: f.content for f in saves.get(copy).files} == FILES
    token = service.open(copy).token
    refused(lambda: service.edit_image(copy, token, "scripts/rules.json", ImageEdit()), "other_type")
    refused(lambda: service.edit_image(copy, token, "fx/hit/hit.png", ImageEdit(crop=(0, 0, 99, 1))), "bad_edit")
    refused(lambda: service.edit_image(copy, "old", "fx/hit/hit.png", ImageEdit(hue=5)), "changed")


def test_swap_and_layer():
    from dd_viewer.shared.models.image_edit import ColourSwap, ImageLayer
    base = image(mode="RGBA", color=(200, 40, 40, 255))
    size = pixels(base).size
    assert pixels(edit_png(base, ImageEdit(swap=ColourSwap((210, 50, 50), (50, 50, 210), 20)))).getpixel((0, 0)) == (40, 40, 200, 255)
    assert pixels(edit_png(base, ImageEdit(swap=ColourSwap((90, 50, 50), (0, 0, 0), 20)))).getpixel((0, 0)) == (200, 40, 40, 255)
    out = BytesIO()
    Image.new("RGBA", (2, 2), (0, 0, 255, 255)).save(out, "PNG")
    blue = out.getvalue()
    over = pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, 1, 0))))
    assert over.size == size and [over.getpixel((x, 0))[:3] for x in range(4)] == [(200, 40, 40), (0, 0, 255), (0, 0, 255), (200, 40, 40)]
    assert pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, mode="under")))).getpixel((0, 0))[:3] == (200, 40, 40)
    assert pixels(edit_png(base, ImageEdit(opacity=0, layer=ImageLayer(blue, mode="under")))).getpixel((0, 0)) == (0, 0, 255, 255)
    assert pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, mode="multiply")))).getpixel((0, 0))[:3] == (0, 0, 40)
    assert pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, mode="screen")))).getpixel((0, 0))[:3] == (200, 40, 255)
    half = pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, -1, 0, 100, 50)))).getpixel((0, 0))
    assert abs(half[0] - 100) < 3 and half[3] == 255
    assert pixels(edit_png(base, ImageEdit(layer=ImageLayer(blue, 0, 0, 200)))).getpixel((3, 3))[:3] == (0, 0, 255)
    for bad in (lambda: ImageLayer(b""), lambda: ImageLayer(blue, mode="x"), lambda: ImageLayer(blue, scale=0), lambda: ColourSwap((1, 2), (1, 2, 3)),
            lambda: edit_png(base, ImageEdit(layer=ImageLayer(b"not a png")))):
        with pytest.raises(ValueError):
            bad()
