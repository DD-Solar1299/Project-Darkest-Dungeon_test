"""Skin editing on copies of real hero skins: folder layout, slots in use, and every skin action.

    python -X utf8 scripts/skin_probe.py --game <DarkestDungeon folder> [--mods <mods folder>] [--recolour 6]

Originals are only read. Every skin is added to a temporary saved copy, moved, removed and undone;
a few are also recoloured. The copies are deleted at the end. Prints counts and folder names only.
"""
import argparse
from collections import Counter, defaultdict
import hashlib
from pathlib import Path
import random
import re
import sys
import tempfile
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.services.modding.saved_skins import SavedSkinService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.shared.models.image_edit import ImageEdit

EXAMPLES = 12
PER_MOD = 3
HUE = ImageEdit(hue=60)


def skin_folders(root):
    """[(hero folder, skin folder, slot)] for heroes/<id>/<id>_<letter>, also under DLC folders."""
    homes = [root / "heroes", *root.glob("dlc/*/heroes")]
    for home in homes:
        for hero in sorted(p for p in home.glob("*") if p.is_dir()):
            for folder in sorted(p for p in hero.iterdir() if p.is_dir()):
                if re.fullmatch(re.escape(hero.name) + "_[A-Za-z]", folder.name, re.I):
                    yield hero, folder, folder.name[-1].upper()


def files_of(folder):
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def digest(files):
    return {name: hashlib.sha256(raw).digest() for name, raw in files.items()}


class Tester:
    def __init__(self, folder):
        self.saves = FileWorkspaceSaveStorage(folder)
        self.resources = SavedResourceService(self.saves)
        self.skins = SavedSkinService(self.resources)
        self.faults, self.refused, self.warnings = [], Counter(), Counter()
        self.times = defaultdict(list)

    def timed(self, name, call):
        start = time.perf_counter()
        result = call()
        self.times[name].append(time.perf_counter() - start)
        return result

    def stored(self, copy_id, folder):
        return {f.path[len(folder) + 1:]: f.content for f in self.saves.get(copy_id).files
            if f.path.startswith(folder + "/")}

    def expect(self, ok, label, what):
        if not ok:
            self.faults.append(f"{label}: {what}")

    def run(self, label, folder, recolour):
        original = files_of(folder)
        wanted = {n: raw for n, raw in original.items() if n.casefold().endswith((".png", ".atlas", ".skel"))}
        found = self.skins.inspect_folder(folder)
        hero = folder.parent.name
        self.expect((found.hero or "").casefold() == hero.casefold(), label, f"hero read as {found.hero}")
        change = self.timed("add", lambda: self.skins.check_add(None, None, folder, hero, "E", label))
        self.warnings.update(key for key, _ in change.warnings)
        view = self.timed("save", lambda: self.skins.apply(change))
        copy, home = view.copy_id, f"heroes/{hero}/{hero}_"
        try:
            self.expect(self.stored(copy, home + "E") == wanted, label, "added files differ from the folder")
            row = next(iter(self.skins.list(copy).sets), None)
            self.expect(row is not None and row.slot == "E" and row.image is not None, label, "not listed with a picture")
            view = self.skins.apply(self.skins.check_move(copy, view.token, home + "E", "H"))
            self.expect(self.stored(copy, home + "H") == wanted and not self.stored(copy, home + "E"), label, "move")
            if recolour:
                change = self.timed("recolour copy", lambda: self.skins.check_copy(copy, view.token, home + "H", "I", HUE))
                self.warnings.update(key for key, _ in change.warnings)
                view = self.skins.apply(change)
                new = self.stored(copy, home + "I")
                self.expect(self.stored(copy, home + "H") == wanted and new.keys() == wanted.keys(), label, "copy")
                self.expect(all(new[n] == raw for n, raw in wanted.items() if not n.casefold().endswith(".png")), label,
                    "atlas or skeleton changed")
                self.expect(any(new[n] != raw for n, raw in wanted.items()), label, "no image changed colour")
                view = self.resources.undo(copy, view.token)
            view = self.skins.apply(self.skins.check_remove(copy, view.token, home + "H"))
            self.expect(not self.stored(copy, home + "H"), label, "remove")
            view = self.resources.undo(copy, view.token)
            self.expect(self.stored(copy, home + "H") == wanted, label, "undo")
        finally:
            self.saves.delete(copy)
        self.expect(digest(files_of(folder)) == digest(original), label, "ORIGINAL CHANGED")


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--game", type=Path, required=True)
    args.add_argument("--mods", type=Path, help="folder whose direct sub-folders are mods")
    args.add_argument("--recolour", type=int, default=6, help="how many skins are also recoloured")
    args = args.parse_args()
    game = [("game", *s) for s in skin_folders(args.game)]
    mods = [(p.name, *s) for p in sorted(args.mods.iterdir()) if p.is_dir() for s in skin_folders(p)] if args.mods else []
    print(f"SKINS game={len(game)} heroes={len({s[1] for s in game})} mods={len(mods)} in {len({s[0] for s in mods})} mod folders")
    print("SLOTS game", dict(sorted(Counter(s[3] for s in game).items())))
    print("SLOTS mods", dict(sorted(Counter(s[3] for s in mods).items())))
    owners = {s[1].name.casefold() for s in game}
    print("SLOTS mods, heroes of the game", dict(sorted(Counter(s[3] for s in mods if s[1].name.casefold() in owners).items())))
    kinds, layouts, lettered = Counter(), Counter(), []
    for _, _, folder, _ in (*game, *mods):
        names = [p.relative_to(folder) for p in folder.rglob("*") if p.is_file()]
        kinds.update(n.suffix.casefold() or "(none)" for n in names)
        layouts[" + ".join(sorted({n.parts[0] + "/" if len(n.parts) > 1 else "files" for n in names})) or "empty"] += 1
        lettered += [f"{folder.name}/{n.as_posix()}" for n in names if folder.name.casefold() in n.name.casefold()]
    print("FILES", dict(kinds.most_common(15)))
    print("LAYOUTS", dict(layouts.most_common(10)))
    print(f"NAMED AFTER THE SLOT {len(lettered)}", lettered[:EXAMPLES])
    seen, chosen = Counter(), list(game)
    for skin in mods:
        seen[skin[0]] += 1
        if seen[skin[0]] <= PER_MOD:
            chosen.append(skin)
    recoloured = set(random.Random(1).sample(range(len(chosen)), min(args.recolour, len(chosen))))
    with tempfile.TemporaryDirectory(prefix="dd_skin_probe_") as folder:
        test, passed = Tester(Path(folder)), 0
        for i, (source, hero, skin, _) in enumerate(chosen):
            label, before = f"{source}: {hero.name}/{skin.name}", len(test.faults)
            try:
                test.run(label, skin, i in recoloured)
            except Refused as error:
                test.refused[error.reason] += 1
                print(f"   refused {label}: {error.reason} {error.detail}")
                continue
            passed += len(test.faults) == before
    print(f"TESTED {len(chosen)} passed={passed} recoloured={len(recoloured)} refused={dict(test.refused)}")
    print("NOTES", dict(test.warnings))
    for name, values in test.times.items():
        values.sort()
        print(f"TIME {name}: median={values[len(values) // 2]:.2f}s slowest={values[-1]:.2f}s")
    print(f"FAULTS {len(test.faults)}")
    for line in test.faults[:20]:
        print("  ", line)
    return 1 if test.faults else 0


if __name__ == "__main__":
    raise SystemExit(main())
