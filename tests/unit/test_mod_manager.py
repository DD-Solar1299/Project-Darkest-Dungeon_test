"""Mod manager checks, plan and imports (REQ-MOD-001 MOD-001~005, SDD-V2-MM-001). Synthetic mods only."""
import json
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from dd_viewer.backend.discovery.mod_files import ModFileReader
from dd_viewer.backend.services.modding.mod_check import COMMANDS, ModCheckService, patch_targets, project_fields
from dd_viewer.backend.services.modding.mod_plan import LOG_PATTERNS, ModPlanService
from dd_viewer.backend.settings.mod_plan_storage import FILE_NAME, FileModPlanStorage
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_manager import MAX_PLACES, ModInfo, ModPlans, ModProfile, SaveModOrder
from dd_viewer.shared.models.mod_rules import RULE_BY_ID, RULES
from tests.unit.test_catalog import put, scope


def project(title, description="", tags=""):
    return (f'<?xml version="1.0" encoding="utf-8"?><project><Title>{title}</Title><Language>english</Language>'
            f'<ItemDescription>{description}</ItemDescription><PublishedFileId>123</PublishedFileId>'
            f'<VersionMajor>1</VersionMajor><VersionMinor>4</VersionMinor><Tags>{tags}</Tags></project>').encode()


def j(value):
    return json.dumps(value).encode()


QUIRKS = "shared/quirk/quirk_library.json"
EVENTS = "campaign/town_events/base.town_events.events.json"
GUARANTEES = "campaign/town_events/town_events.quest_type_event_guarantees.json"
BASE = {
    QUIRKS: j({"quirks": [{"id": "tough", "incompatible_quirks": ["frail"]}, {"id": "frail", "incompatible_quirks": ["tough"]}]}),
    EVENTS: j({"events": [{"id": "fair"}]}),
    "heroes/crusader/crusader.info.darkest": b"stats: .hp 33\n",
    "shared/rules.json": j({"a": 1}),
    "effects/base.effects.darkest": b'effect: .name "Stun 1" .target "target" .stun 1 .on_hit true .on_miss false\n',
    "trinkets/base.rarities.trinkets.json": j({"rarities": [{"id": "common", "award_category": "universal"}]}),
    "colours/base.colours.darkest": b'colour: .id "burn" .rgba 1 2 3 4\ncolour: .id "bleed" .rgba 1 2 3 4\n',
}


@pytest.fixture
def world(tmp_path):
    """build({name: files}, base=BASE) -> check(order, ...) over real folders."""
    def build(mods, base=BASE):
        scopes = {}
        for name, files in {**({"": base} if base is not None else {}), **mods}.items():
            scopes[name] = scope(tmp_path / (name or "game"), SourceType.LOCAL_MOD if name else SourceType.BASE_GAME)
            for path, raw in files.items():
                put(scopes[name].root, path, raw)
        service = ModCheckService(ModFileReader())
        ids = {name: s.ref.source_id for name, s in scopes.items()}

        def check(*order):
            result = service.check(tuple(scopes[n] for n in order), base=scopes.get(""))
            assert result.status is ResultStatus.OK
            found = {}
            back = {v: k for k, v in ids.items()}
            for f in result.data.findings:
                assert f.count >= len(f.places) > 0
                found.setdefault(f.rule_id, []).append((back[f.mod_id], tuple(back[o] for o in f.others), f.places))
            check.report = result.data
            return found
        check.ids, check.service, check.scopes = ids, service, scopes
        return check
    return build


def test_rule_table_is_complete_and_bilingual():
    assert set(COMMANDS) == {"mods.list", "mods.check"}
    for rule in RULES:
        assert rule.severity in (0, 1, 2, 3)
        assert len(rule.ko) == len(rule.en) == 3 and all(rule.ko) and all(rule.en)
        assert rule.text("koreana") is rule.ko and rule.text("english") is rule.en
    # Log comparison of 2026-12-22: static matches were not in the game log.
    assert RULE_BY_ID["E03"].severity == 1 and not RULE_BY_ID["E03"].confirmed
    assert {rule for rule, _ in LOG_PATTERNS} <= set(RULE_BY_ID)


def test_project_fields_and_patch_targets():
    fields = project_fields(project("My Mod", tags="<Tags>new class</Tags><Tags>skins</Tags>"))
    assert fields["Title"] == "My Mod" and fields["Tags"] == ("new class", "skins") and fields["VersionMinor"] == "4"
    assert project_fields(b"<project><Title>x") == {} and project_fields(b"<!DOCTYPE a><project/>") == {}
    assert patch_targets(fields) is None
    made = project_fields(project("Merge Patch - A", "Generated. Place it ABOVE: LLE, Farm+."))
    assert patch_targets(made) == ("LLE", "Farm+")
    assert patch_targets(project_fields(project("내 패치", "Merge patch made with DD Viewer. Place it ABOVE: LLE, 같은 이름 (2)."))) == ("LLE", "같은 이름 (2)")


def test_same_path_conflicts_follow_order(world):
    check = world({
        "A": {"project.xml": project("A"), QUIRKS: j({"quirks": [{"id": "tough"}]}), "heroes/crusader/crusader.info.darkest": b"stats: .hp 40\n",
              "heroes/nun/nun.info.darkest": b"stats: .hp 1\n", "panels/x.png": b"a", "loot/l.json": j({"v": 1}), "dungeons/crypts/crypts.1.mash.darkest": b"hall: .chance 1 .types a\n",
              "scripts/raid_settings.json": j({"k": 1}), "shared/same.json": j([1])},
        "B": {"project.xml": project("B"), QUIRKS: j({"quirks": [{"id": "frail"}]}), "heroes/crusader/crusader.info.darkest": b"stats: .hp 50\n",
              "heroes/nun/nun.info.darkest": b"stats: .hp 2\n", "Panels/X.png": b"b", "loot/l.json": j({"v": 2}), "dungeons/crypts/crypts.1.mash.darkest": b"hall: .chance 2 .types a\n",
              "scripts/raid_settings.json": j({"k": 2}), "shared/same.json": j([1])}})
    for top, low in (("A", "B"), ("B", "A")):
        found = check(top, low)
        for rule in ("C01", "C02", "C03", "C04", "C07", "C08", "C09", "T25"):
            assert [(m, o) for m, o, _ in found[rule]] == [(top, (low,))], rule
        assert found["C07"][0][2][0][0] == "heroes/nun/nun.info.darkest"
        assert check.report.order == (check.ids[top], check.ids[low])
    severities = [RULE_BY_ID[f.rule_id].severity for f in check.report.findings]
    assert severities == sorted(severities, reverse=True)
    assert "C01" not in check("A")                      # a single mod has nobody to clash with


def test_original_copy_and_shared_list_warnings(world):
    check = world({
        "Copy": {"project.xml": project("Copy"), "shared/rules.json": BASE["shared/rules.json"]},
        "Change": {"project.xml": project("Change"), "shared/rules.json": j({"a": 2}),
                   "colours/base.colours.darkest": b'colour: .id "bleed" .rgba 9 9 9 9\n'}})
    found = check("Copy", "Change")
    assert [(m, o) for m, o, _ in found["C06"]] == [("Copy", ("Change",))] and "C01" not in found
    assert found["T02"][0][0] == "Copy"
    assert found["T07"][0][0] == "Change" and found["T07C"][0][0] == "Change"
    assert found["P03"][0][2] == (("colours/base.colours.darkest", "colour burn"),)
    assert "C06" not in check("Change", "Copy")


def test_structure_and_syntax(world):
    same = {f"loot/{n}.json": j({"n": n}) for n in range(6)}
    check = world({
        "Deep": {"project.xml": project("Deep"), "Inner/heroes/x/x.info.darkest": b"stats: .hp 1\n"},
        "Odd": {"dlc/1_x/loot/a.json": j(1), "ext/helper.dll": b"MZ", "shared/trait/m.trait_library.override.json": j({}),
                "effects/m.effects.darkest": b'effect: .name "A".target "target" .on_hit true\n', "loot/bad.json": b"{ nope",
                "loot/comma.json": b'{"a": [1, 2,],}', "effects/j.buffs.darkest": b'{"buffs": []}',
                "localization/m.string_table.xml": b"<root><language id='english'></root>"},
        "V1": {"project.xml": project("V1"), **same}, "V2": {"project.xml": project("V2"), **same}})
    found = check("Deep", "Odd", "V1", "V2")
    assert found["L01"][0][0] == "Deep" and found["L01"][0][2][0][0].casefold() == "inner/"
    assert [m for m, _, _ in found["L02"]] == ["Odd"]
    assert {r: found[r][0][0] for r in ("L03", "L04", "L06")} == {"L03": "Odd", "L04": "Odd", "L06": "Odd"}
    assert {p for p, _ in found["L07"][0][2]} == {"loot/bad.json", "effects/j.buffs.darkest", "localization/m.string_table.xml"}
    assert [(m, o) for m, o, _ in found["L05"]] == [("V1", ("V2",))]


def test_same_id_in_other_files(world):
    a = j({"buffs": [{"id": "x", "amount": 1}, {"id": "y", "amount": 1}]})
    b = j({"buffs": [{"id": "x", "amount": 2}, {"id": "y", "amount": 1}]})
    check = world({
        "A": {"project.xml": project("A"), "shared/buffs/a.buffs.json": a, "effects/a.effects.darkest": b'effect: .name "Stun 1" .target "target" .stun 5 .on_hit true\n'},
        "B": {"project.xml": project("B"), "shared/buffs/b.buffs.json": b}})
    found = check("B", "A")
    assert found["C05"] == [("B", ("A",), (("shared/buffs/b.buffs.json", "buff x"),))]
    assert found["T06"] == [("A", (), (("effects/a.effects.darkest", "effect Stun 1"),))]
    assert found.keys().isdisjoint({"C01", "C04"})


def test_overridden_file_records_do_not_count(world):
    # B's file is replaced by A's file of the same path, so its records are never loaded.
    path = "shared/buffs/m.buffs.json"
    check = world({"A": {"project.xml": project("A"), path: j({"buffs": [{"id": "z", "amount": 0}]})},
                   "B": {"project.xml": project("B"), path: j({"buffs": [{"id": "x", "amount": 1}]})},
                   "C": {"project.xml": project("C"), "shared/buffs/c.buffs.json": j({"buffs": [{"id": "x", "amount": 2}]})}})
    assert "C05" not in check("A", "B", "C")
    assert "C05" in check("C", "B")


def test_references_and_effects(world):
    check = world({
        "Uses": {"project.xml": project("Uses"), GUARANTEES: j({"quest_type_event_guarantees": [{"event_id": "fair"}, {"event_id": "ll_event"}]}),
                 "shared/quirk/u.quirk_library.json": j({"quirks": [{"id": "odd", "incompatible_quirks": ["ghost", "tough"]}]}),
                 "trinkets/u.sets.trinkets.json": j({"sets": [{"id": "pair"}]}),
                 "trinkets/u.entries.trinkets.json": j({"entries": [{"id": "one", "set_id": "pair"}]}),
                 "trinkets/u.rarities.trinkets.json": j({"rarities": [{"id": "common", "award_category": "dd"}, {"id": "own"}]}),
                 "campaign/quest/number.quest.generation.json": j({"generation": {"number": {"number_of_quests_per_town_visit_table": [1, 2]}}}),
                 "effects/u.effects.darkest": b'effect: .name "Scare" .target "target"\n .stress 10 .on_hit true\neffect: .name "Quiet" .stress 5 .queue true\n'},
        "Has": {"project.xml": project("Has"), "campaign/town_events/h.town_events.events.json": j({"events": [{"id": "ll_event"}]})}})
    found = check("Uses")
    detail = lambda rule: [d for _, d in found[rule][0][2]]
    assert detail("R01") == ["ll_event"] and detail("R02") == ["pair (1)"]
    assert detail("R03") == ["odd → ghost"] and detail("R04") == ["odd → tough"]
    assert detail("O01") == ["common"] and detail("R08") == ["2 ≠ 8"]
    assert detail("E02") == ["Scare"] and detail("E03") == ["Quiet"]
    assert "R01" not in check("Uses", "Has")


def test_without_original_only_mod_to_mod_rules_run(world):
    check = world({"A": {"project.xml": project("A"), GUARANTEES: j({"quest_type_event_guarantees": [{"event_id": "nope"}]}),
                         QUIRKS: j({"quirks": [{"id": "a", "incompatible_quirks": ["b"]}]})}}, base=None)
    assert check("A") == {} and check.report.base_ready is False


def test_merge_patch_names_the_second_mod_with_the_same_title(world):
    check = world({"One": {"project.xml": project("Same"), "loot/a.json": j(1)},
                    "P": {"project.xml": project("My patch", "Place it ABOVE: Same (2), Same (3)."), "loot/p.json": j(1)},
                    "Two": {"project.xml": project("Same"), "loot/b.json": j(1)}})
    found = check("One", "P", "Two")
    # "Same (2)" is below the patch, so its place is right; there is no third one.
    assert "P01" not in found and [d for _, d in found["P02"][0][2]] == ["Same (3)"]
    assert check("One", "Two", "P")["P01"][0][:2] == ("P", ("Two",))


def test_a_merge_patch_does_not_conflict_with_the_mods_it_merges(world):
    quirks = lambda n: j({"quirks": [{"id": "tough", "n": n}, {"id": "frail"}]})
    check = world({"P": {"project.xml": project("My patch", "Place it ABOVE: Alpha, Beta."), QUIRKS: quirks(9),
                         "shared/buffs/z.buffs.json": j({"buffs": [{"id": "b", "n": 9}]})},
                   "A": {"project.xml": project("Alpha"), QUIRKS: quirks(1), "shared/buffs/a.buffs.json": j({"buffs": [{"id": "b", "n": 1}]})},
                   "B": {"project.xml": project("Beta"), QUIRKS: quirks(2)},
                   "C": {"project.xml": project("Gamma"), QUIRKS: quirks(3)}})
    found = check("P", "A", "B")
    assert not {"C01", "C05"} & set(found) and "P" not in [row[0] for row in found["T07"]]
    # A mod the patch does not cover still loses its changes, and so do all of them when the patch is low.
    assert check("P", "A", "B", "C")["C01"][0][:2] == ("P", ("C",))
    assert check("A", "P", "B")["C01"][0][:2] == ("A", ("P", "B"))


def test_merge_patch_position_and_missing_targets(world):
    check = world({"P": {"project.xml": project("Merge Patch - Two", "Place it ABOVE: Alpha, Gone."), "loot/p.json": j(1)},
                   "M": {"project.xml": project("Alpha"), "loot/m.json": j(2)}})
    found = check("M", "P")
    assert found["P01"][0][:2] == ("P", ("M",)) and [d for _, d in found["P02"][0][2]] == ["Gone"]
    assert "P01" not in check("P", "M")


def test_findings_are_grouped_and_capped(world):
    n = MAX_PLACES + 5
    check = world({m: {"project.xml": project(m), **{f"panels/{i}.png": m.encode() for i in range(n)}} for m in ("A", "B")})
    check("A", "B")
    finding = next(f for f in check.report.findings if f.rule_id == "C08")
    assert finding.count == n and len(finding.places) == MAX_PLACES


def test_mod_list_reads_project_xml(world):
    check = world({"A": {"project.xml": project("Alpha", tags="<Tags>new class</Tags>"), "heroes/nun/nun.info.darkest": b"stats: .hp 1\n",
                         "shared/buffs/a.buffs.json": j({"buffs": [{"id": "x"}]})}})
    gone = scope(check.scopes["A"].root.parent / "885", SourceType.STEAM_MOD)
    gone.root.rmdir()
    data = check.service.list((check.scopes["A"], gone), base=check.scopes[""]).data
    alpha, unread = data.mods
    assert data.base_ready
    assert (alpha.name, alpha.version, alpha.tags, alpha.files, alpha.data_files) == ("Alpha", "1.4", ("new class",), 3, 2)
    assert dict(alpha.contents) == {"hero": 1}
    assert unread.name == "885" and not unread.ready
    report = check.service.check((check.scopes["A"], gone), base=None).data
    assert report.skipped == (gone.ref.source_id,) and report.name_of(gone.ref.source_id) == "885"


def test_links_are_reported_not_followed_and_cancel_stops(world, tmp_path):
    check = world({"A": {"project.xml": project("A"), "loot/a.json": j(1)}})
    outside = put(tmp_path, "outside/secret.json", b"{ broken")
    (check.scopes["A"].root / "loot" / "link.json").symlink_to(outside)
    assert "L07" not in check("A")
    assert check.report.unreadable == ((check.ids["A"], 1),)
    assert check.service.check((check.scopes["A"],), cancelled=lambda: True).status is ResultStatus.CANCELLED


def test_changed_file_is_read_again(world):
    check = world({"A": {"project.xml": project("A"), "loot/a.json": j(1)}, "B": {"project.xml": project("B"), "loot/a.json": j(2)}})
    assert "C04" in check("A", "B")
    put(check.scopes["B"].root, "loot/a.json", j(1) + b" ")
    put(check.scopes["A"].root, "loot/a.json", j(1) + b" ")
    assert "C09" in check("A", "B")


def test_shared_camping_skill_for_a_new_hero_is_normal(world):
    skill = lambda heroes, cost: j({"skills": [{"id": "encourage", "cost": cost, "hero_classes": heroes}]})
    base = {**BASE, "raid/camping/default.camping_skills.json": skill(["crusader"], 2)}
    check = world({"A": {"project.xml": project("A"), "raid/camping/a.camping_skills.json": skill(["nun"], 2)},
                   "B": {"project.xml": project("B"), "raid/camping/b.camping_skills.json": skill(["nun"], 3)}}, base=base)
    assert "T06" not in check("A") and "T06" in check("B")


# -- plan --------------------------------------------------------------
def info(folder, kind=SourceType.LOCAL_MOD, **more):
    return ModInfo(uuid4(), kind, folder, **more)


def test_plan_order_profiles_and_restart(tmp_path):
    a, b, c = info("a"), info("b"), info("c")
    service = ModPlanService(FileModPlanStorage(tmp_path))
    assert service.persistent and [e.enabled for e in service.view((a, b)).entries] == [True, True]
    assert service.move((a, b), b.source_id, 0).status is ResultStatus.OK
    assert service.set_enabled((a, b), (a.source_id,), False).status is ResultStatus.OK
    # A mod registered later joins at the bottom, off, because this list was already chosen.
    view = service.view((a, b, c))
    assert [(e.label, e.enabled) for e in view.entries] == [("b", True), ("a", False), ("c", False)]
    assert view.enabled == (b.source_id,)
    assert service.create("Hard", (a, b), copy=True).status is ResultStatus.OK
    assert service.create("hard").status is ResultStatus.ERROR and service.create(" ").status is ResultStatus.ERROR
    assert service.rename("Very hard").status is ResultStatus.OK
    again = ModPlanService(FileModPlanStorage(tmp_path))
    assert again.plans() == service.plans() and again.current.name == "Very hard"
    assert [p.name for p in again.plans().profiles] == ["default", "Very hard"]
    # a is no longer registered: remembered until the user drops it.
    assert [e.label for e in again.view((b,)).entries] == ["b", "a"]
    again.drop_missing((b,))
    assert [e.label for e in again.current.entries] == ["b"]
    again.delete(); again.delete()
    assert [p.name for p in again.plans().profiles] == ["default"] and again.current.entries == ()
    assert sorted(p.name for p in tmp_path.iterdir()) == [FILE_NAME]


def test_plan_file_damage_falls_back_and_is_not_overwritten(tmp_path):
    (tmp_path / FILE_NAME).write_text("{broken", encoding="utf-8")
    storage = FileModPlanStorage(tmp_path)
    assert storage.load_failed and storage.load() == ModPlans()
    assert (tmp_path / FILE_NAME).read_text(encoding="utf-8") == "{broken"
    with pytest.raises(ValueError):
        ModPlans((ModProfile("a"), ModProfile("A")), "a")


def test_save_order_import(tmp_path):
    steam = info("885957080", SourceType.STEAM_MOD, title="Steam One")
    local, extra = info("My Mod", title="Shown Name"), info("extra")
    mods = (extra, local, steam)
    put(tmp_path, "persist.game.json", j({"base_root": {"applied_ugcs_1_0": {
        "1": {"name": "My Mod", "source": "mod_local_source"}, "0": {"name": "885957080", "source": "Steam"},
        "2": {"name": "999", "source": "Steam"}}}}))
    before = (tmp_path / "persist.game.json").read_bytes()
    service = ModPlanService()
    order = service.read_save(tmp_path, mods).data
    assert order == SaveModOrder((steam.source_id, local.source_id), ("999 (Steam)",))
    service.apply_order(mods, order)
    assert [(e.label, e.enabled) for e in service.current.entries] == [("Steam One", True), ("Shown Name", True), ("extra", False)]
    assert (tmp_path / "persist.game.json").read_bytes() == before and len(list(tmp_path.iterdir())) == 1
    assert service.read_save(tmp_path / "none", mods).status is ResultStatus.ERROR
    put(tmp_path / "vanilla", "persist.game.json", j({"base_root": {}}))
    assert service.read_save(tmp_path / "vanilla", mods).errors[0].message_key == "alpha.mods.save_no_mods"


def test_steam_and_non_steam_saves_find_the_same_mods(tmp_path):
    # A Steam Save names a Workshop mod by id, a non-Steam Save by its title with the original spaces.
    farm, twin, other = info("2271257412", title="Farm Plus"), info("copy_a", title="Same"), info("copy_b", title="Same")
    trap = info("Farm Plus", title="Another mod")
    mods = (trap, farm, twin, other)
    row = lambda name, source="mod_local_source": {"name": name, "source": source}
    for folder, first in (("remote", row("2271257412", "Steam")), ("Darkest", row(" Farm Plus "))):
        put(tmp_path / folder, "persist.game.json", j({"base_root": {"applied_ugcs_1_0": {"0": first, "1": row("Same"), "2": row("Same")}}}))
        order = ModPlanService().read_save(tmp_path / folder, mods).data
        assert order == SaveModOrder((farm.source_id, twin.source_id, other.source_id), ())


def test_order_export_writes_what_the_game_and_the_mod_manager_read(tmp_path):
    patch = info("patch", title="Merge Patch", game_name=" Merge Patch ")
    steam = info("1419429961", SourceType.STEAM_MOD, title="Courtyard Plus")
    off, twin = info("off", title="Off", game_name="Off"), info("copy", title="Merge Patch", game_name=" Merge Patch ")
    gone, odd = ModInfo(uuid4(), SourceType.LOCAL_MOD, "gone"), info("untitled")
    mods = tuple(replace(m, ready=m is not gone) for m in (patch, steam, off, twin, gone, odd))
    service = ModPlanService()
    service.set_enabled(mods, (off.source_id,), False)
    source, out = tmp_path / "mods", tmp_path / "out"
    source.mkdir(); out.mkdir()
    export = lambda folder, **k: service.export_order(mods, str(folder), name="My: order", roots=(str(source),),
        guide=lambda e: "\n".join(r.label for r in e.rows), **k)
    done = export(out).data
    folder = Path(done.folder)
    assert folder.parent == out and sorted(p.name for p in folder.iterdir()) == ["README.txt", "launch_options.json", "mod_manager_profile.json"]
    # The title keeps its spaces: the game compares it as written in project.xml.
    assert json.loads(Path(done.launch_file).read_bytes()) == {"version": 1, "mods": [
        {"name": " Merge Patch ", "source": "mod_local_source"}, {"name": "1419429961", "source": "Steam"}]}
    assert [r for _, r in done.skipped] == ["same_title", "missing", "no_title"]
    profile = json.loads(Path(done.profile_file).read_bytes())
    assert (profile["version"], profile["name"], profile["groups"]) == (3, "My_ order", [])
    local, workshop = profile["mods"]
    assert local["name"] == local["saved_local_title"] == " Merge Patch " and local["provider_id"] == local["external_id"] == ""
    assert (workshop["provider_id"], workshop["external_id"], workshop["name"]) == ("steam", "1419429961", "Courtyard Plus")
    assert len(local) == 7 and len(workshop) == 6 and local["mod_guid"] != workshop["mod_guid"]
    # Reading the same list back from a Save gives the same mods.
    rows = {str(i): {"name": m["name"], "source": m["source"]} for i, m in enumerate(json.loads(Path(done.launch_file).read_bytes())["mods"])}
    put(tmp_path / "save", "persist.game.json", j({"base_root": {"applied_ugcs_1_0": rows}}))
    assert service.read_save(tmp_path / "save", mods).data.matched == (patch.source_id, steam.source_id)


def test_order_export_refuses_game_steam_mod_and_save_folders(tmp_path):
    mod = replace(info("a", title="A", game_name="A"), ready=True)
    service = ModPlanService(protected=(tmp_path / "program",))
    put(tmp_path / "game/_windows", "darkest.exe", b"x")
    put(tmp_path / "save", "persist.game.json", b"{}")
    for name, reason in (("game/mods", "game_folder"), ("save", "save_folder"), ("steamapps/common", "steam_library"),
                         ("mods/one", "source_or_program_folder"), ("program", "source_or_program_folder"), ("missing", "not_written")):
        if name != "missing":
            (tmp_path / name).mkdir(parents=True, exist_ok=True)
        before = sorted(tmp_path.rglob("*"))
        result = service.export_order((mod,), str(tmp_path / name), name="x", guide=lambda e: "", roots=(str(tmp_path / "mods"),))
        assert result.errors[0].message_key == "alpha.mods.export_refused." + reason
        assert sorted(tmp_path.rglob("*")) == before
    service.set_enabled((mod,), (mod.source_id,), False)
    assert service.export_order((mod,), str(tmp_path), name="x", guide=lambda e: "").errors[0].message_key.endswith("nothing_on")


def test_game_log_lines_map_to_rules(tmp_path):
    path = put(tmp_path, "app.log", "\n".join((
        "INFO start",
        "[x] ERROR : Effect:Scare is stress effect but not queued",
        "[x] ERROR : Effect:Scare is stress effect but not queued",
        "[x] ERROR : TownEvent: Invalid quest type event guarantee with event id:ll_event",
        "[x] WARNING : Trinket ring has invalid buff b1 because it is missing",
        "[x] ERROR : Something new 12", "[x] ERROR : Something new 34")).encode())
    report = ModPlanService().read_log(path).data
    assert (report.file_name, report.problems, report.linked) == ("app.log", 6, 4)
    by = {l.rule_id: l for l in report.lines if l.rule_id}
    assert (by["E02"].count, by["E02"].samples) == (2, ("Scare",)) and by["R01"].samples == ("ll_event",)
    assert by["R07"].samples == ("ring has invalid buff b1",)
    assert [(l.count, "Something new #" in l.samples[0]) for l in report.lines if l.rule_id is None] == [(2, True)]
    assert ModPlanService().read_log(tmp_path / "none.log").status is ResultStatus.ERROR
