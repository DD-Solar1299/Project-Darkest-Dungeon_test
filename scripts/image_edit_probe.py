"""Image edit on copies of real PNGs: are the untouched parts of the picture really unchanged?

    python -X utf8 scripts/image_edit_probe.py --game <DarkestDungeon folder> [--sample 300] [--sheet <new .png>]

Originals are only read. The edits go through SavedResourceService in a temporary saved copy that is
deleted at the end. ``--sheet`` writes a before/after picture for a person to look at; it holds game
art, so keep it out of the repository. Prints counts and paths relative to the game folder.
"""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
from pathlib import Path
import random
import sys
import tempfile
import time
from uuid import uuid4

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from PIL import Image, ImageChops, ImageDraw

from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage, SavedProject, now
from dd_viewer.shared.models.image_edit import ImageEdit
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

BATCH_BYTES = 24 * 1024 * 1024
SHEET_ROWS = 6


def rgba(raw):
    with Image.open(BytesIO(raw)) as image:
        return image.convert("RGBA")


def same(a, b):
    return a.size == b.size and all(high == 0 for _, high in ImageChops.difference(a, b).getextrema()) \
        if a.mode != "L" else a.size == b.size and ImageChops.difference(a, b).getextrema()[1] == 0


def edits(width, height):
    box = (width // 4, height // 4, max(1, width // 2), max(1, height // 2))
    return {"nothing": ImageEdit(), "crop": ImageEdit(crop=box),
        "half size": ImageEdit(size=(max(1, width // 2), max(1, height // 2))), "hue": ImageEdit(hue=60),
        "saturation": ImageEdit(saturation=40), "brightness": ImageEdit(brightness=130), "opacity": ImageEdit(opacity=50)}


def wrong(name, edit, before, after):
    """What differs from the promise of this edit, or None."""
    alpha, new_alpha = before.getchannel("A"), after.getchannel("A")
    if name == "nothing":
        return None if same(before, after) else "pixels changed"
    if name == "crop":
        x, y, w, h = edit.crop
        return None if same(before.crop((x, y, x + w, y + h)), after) else "cropped pixels changed"
    if name == "half size":
        return None if after.size == edit.size else "wrong size"
    if name == "opacity":
        if not same(before.convert("RGB"), after.convert("RGB")):
            return "colour changed"
        return None if same(alpha.point([round(i / 2) for i in range(256)]), new_alpha) else "wrong opacity"
    return None if same(alpha, new_alpha) else "transparency changed"


def batches(files):
    group, size = [], 0
    for path in files:
        length = path.stat().st_size
        if group and size + length > BATCH_BYTES:
            yield group
            group, size = [], 0
        group.append(path)
        size += length
    if group:
        yield group


def sheet(rows, target):
    cell = 230
    names = list(rows[0][1])
    canvas = Image.new("RGB", (cell * len(names), (cell + 16) * len(rows)), (90, 110, 90))
    draw = ImageDraw.Draw(canvas)
    for y, (path, pictures) in enumerate(rows):
        for x, name in enumerate(names):
            picture = pictures[name].copy()
            picture.thumbnail((cell - 6, cell - 6))
            canvas.paste(picture, (x * cell + 3, y * (cell + 16) + 16), picture)
            draw.text((x * cell + 3, y * (cell + 16) + 2), name if x else path[-36:], fill="white")
    canvas.save(target)


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--game", type=Path, required=True)
    args.add_argument("--sample", type=int, default=300)
    args.add_argument("--sheet", type=Path)
    args = args.parse_args()
    if args.sheet and (args.sheet.exists() or args.game.resolve() in args.sheet.resolve().parents):
        sys.exit("--sheet must be a new file outside the game folder")
    found = sorted(p for p in args.game.rglob("*.png") if p.is_file())
    if not found:
        sys.exit("no PNG found")
    pick = random.Random(1)
    chosen = pick.sample(found, min(args.sample, len(found)))
    chosen += [p for p in sorted(found, key=lambda p: -p.stat().st_size)[:5] if p not in chosen]
    shown_paths = set(pick.sample(chosen, min(SHEET_ROWS, len(chosen))))
    kinds, refusals, faults, times, growth, rows = Counter(), Counter(), [], [], [], []
    digests, tried, saved = {}, 0, 0
    with tempfile.TemporaryDirectory(prefix="dd_image_probe_") as folder:
        for group in batches(chosen):
            raws = {p: p.read_bytes() for p in group}
            digests.update((p, hashlib.sha256(raw).digest()) for p, raw in raws.items())
            names = {p: p.relative_to(args.game).as_posix() for p in group}
            root = Path(tempfile.mkdtemp(dir=folder))
            saves = FileWorkspaceSaveStorage(root)
            project = SavedProject(uuid4(), 0, now(), validated_files(
                [WorkspaceFile(uuid4(), names[p], raw) for p, raw in raws.items()]))
            saves.save(project)
            service, copy = SavedResourceService(saves), project.workspace_id
            token = service.open(copy).token
            change = None
            for path, raw in raws.items():
                kinds["colour type %d, %d bit%s" % (raw[25], raw[24], ", interlaced" if raw[28] else "")] += 1
                before = rgba(raw)
                pictures = {"original": before}
                for name, edit in edits(*before.size).items():
                    start = time.perf_counter()
                    try:
                        candidate, _ = service.edit_image(copy, token, names[path], edit)
                    except Refused as error:
                        refusals[f"{name}: {error.reason}"] += 1
                        continue
                    times.append(time.perf_counter() - start)
                    tried += 1
                    after = rgba(candidate.content)
                    pictures[name] = after
                    problem = wrong(name, edit, before, after)
                    if problem:
                        faults.append(f"{names[path]} | {name}: {problem}")
                    if name == "nothing":
                        growth.append(len(candidate.content) / len(raw))
                    if name == "opacity":
                        change = candidate
                if path in shown_paths and len(pictures) == 8:
                    rows.append((names[path], pictures))
            if change is not None:                       # one real save and undo for each group
                view = service.apply(change)
                stored = {f.path: f.content for f in saves.get(copy).files}
                service.undo(copy, view.token)
                back = {f.path: f.content for f in saves.get(copy).files}
                if change.content not in stored.values() or back != {names[p]: r for p, r in raws.items()}:
                    faults.append("save or undo did not give the expected files")
                saved += 1
    changed = sum(hashlib.sha256(p.read_bytes()).digest() != d for p, d in digests.items())
    times.sort()
    growth.sort()
    print(f"PNG in game={len(found)} tested={len(chosen)} edits={tried} saves+undos={saved}")
    print("KINDS", dict(kinds))
    print("REFUSED", dict(refusals))
    if times:
        print(f"TIME median={times[len(times) // 2]:.3f}s slowest={times[-1]:.2f}s")
        print(f"SIZE of an unedited save / original: median={growth[len(growth) // 2]:.2f} largest={growth[-1]:.2f}")
    print(f"FAULTS {len(faults)}")
    for line in faults[:20]:
        print("  ", line)
    print(f"ORIGINALS changed={changed} of {len(digests)}")
    if args.sheet and rows:
        sheet(rows, args.sheet)
        print("SHEET rows", len(rows))
    return 1 if faults or changed else 0


if __name__ == "__main__":
    raise SystemExit(main())
