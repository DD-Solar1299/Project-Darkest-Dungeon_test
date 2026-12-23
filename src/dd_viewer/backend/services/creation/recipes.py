"""System recipes: one filled-in form -> the files of one connected system.

Every file is additive (own name + fixed suffix), so nothing of the game or another mod is
replaced. Only fields seen in the original game and official DLC files are written. How the parts
act together in the game has not been run, and every result says so.
"""
import json
import re
from uuid import uuid4

from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table
from dd_viewer.backend.services.hamlet.mod_maker import references as event_references
from dd_viewer.backend.services.modding import codex_template as ct
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, Draft
from dd_viewer.backend.parser.formats import parse_darkest
from dd_viewer.shared.models.creation import ACTIONS, CONDITIONS, PLAIN_STATS, RECIPE_BY_ID, SPECIAL_EFFECTS, STATS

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

    {"ok", "files": [{path, content}], "resources": [paths], "findings", "made": [{type, id, name}]}. Writes nothing."""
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
    if recipe_id == "combat":
        drafts, made = _combat(mod_id, rows, known, (samples or {}).get("effect") or {}, found)
    else:
        drafts, made = (_progression if recipe_id == "progression" else _conditional)(mod_id, values, rows, known, found)
    if not drafts:
        return _result(found)
    # Every ID group is present, empty when nothing was read: the maker then reports it as unchecked.
    groups = {**dict.fromkeys(ct._KIND_WORDS, frozenset()), **known}
    planned = ct.plan(tuple(drafts), mod_id=mod_id, title=title, known=tuple(groups.items()))
    # The codex maker words its own findings; its note on .loc2 is about writing a folder, not a saved copy.
    found.extend({"level": f.level, "code": "", "detail": f.message + (f" ({f.path})" if f.path else "")}
                 for f in planned.findings if f.code not in ("loc_build", "not_game_tested"))
    files = [{"path": f.path, "content": f.content} for f in planned.files if f.content is not None]
    return _result(found, files, [f.path for f in planned.files if f.content is None], made)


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
    if made:
        found.add("info", "effect_order", ".effect " + " ".join(f'"{m["id"]}"' for m in made))
    return drafts, made


# ---------------------------------------------------------------- quests that open one after another

def _quests(mod_id, title, values, rows, samples, found):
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
    found.add("info", "quest_map")
    found.add("info", "quest_log")
    found.add("info", "quest_chain")
    files = [{"path": "project.xml", "content": ct._project(title)},
             {"path": f"campaign/quest/{mod_id}.quest.plot_quests.json", "content": json.dumps({"plot_quests": out}, ensure_ascii=False, indent=2) + "\n"}]
    if entries:
        path, table = f"localization/{mod_id}.string_table.xml", ct._names_xml(entries)
        try:
            compile_string_table(path, table.encode())
        except Loc2Error as error:
            found.add("error", "bad_text", error)
        files.append({"path": path, "content": table})
    return _result(found, files, (), made)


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
    table_path, table = f"localization/{mod_id}.string_table.xml", ct._names_xml(entries)
    try:
        compile_string_table(table_path, table.encode())
    except Loc2Error as error:
        found.add("error", "bad_text", error)
    files = [{"path": "project.xml", "content": ct._project(title)},
             {"path": f"campaign/town_events/{mod_id}.town_events.events.json", "content": json.dumps({"events": events}, ensure_ascii=False, indent=2) + "\n"},
             {"path": table_path, "content": table}]
    return _result(found, files, resources, made)


def pieces_for(built, output):
    """Plan pieces for what a recipe made, all linked to the same saved mod."""
    return [{"key": uuid4().hex[:8], "type": m["type"], "name": m["name"], "data_id": m["id"], "note": "", "intent": "new", "progress": "made",
             "support": "verify", "output": dict(output), "reviewed": ""} for m in built["made"]]
