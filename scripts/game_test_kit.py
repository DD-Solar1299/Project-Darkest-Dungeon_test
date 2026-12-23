"""One mod that checks in a single game session what this program makes (hero, map and quest, skin, icon, names, merging).

    python -X utf8 scripts/game_test_kit.py --game <DarkestDungeon folder> --out <new folder for the finished mods>

Five small mods are made with the program's own services, merged with Mod Builder into one and written with Export Mod.
The game folder is only read. The result holds renamed and recoloured game art, so it is for the user's own PC and is
never shared or committed. The five mods are also written one by one, to find the cause when the merged one fails.
"""
import argparse
import csv
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from uuid import UUID
import xml.etree.ElementTree as ET

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / "src"), str(Path(__file__).resolve().parent)]

import look_check_mod as look  # noqa: E402
from dd_viewer.backend.services.creation import recipes  # noqa: E402
from dd_viewer.backend.services.creation.service import CreationService  # noqa: E402
from dd_viewer.backend.services.modding import hero_template_io  # noqa: E402
from dd_viewer.backend.services.modding.mod_builder import ModBuilderService  # noqa: E402
from dd_viewer.backend.services.modding.saved_resources import _serializer  # noqa: E402
from dd_viewer.backend.settings.workspace_export import export_project  # noqa: E402
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage  # noqa: E402
from dd_viewer.shared.models import creation  # noqa: E402

FOLDER = "DD_Viewer_game_test"
TITLE = "DD Viewer game test"
SINGLE = "single_mods_only_if_something_fails"
KNIGHT, DECK = "testknight", 60         # many cards, so the new hero comes to the stage coach soon
PARTS = ("info", "art", "anim", "skins", "icons", "fx", "upgrades", "mode_upgrades", "camping", "loc")
QUEST_FROM, DUNGEON = "plot_tutorial_crypts", "crypts"
MONSTER, CURIO = "skeleton_common_A", "crate"
HP, SPEED = 55, 11                      # crusader level 0: one mod changes the armour line, another the weapon line
QUESTS = "campaign/quest/quest.plot_quests.json"


def text(path):
    return path.read_text(encoding="utf-8-sig")


def one(pattern, new, whole):
    changed, count = re.subn(pattern, new, whole, count=1, flags=re.M)
    if not count:
        raise SystemExit(f"not found in the game file: {pattern}")
    return changed


def knight(game, out):
    plan, result = hero_template_io.make(KNIGHT, out, game=game, base_id="crusader", mod_title="Test Knight",
                                         display_name="시험 기사", borrow_art=True, components=PARTS)
    if result is None:
        raise SystemExit(f"hero: {plan.as_dict()['findings']}")
    info = out / f"heroes/{KNIGHT}/{KNIGHT}.info.darkest"
    info.write_text(one(r"(?<=\.number_of_cards_in_deck )\d+", str(DECK), text(info)), encoding="utf-8", newline="\n")


def crusader_change(game, out, title, pattern, new):
    path = "heroes/crusader/crusader.info.darkest"
    (out / path).parent.mkdir(parents=True)
    (out / path).write_text(one(pattern, new, text(game / path)), encoding="utf-8", newline="\n")
    (out / "project.xml").write_text(f"<?xml version=\"1.0\" encoding=\"utf-8\"?>\n<project>\n\t<Title>{title}</Title>\n</project>\n", encoding="utf-8")


def quest_sample(game):
    """The game's quest and its texts, in the form the recipe reads."""
    data = json.loads(text(game / QUESTS))
    quest = next((q for q in data["plot_quests"] if q["id"] == QUEST_FROM), None)
    if quest is None:
        raise SystemExit(f"no quest {QUEST_FROM}")
    rows = []
    for table in sorted((game / "localization").glob("*.string_table.xml")):
        raw = text(table)
        if QUEST_FROM not in raw:
            continue
        for language in ET.fromstring(raw).iter("language"):
            if language.get("id") in ("koreana", "english"):
                rows += [(language.get("id"), e.get("id"), e.text or "") for e in language.iter("entry") if QUEST_FROM in e.get("id", "")]
    return {"quest": {QUEST_FROM: {"text": json.dumps(quest, ensure_ascii=False), "texts": rows}}}


def quest_map(game, saves):
    if not any((game / "monsters").glob(f"*/{MONSTER}")):
        raise SystemExit(f"no monster {MONSTER}")
    with open(game / "curios/curio_props.csv", encoding="utf-8-sig", newline="") as file:
        if not any(CURIO in row for row in csv.reader(file)):
            raise SystemExit(f"no curio {CURIO}")
    recipe = creation.RECIPE_BY_ID["map"]
    values = {**recipes.start("map")["values"], "name": "시험 지도", "name_en": "Test Map", "text": "프로그램이 만든 지도와 퀘스트예요.",
              "dungeon": DUNGEON, "sample": QUEST_FROM, "hall_monsters": MONSTER}
    rows = [{"x": 1, "right": "battle"}, {"x": 2, "room": "battle", "monsters": f"{MONSTER} {MONSTER}", "right": "open"},
            {"x": 3, "room": "curio", "curio": CURIO}]
    made = CreationService(saves=saves).save_mod("map", "ddvtest", "Test Map", values, [{**recipes.blank_row(recipe), **r} for r in rows],
                                                 None, quest_sample(game))
    if made["refused"]:
        raise SystemExit(f"map: {made['built']['findings']}")
    print("MAP NOTES", [(f["level"], f["code"], f["detail"]) for f in made["built"]["findings"]])
    return made["workspace_id"]


def export(saves, copy_id, game, work, out):
    work.mkdir()
    done = export_project(None, saves.get(UUID(copy_id)), inspect=_serializer().inspect, forbidden=(game,), destination=work)
    # A mod that already brings its own .loc2 keeps it; every other skipped name file is a failure.
    skipped = [row for row in done.loc2_skipped if row[1] != "LOC2_NAME_CONFLICT"]
    if done.blocked or skipped:
        raise SystemExit(f"export: {done.blocked} {skipped}")
    look.pack(done.folder, out)


def build(game, out):
    with tempfile.TemporaryDirectory() as temp:
        work, singles = Path(temp), out / SINGLE
        (work / "saves").mkdir()
        saves = FileWorkspaceSaveStorage(work / "saves")
        singles.mkdir(parents=True)
        # Edited images and skins, as Resource Manager > Export Mod writes them
        (work / "look").mkdir()
        shown = look.build(game, work / "look", work / "saves")
        if shown.blocked:
            raise SystemExit(f"look: {shown.blocked}")
        look.pack(shown.folder, singles / look.FOLDER)
        export(saves, quest_map(game, saves), game, work / "map", singles / "DDV_map_quest")
        knight(game, work / "knight")
        shutil.copytree(work / "knight", singles / "DDV_new_hero")
        crusader_change(game, singles / "DDV_crusader_hp", "Crusader HP", r'(?<=^armour: \.name "crusader_armour_0")(.*\.hp )\d+', rf"\g<1>{HP}")
        crusader_change(game, singles / "DDV_crusader_speed", "Crusader speed", r'(?<=^weapon: \.name "crusader_weapon_0")(.*\.spd )-?\d+', rf"\g<1>{SPEED}")
        builder = ModBuilderService(saves)
        mods = [{"kind": "folder", "path": str(p)} for p in sorted(singles.iterdir())]
        options = {"game": str(game), "mode": "whole", "title": TITLE}
        seen = builder.plan(mods, **options)
        if seen["refused"]:
            raise SystemExit(f"merge: {seen}")
        plan = seen["plan"]
        saved = builder.save(mods, plan["digest"], **options)
        if saved["refused"]:
            raise SystemExit(f"merge: {saved}")
        print("MERGED", [r["path"] for r in plan["files"] if r["how"] == "merged"], "CONFLICTS", plan.get("conflicts"))
        export(saves, saved["workspace_id"], game, work / "merged", out / FOLDER)
    for folder in singles.iterdir():    # the game lists a mod by this file
        look_list(folder)


def look_list(mod):
    rows = [f"{p.relative_to(mod).as_posix()} {p.stat().st_size}" for p in sorted(mod.rglob("*"))
            if p.is_file() and p.name not in ("project.xml", "preview_icon.png", "modfiles.txt")]
    (mod / "modfiles.txt").write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")


def verify(mod):
    info = text(mod / "heroes/crusader/crusader.info.darkest")
    checks = {
        "crusader hp": bool(re.search(rf'^armour: \.name "crusader_armour_0".*\.hp {HP}\b', info, re.M)),
        "crusader speed": bool(re.search(rf'^weapon: \.name "crusader_weapon_0".*\.spd {SPEED}\b', info, re.M)),
        "crusader skins": all(any((mod / f"heroes/crusader/crusader_{slot}").rglob("*.png")) for slot in "AE"),
        "icon": (mod / look.ICON).is_file(),
        "knight": (mod / f"heroes/{KNIGHT}/{KNIGHT}.info.darkest").is_file(),
        "map": (mod / "maps/ddvtest_map.dm").is_file(),
        "names": len(list((mod / "localization").glob("*_koreana.loc2"))) >= 2,
        "one project.xml": len(list(mod.rglob("project.xml"))) == 1,
    }
    for name, good in checks.items():
        print("OK  " if good else "FAIL", name)
    return all(checks.values())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--game", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.out.exists():
        parser.error(f"{args.out} already exists")
    if args.out.resolve().is_relative_to(args.game.resolve()):
        parser.error("the result must not go into the game folder")
    build(args.game, args.out)
    good = verify(args.out / FOLDER)
    size = sum(p.stat().st_size for p in (args.out / FOLDER).rglob("*") if p.is_file())
    print("MOD", args.out / FOLDER, f"{size / 1e6:.1f} MB")
    return not good


if __name__ == "__main__":
    raise SystemExit(main())
