"""System recipes: one filled-in form -> the files of one connected system.

Every file is additive (own name + fixed suffix), so nothing of the game or another mod is
replaced. Only fields seen in the original game and official DLC files are written. How the parts
act together in the game has not been run, and every result says so.
"""
from base64 import b64encode
import json
import re
from uuid import uuid4

from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.services.creation import map_file
from dd_viewer.backend.services.creation.hero_file import HeroFile
from dd_viewer.backend.services.hamlet.mod_maker import references as event_references
from dd_viewer.backend.services.modding import codex_template as ct
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, Draft
from dd_viewer.backend.parser.formats import parse_darkest
from dd_viewer.shared.models.creation import ACTIONS, CONDITIONS, MAP_SIZE, PLAIN_STATS, RECIPE_BY_ID, SPECIAL_EFFECTS, STATS
from dd_viewer.shared.models.dungeon import MAX_SLOTS

MAX_NUMBER = 1_000_000
_DATA_ID = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,63}")


class _Findings(list):
    def add(self, level, code, detail=""):
        self.append({"level": level, "code": code, "detail": str(detail)})


def blank_row(recipe):
    return {c.key: c.default for c in recipe.columns}


def start(recipe_id):
    """The form as it opens: {"values", "rows"}."""
    recipe = RECIPE_BY_ID[recipe_id]
    return {"values": {f.key: f.default for f in recipe.fields}, "rows": [{**blank_row(recipe), **r} for r in recipe.start_rows]}


def _read(form, value, where, found):
    """A typed value of one form field; a wrong one is reported and replaced by the default."""
    if form.kind == "check":
        if isinstance(value, bool):
            return value
    elif form.kind == "choice":
        if value in form.choices:
            return value
    elif form.kind == "keep" and str(value).strip() == "":
        return ""
    elif form.kind == "sample":
        if isinstance(value, str):
            return value.strip()
    elif form.kind == "text":
        if isinstance(value, str) and len(value) <= 2000 and "]]>" not in value and "\0" not in value:
            return " ".join(value.split())
    else:
        try:
            if isinstance(value, bool):
                raise ValueError
            number = float(str(value).strip().removesuffix("%"))
            if abs(number) <= MAX_NUMBER and (form.kind == "number" or number >= 0 and number == int(number)):
                return int(number) if number == int(number) else number
        except ValueError:
            pass
    found.add("error", "bad_value", f"{where}{form.key}: {value}")
    return form.default


def build(recipe_id, mod_id, title, values, rows, known=(), samples=None):
    """``samples`` = {group: {ID: record}} from ``creation.samples``.

    {"ok", "files": [{path, content}], "resources": [paths], "findings", "made": [{type, id, name}]}. A binary file has its bytes in "data" (base64) and a readable picture in "content". Writes nothing."""
    recipe = RECIPE_BY_ID.get(recipe_id)
    found = _Findings()
    if recipe is None:
        found.add("error", "no_recipe", recipe_id)
        return _result(found)
    if not isinstance(mod_id, str) or not ct.MOD_ID.fullmatch(mod_id):
        found.add("error", "mod_id", mod_id)
        return _result(found)
    if not recipe.min_rows <= len(rows) <= recipe.max_rows:
        found.add("error", "row_count", f"{recipe.min_rows}~{recipe.max_rows}")
        return _result(found)
    values = {f.key: _read(f, values.get(f.key, f.default), "", found) for f in recipe.fields}
    rows = [{c.key: _read(c, r.get(c.key, c.default), f"{i}. ", found) for c in recipe.columns} for i, r in enumerate(rows, 1)]
    known = {k: frozenset(v) for k, v in dict(known or ()).items()}
    title = " ".join(title.split()) or mod_id
    if recipe_id in ("events", "economy"):
        return _events(mod_id, title, rows, known, found)
    if recipe_id == "quests":
        return _quests(mod_id, title, values, rows, (samples or {}).get("quest") or {}, found)
    if recipe_id == "map":
        return _map(mod_id, title, values, rows, known, (samples or {}).get("quest") or {}, found)
    if recipe_id == "modes":
        return _modes(mod_id, title, values, rows, known, samples or {}, found)
    heroes = []
    if recipe_id == "combat":
        drafts, made = _combat(mod_id, rows, known, (samples or {}).get("effect") or {}, found)
        heroes = _into_skills(mod_id, rows, (samples or {}).get("hero") or {}, found) if made else []
    else:
        drafts, made = (_progression if recipe_id == "progression" else _conditional)(mod_id, values, rows, known, found)
    if not drafts:
        return _result(found)
    files, resources = _codex_files(mod_id, title, drafts, known, found)
    return _result(found, [*files, *heroes], resources, made)


def _codex_files(mod_id, title, drafts, known, found):
    """(files, pictures to add) of codex records; their findings are added to ``found``."""
    # Every ID group is present, empty when nothing was read: the maker then reports it as unchecked.
    groups = {**dict.fromkeys(ct._KIND_WORDS, frozenset()), **known}
    planned = ct.plan(tuple(drafts), mod_id=mod_id, title=title, known=tuple(groups.items()))
    # The codex maker words its own findings; its note on .loc2 is about writing a folder, not a saved copy.
    found.extend({"level": f.level, "code": "", "detail": f.message + (f" ({f.path})" if f.path else "")}
                 for f in planned.findings if f.code not in ("loc_build", "not_game_tested"))
    return [{"path": f.path, "content": f.content} for f in planned.files if f.content is not None], [f.path for f in planned.files if f.content is None]


def _table(mod_id, entries, found):
    """The file of the mod's own texts, checked the way the export will compile it."""
    path, table = f"localization/{mod_id}.string_table.xml", ct._names_xml(entries)
    try:
        compile_string_table(path, table.encode())
    except Loc2Error as error:
        found.add("error", "bad_text", error)
    return {"path": path, "content": table}


def _result(found, files=(), resources=(), made=()):
    if files:
        found.add("info", "loc2_at_export")
        found.add("info", "not_game_tested")
    ok = bool(files) and not any(f["level"] == "error" for f in found)
    return {"ok": ok, "files": list(files) if ok else [], "resources": list(resources), "findings": list(found), "made": list(made) if ok else []}


def _names(row):
    """((language, name, description), ...). The Korean text stands in for a missing English one."""
    return (("koreana", row["name"], row["text"]), ("english", row["name_en"] or row["name"], row["text"]))


def _buffs(prefix, stat, amount, rule="always", unless=False, number=0, text=""):
    """(IDs, drafts) of one stat choice; damage needs two buffs."""
    ids, drafts = [], []
    share = amount if stat in PLAIN_STATS else round(amount / 100, 6)
    for i, (stat_type, sub_type) in enumerate(STATS[stat]):
        ids.append(f"{prefix}{'ab'[i]}" if len(STATS[stat]) > 1 else prefix)
        drafts.append(_draft("buff", {"id": ids[-1], "stat_type": stat_type, "stat_sub_type": sub_type, "amount": share,
            "remove_if_not_active": False, "rule_type": rule, "is_false_rule": unless, "rule_data": {"float": number, "string": text}}))
    return ids, drafts


def _draft(type_id, changes, names=()):
    value = {**json.loads(DRAFT_BY_ID[type_id].template), **changes}
    return Draft(type_id, json.dumps(value, ensure_ascii=False, indent=2), names=tuple(names))


# ---------------------------------------------------------------- a condition that moves through stages

def _progression(mod_id, values, rows, known, found):
    sort, ending = values["sort"], values["ending"]
    ids = [f"{mod_id}_stage{i}" for i in range(1, len(rows) + 1)]
    drafts, made = [], []
    relief = bool(values["relief_type"] or values["relief_item"])
    if relief and not _DATA_ID.fullmatch(values["relief_type"]):
        found.add("error", "relief_item")
    for i, row in enumerate(rows):
        last = i == len(rows) - 1
        buffs = []
        for n, (stat, amount) in enumerate(((row["stat"], row["amount"]), (row["stat2"], row["amount2"])), 1):
            if stat != "none" and not amount:
                found.add("warning", "zero_amount", f"{i + 1}")
            new, texts = _buffs(f"{ids[i]}_b{n}", stat, amount)
            buffs += new
            drafts += texts
        value = {"id": ids[i], "buffs": buffs, "random_chance": 1.0 if values["natural"] and i == 0 else 0.0}
        if not last or ending != "stay":
            if not 1 <= row["days_min"] <= row["days_max"]:
                found.add("error", "days", f"{i + 1}")
            value.update(evolution_duration_min=row["days_min"], evolution_duration_max=row["days_max"])
            if last and ending == "death":
                value["evolution_causes_death"] = True
            else:
                value["evolution_class_id"] = ids[0] if last else ids[i + 1]
        if relief and i:
            # The Crimson Curse goes back to an earlier stage the same way after drinking The Blood.
            value["use_item_changes"] = [{"item_type": values["relief_type"], "item_id": values["relief_item"], "change_quirk_class_id": ids[0]}]
        drafts.append(_draft(sort, {**value, **({"is_positive": False} if sort == "quirk" else {})}, _names(row)))
        made.append({"type": sort, "id": ids[i], "name": row["name"] or ids[i]})
    if values["infect"] and sort == "disease":
        chance = values["infect_chance"]
        if not 0 < chance <= 100:
            found.add("error", "chance", chance)
        name = f"{mod_id} infect"
        drafts.append(Draft("effect", f'effect: .name "{name}" .target "target" .curio_result_type "negative" .chance {chance:g}% '
                                      f'.disease "{ids[0]}" .on_hit true .on_miss false'))
        made.append({"type": "effect", "id": name, "name": name})
        found.add("info", "infect_use", name)
    elif values["infect"]:
        found.add("warning", "infect_quirk")
    elif not values["natural"]:
        found.add("warning", "no_way_in")
    if ending == "death":
        found.add("warning", "kills")
    found.add("info", "stage_time")
    found.add("info", "stage_again")
    return drafts, made


# ---------------------------------------------------------------- bonuses that depend on the situation

def _conditional(mod_id, values, rows, known, found):
    buffs, drafts, carrier = [], [], values["carrier"]
    for i, row in enumerate(rows, 1):
        wants, text, number = CONDITIONS[row["condition"]], row["value"], 0
        if wants in ("number", "percent"):
            try:
                number = float(text.removesuffix("%"))
                if not 0 <= number <= (100 if wants == "percent" else 1000):
                    raise ValueError
            except ValueError:
                found.add("error", "condition_number", f"{i}")
                number = 0
            number, text = (round(number / 100, 6) if wants == "percent" else number), ""
        elif wants == "id":
            if not _DATA_ID.fullmatch(text):
                found.add("error", "condition_id", f"{i}")
            elif row["condition"] == "has_quirk" and known.get("quirk") and text not in known["quirk"]:
                found.add("warning", "condition_unknown", text)
        elif text:
            found.add("warning", "condition_unused", f"{i}")
            text = ""
        if row["stat"] == "none" or not row["amount"]:
            found.add("error", "no_effect", f"{i}")
        new, made = _buffs(f"{mod_id}_c{i}", row["stat"], row["amount"], row["condition"], row["unless"], number, text)
        buffs += new
        drafts += made
    name = values["name"] or mod_id
    if carrier == "effect":
        ident = f"{mod_id} state"
        if not 1 <= values["duration"] <= 100:
            found.add("error", "duration", values["duration"])
        drafts.append(Draft("effect", f'effect: .name "{ident}" .target "performer" .curio_result_type "positive" .chance 100% .buff_ids '
                                      + " ".join(f'"{b}"' for b in buffs) + f' .duration {values["duration"]} .on_hit true .on_miss true'))
        found.add("info", "effect_use", ident)
        return drafts, [{"type": "effect", "id": ident, "name": name}]
    kind = {"quirk_good": "quirk", "quirk_bad": "quirk"}.get(carrier, carrier)
    ident = f"{mod_id}_{kind}"
    drafts.append(_draft(kind, {"id": ident, "buffs": buffs, **({"is_positive": carrier == "quirk_good"} if kind == "quirk" else {})}, _names(values)))
    return drafts, [{"type": kind, "id": ident, "name": name}]


# ---------------------------------------------------------------- special combat actions, from effects that exist

def _combat(mod_id, rows, known, samples, found):
    drafts, made = [], []
    for i, row in enumerate(rows, 1):
        text = samples.get(row["sample"])
        if text is None:
            found.add("error", "no_sample", f"{i}")
            continue
        name, node = f"{mod_id} combat {i}", parse_darkest(text)[0][0]
        fields = {f.name: [v.raw for v in f.values] for f in node.fields}
        fields["name"] = [f'"{name}"']
        if row["percent"] != "":
            if not 0 < row["percent"] <= 1000:
                found.add("error", "chance", f"{i}")
            fields["chance"] = [f"{row['percent']}%"]
        if row["duration"] != "":
            if "duration" not in fields:
                found.add("error", "no_field", f"{i}: duration")
            fields["duration"] = [str(row["duration"])]
        kinds = [(k, SPECIAL_EFFECTS[k]) for k in fields if SPECIAL_EFFECTS.get(k)]
        if row["swap"]:
            if not _DATA_ID.fullmatch(row["swap"]):
                found.add("error", "swap_id", f"{i}")
            elif not kinds:
                found.add("warning", "swap_unused", f"{i}")
            else:
                key, kind = kinds[0]
                if len(fields[key]) > 1:
                    found.add("error", "swap_many", f"{i}")
                quote = '"' if fields[key] and fields[key][0].startswith('"') else ""
                fields[key] = [f"{quote}{row['swap']}{quote}"]
                if kind == "monster" and known.get("monster") and row["swap"] not in known["monster"]:
                    found.add("warning", "condition_unknown", row["swap"])
        if any(kind == "mode" for _, kind in kinds):
            found.add("warning", "mode_needed", f"{i}")
        if any(k == "summon_monsters" for k, _ in kinds):
            found.add("info", "summon_unchecked")
        if row["skill_buff"] != "none":
            if not row["amount"]:
                found.add("error", "no_effect", f"{i}")
            ids, buffs = _buffs(f"{mod_id}_combat{i}", row["skill_buff"], row["amount"])
            drafts += buffs
            fields["buff_ids"] = [*fields.get("buff_ids", ()), *(f'"{b}"' for b in ids)]
            if "duration" not in fields:
                found.add("warning", "buff_duration", f"{i}")
        drafts.append(Draft("effect", "effect: " + " ".join(" ".join(("." + k, *v)) for k, v in fields.items())))
        made.append({"type": "effect", "id": name, "name": name})
    if made and not all(row["skill"] for row in rows):
        found.add("info", "effect_order", ".effect " + " ".join(f'"{m["id"]}"' for m in made))
    return drafts, made


def _into_skills(mod_id, rows, samples, found):
    """Changed copies of the hero files whose skills were chosen: every level of the skill gets the new effect after its own."""
    heroes = {}
    for i, row in enumerate(rows, 1):
        if not row["skill"]:
            continue
        hero, _, skill = row["skill"].partition("/")
        if hero not in heroes and hero in samples:
            heroes[hero] = HeroFile(samples[hero])
            found.add("warning", "mode_whole_file", samples[hero]["path"])
        levels = heroes[hero].levels(skill) if hero in heroes else ()
        if not levels:
            found.add("error", "mode_skill", f"{i}")
        for line in levels:
            HeroFile.put(line, "effect", *HeroFile.get(line, "effect"), f'"{mod_id} combat {i}"')
        if levels:
            found.add("info", "effect_added", f"{i}: {skill}")
    return [h.file() for h in heroes.values()]


# ---------------------------------------------------------------- quests that open one after another

def _quests(mod_id, title, values, rows, samples, found, place=None, more=()):
    """``place``: values laid over each quest, and ``more``: files that go with them, when the quests get a map of their own."""
    out, entries, made, before = [], [], [], values["after"]
    if before and not _DATA_ID.fullmatch(before):
        found.add("error", "condition_id", "after")
    elif before and samples and before not in samples:
        found.add("warning", "condition_unknown", before)
    for i, row in enumerate(rows, 1):
        sample = samples.get(row["sample"])
        if sample is None:
            found.add("error", "no_sample", f"{i}")
            continue
        quest, ident = json.loads(sample["text"]), f"{mod_id}_quest{i}"
        if ident in samples:
            found.add("error", "id_taken", ident)
        if not row["name"]:
            found.add("error", "quest_name", f"{i}")
        quest.update(id=ident, plot_quest_dependency=before)
        quest.pop("post_raid_video", None)             # the game's ending film belongs to its own last quest
        if quest.get("has_achievement"):
            quest["has_achievement"] = False
        if quest.get("is_progression"):
            found.add("warning", "quest_progression", f"{i}: {row['sample']}")
        inner = quest.get("quest") if isinstance(quest.get("quest"), dict) else {}
        inner.update(place or {})
        reward = inner.get("completion_reward") if isinstance(inner.get("completion_reward"), dict) else {}
        items = (reward.get("items_definition") or {}).get("items") or {}
        gold = next((x for x in (items.values() if isinstance(items, dict) else items) if isinstance(x, dict) and x.get("type") == "gold"), {})
        for key, holder, name in (("difficulty", inner, "difficulty"), ("resolve_xp", reward, "resolve_xp"), ("gold", gold, "amount")):
            if row[key] == "":
                continue
            if name not in holder:
                found.add("error", "no_field", f"{i}: {key}")
            elif row[key] < 0 or row[key] != int(row[key]):
                found.add("error", "bad_value", f"{i}. {key}: {row[key]}")
            else:
                holder[name] = int(row[key])
        texts, names = 0, {(language, old) for language, key, old in sample["texts"] if "quest_name" in key}
        for language, key, old in sample["texts"]:
            word = row["name"] if re.search("name|title", key) or (language, old) in names else row["text"] if "desc" in key else ""
            if language == "english" and word == row["name"]:
                word = row["name_en"] or word
            texts += word == row["name"] and bool(word)
            entries.append((language, key.replace(row["sample"], ident), word or old))
        if not texts:
            found.add("warning", "quest_text", f"{i}")
        out.append(quest)
        made.append({"type": "quest", "id": ident, "name": row["name"]})
        before = ident
    if not out:
        return _result(found)
    if place is None:
        found.add("info", "quest_map")
    found.add("info", "quest_log")
    found.add("info", "quest_chain")
    files = [{"path": "project.xml", "content": ct._project(title)},
             {"path": f"campaign/quest/{mod_id}.quest.plot_quests.json", "content": json.dumps({"plot_quests": out}, ensure_ascii=False, indent=2) + "\n"}, *more]
    if entries:
        files.append(_table(mod_id, entries, found))
    return _result(found, files, (), made)


# ---------------------------------------------------------------- a map of its own with the quest that uses it

def _map(mod_id, title, values, rows, known, samples, found):
    name, fights, spots = f"{mod_id}_map", {}, {}

    def fight(text, where):
        """The ``named:`` encounter of one battle; the same party is written once."""
        party = tuple(text.replace(",", " ").split())
        if not 1 <= len(party) <= MAX_SLOTS or not all(_DATA_ID.fullmatch(m) for m in party):
            found.add("error", "map_monsters", where)
            return ""
        for monster in party:
            if known.get("monster") and monster not in known["monster"]:
                found.add("warning", "condition_unknown", f"{where}: {monster}")
        return fights.setdefault(party, f"{mod_id}_map_{len(fights) + 1}")

    def curio(text, where):
        if not _DATA_ID.fullmatch(text):
            found.add("error", "map_curio", where)
            return ""
        if known.get("curio") and text not in known["curio"]:
            found.add("warning", "condition_unknown", f"{where}: {text}")
        return text

    rooms = []
    for i, row in enumerate(rows, 1):
        spot = row["x"], row["y"]
        if not all(1 <= n <= MAP_SIZE for n in spot):
            found.add("error", "map_place", f"{i}")
        elif spot in spots:
            found.add("error", "map_same_place", f"{spots[spot]}, {i}")
        spots.setdefault(spot, i)
        room = {**row, "fight": fight(row["monsters"], f"{i}") if "battle" in row["room"] else "",
                "curio": curio(row["curio"], f"{i}") if "curio" in row["room"] or "treasure" in row["room"] else ""}
        for way in ("right", "up"):
            room[way + "_fight"] = fight(values["hall_monsters"], "hall_monsters") if row[way] == "battle" else ""
            room[way + "_curio"] = curio(values["hall_curio"], "hall_curio") if row[way] == "curio" else ""
        rooms.append(room)
    joined = {(a, way) for a, _, way, _ in map_file.links(rooms)}
    for i, room in enumerate(rooms):
        for way in ("right", "up"):
            if room[way] != "none" and (i, way) not in joined:
                found.add("error", "map_no_neighbour", f"{i + 1}")
    if not 1 <= values["start"] <= len(rooms):
        found.add("error", "map_start", values["start"])
    else:
        lost = map_file.unreachable(rooms, values["start"] - 1)
        if lost:
            found.add("error", "map_unreachable", ", ".join(str(i + 1) for i in lost))
        if rooms[values["start"] - 1]["room"] != "empty":
            found.add("warning", "map_start_full", values["start"])
    if not 4 <= values["hall"] <= 12:
        found.add("error", "map_hall", "4~12")
    if not 1 <= values["difficulty"] <= 6:
        found.add("error", "map_difficulty", "1~6")
    dungeon = values["dungeon"]
    if not _DATA_ID.fullmatch(dungeon):
        found.add("error", "condition_id", "dungeon")
    elif known.get("dungeon") and dungeon not in known["dungeon"]:
        found.add("warning", "condition_unknown", dungeon)
    sample = samples.get(values["sample"])
    goals = (json.loads(sample["text"]).get("quest") or {}).get("goal_ids") if sample else None
    if goals not in (None, ["explore_all_rooms"]):
        found.add("warning", "map_goal", ", ".join(map(str, goals)))
    more = []
    if not any(f["level"] == "error" for f in found):
        start = values["start"] - 1
        more.append({"path": f"maps/{name}.dm", "content": map_file.drawing(rooms, start),
                     "data": b64encode(map_file.build(rooms, start, values["hall"])).decode("ascii")})
        if fights:
            more.append({"path": f"dungeons/{dungeon}/{mod_id}.{dungeon}.{values['difficulty']}.mash.darkest",
                         "content": "".join(f"named: .name {n} .chance 1 .types {' '.join(party)}\n" for party, n in fights.items())})
        found.add("info", "map_made", f"{len(rooms)}")
        if any("trap" in (r["right"], r["up"]) or "obstacle" in (r["right"], r["up"]) for r in rooms):
            found.add("info", "map_trap")
    return _quests(mod_id, title, values, [values], samples, found, {"map_name": name, "dungeon": dungeon}, more)


# ---------------------------------------------------------------- a second form for a hero

def _modes(mod_id, title, values, rows, known, samples, found):
    """A changed copy of one hero file. A hero without modes gets two, and one skill becomes the switch, with the fields the
    Abomination uses; a hero that has them keeps its own modes and switch, and only gets what the form asks for."""
    hero, sample = values["hero"], (samples.get("hero") or {}).get(values["hero"])
    if sample is None:
        found.add("error", "mode_hero")
        return _result(found)
    file = HeroFile(sample)
    lines, combat, skills, get, put, ident = file.lines, file.combat, file.skills, file.get, file.put, file.ident
    modes = [x for x in lines if x[0] == "mode"]
    has_form = len(modes) > 1

    def skill_of(ref, where):
        name = ref.removeprefix(hero + "/")
        if name in skills:
            return name
        found.add("error", "mode_skill", where)
        return ""

    if has_form:
        usual = next((m for m in modes if get(m, "is_raid_default") == ["true"]), modes[0])
        form = next(m for m in modes if m is not usual)
        base_id, form_id = ident(usual), ident(form)
        turns = [x for x in combat if get(x, base_id + "_effects")]
        found.add("info", "mode_has", f"{base_id}, {form_id}")
        if values["switch"]:
            found.add("warning", "mode_switch_kept")
        if not turns:
            found.add("error", "mode_no_switch")
    else:
        base_id, form_id = ident(modes[0]) if modes else f"{mod_id}_base", f"{mod_id}_form"
        switch = skill_of(values["switch"], "switch")
        turns = [x for x in combat if ident(x) == switch]
        if not values["name"]:
            found.add("error", "mode_name")
        for line in turns:
            line[1] = [["id", get(line, "id")], ["level", get(line, "level")], ["type", ['"ranged"']], ["atk", ["0%"]], ["dmg", ["0%"]], ["crit", ["0%"]],
                       ["launch", ["4321"]], ["target", []], ["is_crit_valid", ["True"]], ["valid_modes", [base_id, form_id]],
                       [base_id + "_effects", [f"{mod_id}_to_form"]], [form_id + "_effects", [f"{mod_id}_to_base"]],
                       ["is_continue_turn", ["true"]], ["per_turn_limit", ["1"]], ["per_battle_limit", ["2"]], ["is_stall_invalidating", ["false"]], ["refresh_after_each_wave", ["true"]]]
        form = ["mode", [["id", [form_id]], ["battle_complete_combat_skill_id", [switch]]]]
        lines += [*([] if modes else [["mode", [["id", [base_id]], ["is_raid_default", ["true"]]]]]), form]
        for line in lines:
            if line[0] in ("combat_skill", "combat_move_skill"):
                put(line, "valid_modes", base_id, form_id)
            elif line[0] == "skill_selection":
                # With a choice of four, the switch could be left at home.
                put(line, "can_select_combat_skills", "false")
                put(line, "number_of_selected_combat_skills_max", str(len(skills)))
            elif line[0] == "generation":
                put(line, "number_of_random_combat_skills", str(len(skills)))
        found.add("info", "mode_all_skills", len(skills))
        found.add("warning", "mode_look", ", ".join(f"{a}_{m}" for m in (base_id, form_id) for a in ("combat", "defend", "death")))
    if values["limit"] != "":
        if values["limit"] < 1:
            found.add("error", "mode_limit")
        for line in turns:
            put(line, "per_battle_limit", str(values["limit"]))
    if values["stress"] != "":
        put(form, "stress_damage_per_turn", str(values["stress"]))

    seen, switches = set(), {ident(x) for x in turns}
    for i, row in enumerate(rows, 1):
        name = skill_of(row["skill"], f"{i}") if row["skill"] else ""
        if not name:
            continue
        if name in seen or name in switches:
            found.add("error", "mode_skill_twice" if name in seen else "mode_switch_row", f"{i}")
        seen.add(name)
        for line in combat:
            if ident(line) == name:
                put(line, "valid_modes", *{"base": (base_id,), "form": (form_id,), "both": (base_id, form_id)}[row["form"]])
    if not seen:
        found.add("warning", "mode_same_skills")
    for mode in (base_id, form_id):
        if not any(mode in get(x, "valid_modes") for x in combat if ident(x) not in switches):
            found.add("error", "mode_no_skill", mode)

    drafts = [] if has_form else [Draft("effect", f'effect: .name "{mod_id}_to_{name}" .target "performer" .set_mode {mode} .chance 100% .on_hit true .on_miss false .queue false')
                                  for name, mode in (("form", form_id), ("base", base_id))]
    if values["stat"] != "none":
        if not values["amount"]:
            found.add("error", "no_effect", "stat")
        if not 1 <= values["duration"] <= 100:
            found.add("error", "duration", values["duration"])
        ids, buffs = _buffs(f"{mod_id}_form_buff", values["stat"], values["amount"], "in_mode", text=form_id)
        drafts += [*buffs, Draft("effect", f'effect: .name "{mod_id}_form_bonus" .target "performer" .chance 100% .buff_ids ' + " ".join(f'"{b}"' for b in ids)
                                 + f' .duration {values["duration"]} .on_hit true .on_miss false .queue false')]
        for line in turns:
            put(line, base_id + "_effects", *get(line, base_id + "_effects"), f"{mod_id}_form_bonus")
    entries, english = [], values["name_en"] or values["name"]
    if values["name"]:
        entries += [("koreana", f"str_skill_mode_info_{form_id}", values["name"] + ":"), ("english", f"str_skill_mode_info_{form_id}", english + ":")]
    if not has_form:
        key = f"combat_skill_name_{hero}_{'/'.join(switches)}"
        entries += [("koreana", f"str_skill_mode_info_{base_id}", "원래 모습:"), ("english", f"str_skill_mode_info_{base_id}", "Usual form:"),
                    ("koreana", key, "변신: " + values["name"]), ("english", key, "Transform: " + english)]
    found.add("warning", "mode_whole_file", sample["path"])
    files, resources = _codex_files(mod_id, title, drafts, known, found) if drafts else ([{"path": "project.xml", "content": ct._project(title)}], [])
    files.append(file.file())
    if entries:
        files.append(_table(mod_id, entries, found))
    return _result(found, files, resources, [{"type": "hero", "id": hero, "name": values["name"] or sample["name"] or hero}])


# ---------------------------------------------------------------- town events by week, with money in and out

def _events(mod_id, title, rows, known, found):
    events, entries, resources, made, money = [], [], [], [], {}
    for i, row in enumerate(rows, 1):
        action, target, amount = row["action"], row["target"], row["amount"]
        wants = ACTIONS[action]
        if wants and not _DATA_ID.fullmatch(target):
            found.add("error", "target_missing", f"{i}")
        elif target and not wants:
            found.add("warning", "target_unused", f"{i}")
            target = ""
        if action in ("bonus_currency", "event_cost"):
            if amount <= 0:
                found.add("error", "amount", f"{i}")
            low, high = money.get(target, (0, 0))
            money[target] = (low, high + amount) if action == "bonus_currency" else (low + amount, high)
        step = {"type": action, "string_data": target, "number_data": float(amount)}
        if not row["name"] and events:       # a row without a name adds to the event above it
            events[-1]["data"].append(step)
            continue
        if not row["name"]:
            found.add("error", "event_name", f"{i}")
            continue
        if not 0 < row["chance"] <= 1000:
            found.add("error", "event_chance", f"{i}")
        ident = f"{mod_id}_event{len(events) + 1}"
        if events and row["week"] < events[-1]["requirements"]["minimum_week"]:
            found.add("warning", "week_order", f"{i}")
        events.append({"id": ident, "base_chance": float(row["chance"]), "per_not_rolled_additional_chance": 0.0, "cooldown": row["cooldown"],
            "is_unique": row["once"], "requirements": {"minimum_week": row["week"], "dead_heroes": 0, "hero_level_counts": [],
                "upgrades_purchased": [], "trinket_storage_count": 0},
            "town_ambience_paramater_ids": [], "tone": row["tone"], "sprite": "", "sprite_attachment": "", "data": [step]})
        for language, name, text in _names(row):
            entries += [(language, f"{key}_{ident}", words) for key, words in (("town_event_title", name), ("town_event_description", text)) if words]
        resources.append(f"campaign/town/town_event/town_event.image_{ident}.png")
        made.append({"type": "event", "id": ident, "name": row["name"]})
    taken = {i.casefold() for i in known.get("town_event", ())}
    for event in events:
        if event["id"].casefold() in taken:
            found.add("error", "id_taken", event["id"])
        for kind, name in sorted(event_references(event)):
            if known.get(kind) and name not in known[kind]:
                found.add("error", "unknown_id", name)
    if not events:
        return _result(found)
    if len(events) > 1:
        found.add("info", "events_by_week")
    for target, (cost, gain) in money.items():
        found.add("info", "money", f"{target}: +{gain:g} / -{cost:g}")
    if any(row["action"] in ("free_activity", "activity_lock") for row in rows):
        found.add("info", "activity_unchecked")
    for path in resources:
        found.add("warning", "event_image", path)
    files = [{"path": "project.xml", "content": ct._project(title)},
             {"path": f"campaign/town_events/{mod_id}.town_events.events.json", "content": json.dumps({"events": events}, ensure_ascii=False, indent=2) + "\n"},
             _table(mod_id, entries, found)]
    return _result(found, files, resources, made)


def pieces_for(built, output):
    """Plan pieces for what a recipe made, all linked to the same saved mod."""
    return [{"key": uuid4().hex[:8], "type": m["type"], "name": m["name"], "data_id": m["id"], "note": "", "intent": "new", "progress": "made",
             "support": "verify", "output": dict(output), "reviewed": ""} for m in built["made"]]
