"""Make DLC: folder layout, in-game window texts, checks and safe output. Synthetic data only."""
import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from dd_viewer.backend.localization.loc2 import key_hash, read_loc2
from dd_viewer.backend.services.modding import dlc_package as dp
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, SessionWorkspaceSaveStorage, now
from dd_viewer.shared.models.dlc_package import suggest_name
from dd_viewer.shared.models.workspace import WorkspaceFile
from tests.unit.test_mod_builder import folder, game, put, snapshot

TABLE = '<root><language id="english"><entry id="a">A</entry></language><language id="koreana"><entry id="a">가</entry></language></root>'
CLOCK = lambda: datetime(2026, 12, 23, 1, 2, 3, tzinfo=timezone.utc)


@pytest.fixture
def mod(tmp_path):
    return put(tmp_path / "in" / "mod", {"effects/x.effects.darkest": 'effect: .name "X"\n', "modfiles.txt": "x",
                                         "localization/my.string_table.xml": TABLE, "preview_icon.png": dp.plain_icon((1, 2, 3))}, "My Mod")


@pytest.fixture
def service(tmp_path):
    (tmp_path / "app").mkdir()
    return dp.DlcPackageService(SessionWorkspaceSaveStorage(), tmp_path / "app")


def codes(plan, level=None):
    return {f["code"] for f in plan["findings"] if level in (None, f["level"])}


def check(service, source, **options):
    answer = service.plan(folder(source), **{"name": "my_mod", **options})
    assert answer["refused"] is None, answer
    return answer["plan"]


def write(service, source, plan, **options):
    return service.write(folder(source), plan["digest"], accepted_permanent=True, clock=CLOCK, **{"name": "my_mod", **options})


def test_mod_becomes_a_dlc_folder(service, mod, tmp_path):
    before = snapshot(mod)
    options = {"title": "내 모드 & 친구", "title_en": "My Mod", "details": "설명"}
    plan = check(service, mod, **options)
    assert plan["ok"] and plan["folder"] == "dlc/000000_my_mod" and "permanent" in codes(plan)
    done = write(service, mod, plan, **options)
    assert done["refused"] is None and done["folder"].endswith("20261223-010203_dlc_my_mod")
    out = snapshot(tmp_path / "app" / "exports" / "20261223-010203_dlc_my_mod")
    assert {p.split("/")[0] for p in out} == {"dlc", "manifest.json", "README_DLC_설치.txt"}
    dlc = {p.removeprefix("dlc/000000_my_mod/"): raw for p, raw in out.items() if p.startswith("dlc/")}
    assert not {"project.xml", "modfiles.txt"} & dlc.keys()
    assert dlc["effects/x.effects.darkest"] == before["effects/x.effects.darkest"]
    assert dlc["preview_icon.png"] == before["preview_icon.png"]
    assert {"localization/my_english.loc2", "localization/my_koreana.loc2"} <= dlc.keys()
    for language in dp.LANGUAGES:
        keys = read_loc2(dlc[f"localization/dlc_my_mod_{language}.loc2"])
        for key in ("str_dlc_title_my_mod", "str_confirm_dlc_my_mod", "str_confirm_dlc_my_mod_yes", "str_confirm_dlc_my_mod_no",
                    "str_confirm_dlc_details_my_mod"):
            assert key_hash(key) in keys
    text = dlc["localization/dlc_my_mod.string_table.xml"].decode()
    assert "내 모드 &amp; 친구" in text and '<entry id="str_dlc_title_my_mod">My Mod</entry>' in text
    manifest = json.loads(out["manifest.json"])
    assert {f["path"] for f in manifest["files"]} == dlc.keys() and str(tmp_path) not in out["manifest.json"].decode()
    assert "해제할 수 없습니다" in out["README_DLC_설치.txt"].decode("utf-8-sig")
    assert snapshot(mod) == before
    assert write(service, mod, plan, **options)["refused"] == "already_exists"


def test_write_needs_the_warning_accepted_and_the_checked_mod(service, mod, tmp_path):
    plan = check(service, mod)
    assert service.write(folder(mod), plan["digest"], name="my_mod")["refused"] == "not_confirmed"
    assert write(service, mod, plan, title="Other")["refused"] == "changed_since_preview"
    (mod / "effects/x.effects.darkest").write_text("longer than before, by far")
    assert write(service, mod, plan)["refused"] == "changed_since_preview"
    assert not (tmp_path / "app" / "exports").exists()


@pytest.mark.parametrize("options,code", [({"name": "My Mod"}, "bad_name"), ({"name": "../x"}, "bad_name"), ({"name": ""}, "bad_name"),
    ({"name": "crimson_court"}, "reserved_name"), ({"name": "a_feature_b"}, "reserved_name"), ({"number": "x"}, "bad_number"),
    ({"number": "702540"}, "official_number"), ({"number": "0702540"}, "official_number")])
def test_folder_names_that_are_refused(service, mod, options, code):
    plan = check(service, mod, **options)
    assert not plan["ok"] and codes(plan, "error") == {code}
    assert write(service, mod, plan, **options)["refused"] == "has_errors"


def test_overlaps_with_the_game_and_other_dlcs(service, mod, tmp_path):
    camping = "raid/camping/default.camping_skills.json"
    put(mod, {camping: "{}", "dlc/580100_crimson_court/a.json": "{}"})
    g = game(tmp_path, {"Raid/Camping/default.camping_skills.json": "{}", "dlc/702540_shieldbreaker/" + camping: "{}",
                        "dlc/4964110_fires_edge/features/duelist/effects/x.effects.darkest": "x", "dlc/000000_my_mod/x": "x",
                        "dlc/123_my_mod/x": "x"})
    before = snapshot(g)
    plan = check(service, mod, game=str(g))
    found = {f["code"]: f["paths"] for f in plan["findings"]}
    assert plan["ok"] and found["replaces_original"] == [camping]
    assert found["meets_other_dlc"] == ["effects/x.effects.darkest ← 4964110_fires_edge", camping + " ← 702540_shieldbreaker"]
    assert found["already_installed"] == ["dlc/000000_my_mod"] and found["same_name_installed"] == ["dlc/123_my_mod"]
    assert found["nested_dlc"] == ["dlc/580100_crimson_court/a.json"] and "not_compared" not in found
    assert snapshot(g) == before
    assert "not_compared" in codes(check(service, mod))
    assert service.plan(folder(mod), name="my_mod", game=str(mod))["refused"] == "not_the_game"


def test_existing_translations_win_and_bad_tables_are_reported(service, mod):
    put(mod, {"localization/all_english.loc2": b"old", "localization/bad.string_table.xml": "<root>"})
    plan = check(service, mod)
    paths = {f["path"]: f["origin"] for f in plan["files"]}
    assert paths["localization/all_english.loc2"] == "mod" and "localization/my_english.loc2" not in paths
    assert paths["localization/my_koreana.loc2"] == "built"
    assert {"loc2_kept", "loc2_failed"} <= codes(plan)
    put(mod, {"localization/dlc_my_mod.string_table.xml": TABLE})
    assert codes(check(service, mod), "error") == {"text_file_taken"}


def test_inputs_that_are_not_one_mod(service, tmp_path):
    assert codes(check(service, put(tmp_path / "in" / "d", {"dlc/1_x/a.json": "{}"}, "D")), "error") == {"only_nested_dlc"}
    assert codes(check(service, put(tmp_path / "in" / "e", {"readme.txt": "x"}, "E")), "error") == {"empty_mod"}
    assert service.plan(folder(game(tmp_path, {})), name="x1")["refused"] == "game_folder"
    assert service.inspect(folder(tmp_path / "none"))["refused"] == "folder_missing"
    assert service.plan({"kind": "saved", "id": "zz"}, name="x1")["refused"] == "saved_missing"


def test_output_folder_rules(service, mod, tmp_path):
    plan = check(service, mod)
    g = game(tmp_path, {"dlc/x/y": "z"})
    before = snapshot(g), snapshot(mod)
    out = put(tmp_path / "out", {"keep.txt": "k"})
    assert write(service, mod, plan, destination=str(g / "dlc"))["refused"] == "game_folder"
    assert write(service, mod, plan, destination=str(mod / "effects"))["refused"] == "source_or_program_folder"
    assert write(service, mod, plan, destination=str(out), forbidden=[str(out)])["refused"] == "source_or_program_folder"
    assert write(service, mod, plan, destination=str(tmp_path / "gone"))["refused"] == "folder_missing"
    assert write(dp.DlcPackageService(), mod, plan)["refused"] == "no_app_data"
    assert (snapshot(g), snapshot(mod)) == before and list(snapshot(out)) == ["keep.txt"]
    assert write(service, mod, plan, destination=str(out))["refused"] is None
    assert not [p for p in out.iterdir() if p.name.startswith(".tmp-")] and (out / "keep.txt").exists()


def test_failed_write_leaves_nothing(service, mod, tmp_path, monkeypatch):
    plan = check(service, mod)
    monkeypatch.setattr(dp.os, "replace", lambda *_: (_ for _ in ()).throw(OSError(28, "No space left")))
    assert write(service, mod, plan)["refused"] == "io"
    assert list((tmp_path / "app" / "exports").iterdir()) == []


def test_saved_copy_and_icon(service, tmp_path):
    big = dp.plain_icon(size=512)
    files = [WorkspaceFile(uuid4(), p, raw) for p, raw in (("project.xml", b"<project><Title>Saved One</Title></project>"),
             ("preview_icon.png", big), ("effects/x.effects.darkest", b"effect: .name \"X\"\n"))]
    project = SavedProject(uuid4(), 0, now(), files)
    service.saves.save(project)
    source = {"kind": "saved", "id": str(project.workspace_id)}
    assert service.inspect(source) == {"refused": None, "title": "Saved One", "suggested": "saved_one", "files": 1}
    assert "plain_icon" in codes(service.plan(source, name="saved_one")["plan"])  # too big and nothing to scale it with
    service.scale_icon = lambda raw: dp.plain_icon() if raw == big else None
    plan = service.plan(source, name="saved_one")["plan"]
    assert plan["title"] == "Saved One" and "plain_icon" not in codes(plan)


def test_suggested_names():
    assert [suggest_name(t) for t in ("Eos Fantasi 1.31", "성전사 강화", "1st Mod", "Crème--Brûlée")] == \
        ["eos_fantasi_1_31", "my_dlc", "my_dlc", "creme_brulee"]


def feature(root, name, **texts):
    return {"source": folder(root), "name": name, **texts}


@pytest.fixture
def two(tmp_path):
    return (put(tmp_path / "in" / "hero", {"heroes/kn/kn.info.darkest": "x", "localization/s.string_table.xml": TABLE}, "Knight"),
            put(tmp_path / "in" / "town", {"campaign/town/t.json": "{}", "preview_icon.png": dp.plain_icon((9, 9, 9))}, "Town"))


def test_features_are_added_one_by_one(service, mod, two, tmp_path):
    options = {"name": "my_pack", "title": "묶음", "features": [feature(two[0], "knight", title="기사"), feature(two[1], "town", title_en="Town")]}
    before = [snapshot(p) for p in (mod, *two)]
    plan = service.plan(folder(mod), **options)["plan"]
    assert plan["ok"] and [f["name"] for f in plan["features"]] == ["knight", "town"] and "features_overlap" not in codes(plan)
    done = service.write(folder(mod), plan["digest"], accepted_permanent=True, clock=CLOCK, **options)
    assert done["refused"] is None
    root = tmp_path / "app" / "exports" / "20261223-010203_dlc_my_pack"
    dlc = snapshot(root / "dlc" / "000000_my_pack")
    assert {"effects/x.effects.darkest", "features/knight/heroes/kn/kn.info.darkest", "features/knight/localization/s_koreana.loc2",
            "features/town/campaign/town/t.json", "features/knight/preview_icon.png"} <= dlc.keys()
    assert dlc["features/town/preview_icon.png"] == before[2]["preview_icon.png"] and not [p for p in dlc if p.endswith("project.xml")]
    keys = read_loc2(dlc["localization/dlc_my_pack_koreana.loc2"])
    for name in ("knight", "town", "my_pack"):
        assert {key_hash(f"str_dlc_title_{name}"), key_hash(f"str_confirm_dlc_details_{name}")} <= set(keys)
    guide = (root / "README_DLC_설치.txt").read_text(encoding="utf-8-sig")
    assert "기사 (features/knight)" in guide and "Town (features/town)" in guide
    assert [snapshot(p) for p in (mod, *two)] == before


def test_features_without_shared_part_and_with_the_dlc_name(service, two):
    plan = service.plan(None, name="knight", features=[feature(two[0], "knight")])["plan"]
    assert plan["ok"] and all(f["path"].startswith(("features/knight/", "localization/dlc_knight", "preview_icon")) for f in plan["files"])
    assert codes(service.plan(None, name="x1")["plan"], "error") == {"no_features"}


def test_feature_checks(service, mod, two, tmp_path):
    plan = lambda *features, **more: service.plan(None, name="my_pack", features=list(features), **more)
    assert codes(plan(feature(two[0], "same"), feature(two[1], "same"))["plan"], "error") == {"same_feature_name"}
    assert codes(plan(feature(two[0], "flagellant"), feature(two[1], "Bad"))["plan"], "error") == {"reserved_name", "bad_name"}
    assert plan(feature(tmp_path / "none", "x1"))["refused"] == "folder_missing"
    put(two[0], {"effects/x.effects.darkest": "y", "features/z/a.json": "{}", "features/readme.json": "{}"})
    g = game(tmp_path, {"effects/x.effects.darkest": "z", "dlc/12_other/features/town/a": "b"})
    found = {f["code"]: f["paths"] for f in service.plan(folder(mod), name="my_pack", game=str(g),
             features=[feature(two[0], "knight"), feature(two[1], "town")])["plan"]["findings"]}
    assert found["features_overlap"] == ["effects/x.effects.darkest · features/knight/effects/x.effects.darkest"]
    assert len(found["inner_features"]) == 2 and "features/knight/effects/x.effects.darkest" in found["replaces_original"]
    assert found["same_name_installed"] == ["dlc/12_other/features/town"]


def test_output_may_not_be_inside_a_feature_source(service, two):
    options = {"name": "my_pack", "features": [feature(two[0], "knight")]}
    digest = service.plan(None, **options)["plan"]["digest"]
    done = service.write(None, digest, accepted_permanent=True, destination=str(two[0] / "heroes"), **options)
    assert done["refused"] == "source_or_program_folder"
