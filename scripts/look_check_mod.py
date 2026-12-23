"""Small mod that shows in the game whether images and skins edited in the Resource Manager appear.

    python -X utf8 scripts/look_check_mod.py --game <DarkestDungeon folder> --out <folder for the finished mod>

It is made with the Resource Manager's own services and Export Mod. The game folder is only read.
The result holds recoloured game images, so it is for the user's own PC and is never shared or committed.
What to look at in the game:
  A slot     every crusader in palette A has shifted colours (skin replaced);
  E slot     a palette after D can be chosen and shows a third colouring (skin added);
  skill icon the first crusader skill icon has other colours (single image edited).
"""
import argparse
from pathlib import Path
import shutil
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dd_viewer.backend.services.modding.saved_resources import SavedResourceService, _serializer
from dd_viewer.backend.services.modding.saved_skins import SavedSkinService
from dd_viewer.backend.settings.workspace_export import export_project
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.shared.models.image_edit import ImageEdit

HERO = "crusader"
ICON = f"heroes/{HERO}/{HERO}.ability.one.png"
TITLE = "DD Viewer look check"
FOLDER = "DD_Viewer_look_check"


def pack(exported, mod):
    """The mod folder itself: exported files plus modfiles.txt ("<path> <size>"), without Export Mod's notes."""
    shutil.copytree(exported, mod, ignore=shutil.ignore_patterns("manifest.json", "README_*"))
    rows = [f"{p.relative_to(mod).as_posix()} {p.stat().st_size}" for p in sorted(mod.rglob("*"))
        if p.is_file() and p.name not in ("project.xml", "preview_icon.png")]
    (mod / "modfiles.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def build(game, out, work):
    saves = FileWorkspaceSaveStorage(work)
    files = SavedResourceService(saves)
    skins = SavedSkinService(files)
    source = game / "heroes" / HERO / f"{HERO}_A"
    view = skins.apply(skins.check_add(None, None, source, HERO, "A", TITLE))
    skin = f"heroes/{HERO}/{HERO}_A"
    view = skins.apply(skins.check_copy(view.copy_id, view.token, skin, "E", ImageEdit(hue=90)))
    view = skins.apply(skins.check_recolour(view.copy_id, view.token, skin, ImageEdit(hue=180)))
    view = files.apply(files.check("ADD", view.copy_id, view.token, ICON, game / ICON))
    view = files.apply(files.edit_image(view.copy_id, view.token, ICON, ImageEdit(hue=120, saturation=200))[0])
    portrait = source / f"{HERO}_portrait_roster.png"
    if portrait.is_file():
        view = files.apply(files.check("ADD", view.copy_id, view.token, "preview_icon.png", portrait))
    return export_project(None, saves.get(view.copy_id), inspect=_serializer().inspect, forbidden=(game,), destination=out)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    mod = args.out / FOLDER
    if mod.exists():
        parser.error(f"{mod} already exists")
    with tempfile.TemporaryDirectory() as work:
        saves, exports = Path(work) / "saves", Path(work) / "exports"
        saves.mkdir()
        exports.mkdir()
        outcome = build(args.game, exports, saves)
        if not outcome.blocked:
            pack(outcome.folder, mod)
    print("MOD", mod)
    print("FILES", len(outcome.files), "BLOCKED", outcome.blocked)
    return bool(outcome.blocked)


if __name__ == "__main__":
    raise SystemExit(main())
