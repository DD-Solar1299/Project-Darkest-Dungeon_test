"""Overwrite Package: comparison with the game, checks, both results, undo data. Synthetic data only."""
from datetime import datetime, timezone
import json
from uuid import uuid4

import pytest

from dd_viewer.backend.services.modding import overwrite_package as op
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, SessionWorkspaceSaveStorage, now
from dd_viewer.shared.models.workspace import WorkspaceFile
from tests.unit.test_mod_builder import folder, game, put, snapshot

CLOCK = lambda: datetime(2026, 12, 23, 1, 2, 3, tzinfo=timezone.utc)
MASH = 'hall: .chance 1 .types {}\n'
CC = "dlc/580100_crimson_court/features/crimson_court/"


@pytest.fixture
def base(tmp_path):
    return game(tmp_path, {"shared/a.json": '{"x":1}', "colours/Base.colours.darkest": "colour: .id a\n", "fx/same.png": b"same",
                           "dungeons/crypts/crypts.1.mash.darkest": MASH.format("ghoul_A"),
                           "monsters/ghoul/ghoul_A/ghoul_A.info.darkest": "x", CC + "monsters/bug/bug_A/bug_A.info.darkest": "x",
                           CC + "scripts/x.json": "{}"})


@pytest.fixture
def pack(tmp_path):
    return put(tmp_path / "in" / "Big Pack", {
        "shared/a.json": '{"x":2}', "colours/base.colours.darkest": "colour: .id b\n", "fx/same.png": b"same",
        "fx/new.png": b"new", "fe_flow/title.png": b"t", CC + "scripts/x.json": '{"y":1}',
        "dungeons/crypts/crypts.1.mash.darkest": MASH.format("ghoul_A bug_A own_A lle_A gone_A"),
        "monsters/own/own_A/own_A.info.darkest": "x", "localization/tool.exe": b"MZ", "readme.txt": "hi", "fx/old.7z": b"z",
        "notes/x.png": b"n", "mods/one/shared/a.json": '{"x":2}', "mods/one/fx/new.png": b"other"})


@pytest.fixture
def service(tmp_path):
    (tmp_path / "app").mkdir()
    return op.OverwritePackageService(SessionWorkspaceSaveStorage(), tmp_path / "app")


def check(service, source, base, **options):
    answer = service.plan(folder(source), game=str(base), **options)
    assert answer["refused"] is None, answer
    return answer["plan"]


def write(service, source, base, plan, **options):
    return service.write(folder(source), plan["digest"], game=str(base), accepted=True, clock=CLOCK, **options)


def found(plan):
    return {f["code"]: f for f in plan["findings"]}


def test_pack_is_compared_with_the_game(service, pack, base, tmp_path):
    lle = put(tmp_path / "LLE", {"monsters/lle/lle_A/lle_A.info.darkest": "x", "fx/new.png": b"q"})
    plan = check(service, pack.parent, base, mods=[str(lle)])  # one folder too high: the pack is found
    state = {f["path"]: f["state"] for f in plan["files"]}
    assert (plan["changed"], plan["new"], plan["same"]) == (4, 3, 1)
    assert state["colours/base.colours.darkest"] == "changed" and state["fx/new.png"] == "new" and "fx/same.png" not in state
    f = found(plan)
    assert f["programs_left_out"]["paths"] == ["localization/tool.exe"] and f["unknown_left_out"]["paths"] == ["notes/x.png"]
    assert set(f["leftovers_left_out"]["paths"]) == {"readme.txt", "fx/old.7z"} and f["pack_mods_left_out"]["paths"] == ["one"]
    assert f["monsters_from_mod"]["paths"] == ["LLE (1)"]
    assert f["monsters_missing"]["paths"] == ["gone_A ← dungeons/crypts/crypts.1.mash.darkest"]
    assert f["already_in_pack_mod"]["paths"] == ["shared/a.json ← one"] and f["other_in_pack_mod"]["paths"] == ["fx/new.png ← one"]
    assert f["hidden_by_mod"]["paths"] == ["fx/new.png ← LLE"]
    assert f["mod_would_do_for_rest"]["paths"] == ["fe_flow/title.png"] and f["changes_the_game"]["level"] == "warning"
    assert {a["area"]: (a["changed"], a["new"]) for a in plan["areas"]}["dungeon"] == (1, 0)


def test_overwrite_result_undoes_itself(service, pack, base, tmp_path):
    before = snapshot(base), snapshot(pack)
    plan = check(service, pack, base)
    done = write(service, pack, base, plan)
    assert done["refused"] is None and done["folder"].endswith("20261223-010203_overwrite_big_pack")
    assert (snapshot(base), snapshot(pack)) == before
    out = tmp_path / "app/exports/20261223-010203_overwrite_big_pack"
    made, undo = snapshot(out / op.FILES), snapshot(out / op.BACKUP)
    assert made.keys() == {f["path"] for f in plan["files"]} and undo["shared/a.json"] == b'{"x":1}'
    assert undo.keys() == {f["path"] for f in plan["files"] if f["state"] == "changed"}
    new = (out / op.NEW_LIST).read_text(encoding="utf-8-sig").split()
    assert new == ["fe_flow/title.png", "fx/new.png", "monsters/own/own_A/own_A.info.darkest"]
    assert "2_restore" in (out / op.GUIDE_NAME).read_text(encoding="utf-8-sig")
    assert str(tmp_path) not in (out / op.MANIFEST).read_text(encoding="utf-8")

    def state():
        return service.status(str(out), game=str(base))

    def copy(files):
        for path, raw in files.items():
            (op.Tree(base).find(path) or put(base, {path: raw}) / path).write_bytes(raw)  # as Windows would
    assert state()["state"] == "original"
    copy(made)
    assert state()["state"] == "applied"
    assert found(check(service, pack, base)).keys() >= {"already_the_same"}
    copy(undo)
    assert state()["state"] == "mixed" and state()["left_new"] == new
    for path in new:
        (base / path).unlink()
    assert state()["state"] == "original" and {p: r for p, r in snapshot(base).items()} == before[0]
    assert write(service, pack, base, plan)["refused"] == "already_exists"


def test_pack_becomes_an_ordinary_mod(service, pack, base, tmp_path):
    plan = check(service, pack, base, kind="mod", title="My & Pack")
    f = found(plan)
    assert f["mod_may_not_reach"]["paths"] == ["fe_flow/title.png"] and "changes_the_game" not in f
    assert f["dlc_paths_moved"]["count"] == 1
    done = write(service, pack, base, plan, kind="mod", title="My & Pack")
    out = snapshot(tmp_path / "app/exports/20261223-010203_mod_my_pack")
    assert done["refused"] is None and {p.split("/")[0] for p in out} == {"my_pack", "manifest.json"}
    assert out["my_pack/scripts/x.json"] == b'{"y":1}' and b"My &amp; Pack" in out["my_pack/project.xml"]
    assert "my_pack/fx/same.png" not in out
    assert service.status(done["folder"], game=str(base))["refused"] == "not_a_result"


def test_dlc_copy_wins_when_a_mod_can_hold_one(service, base, tmp_path):
    pack = put(tmp_path / "p", {"scripts/x.json": '{"base":1}', CC + "scripts/x.json": '{"dlc":1}', "shared/a.json": "{,"})
    plan = check(service, pack, base, kind="mod")
    assert found(plan)["dlc_paths_clash"]["paths"] == ["scripts/x.json"] and found(plan)["broken_json"]["paths"] == ["shared/a.json"]
    write(service, pack, base, plan, kind="mod")
    [made] = (tmp_path / "app/exports").glob("*/*/scripts/x.json")
    assert made.read_text() == '{"dlc":1}'


def test_saved_copy_can_be_an_overwrite(service, base, tmp_path):
    files = [WorkspaceFile(uuid4(), p, raw) for p, raw in (("project.xml", b"<project><Title>Mine</Title></project>"),
                                                           ("shared/a.json", b'{"x":9}'))]
    project = SavedProject(uuid4(), 0, now(), files)
    service.saves.save(project)
    source = {"kind": "saved", "id": str(project.workspace_id)}
    plan = service.plan(source, game=str(base))["plan"]
    assert (plan["title"], plan["changed"], plan["new"]) == ("Mine", 1, 0) and "already_a_mod" in found(plan)
    assert service.write(source, plan["digest"], game=str(base), accepted=True)["refused"] is None
    assert service.plan({"kind": "saved", "id": "x"}, game=str(base))["refused"] == "saved_missing"


def test_refusals(service, pack, base, tmp_path):
    ask = lambda path, where=base: service.plan(folder(path), game=str(where) if where else None)["refused"]
    assert ask(pack, None) == "no_game" and ask(pack, pack) == "not_the_game" and ask(base) == "game_folder"
    assert ask(tmp_path / "none") == "folder_missing" and ask(put(tmp_path / "e", {"a/b.txt": "x"})) == "not_a_package"
    assert ask(put(tmp_path / "two", {"a/fx/1.png": "x", "b/fx/1.png": "x"})) == "several_packages"
    assert ask(put(tmp_path / "dll", {"_windows/win64/winmm.dll": "x"})) == "programs_only"
    plan = check(service, pack, base)
    assert service.write(folder(pack), plan["digest"], game=str(base))["refused"] == "not_confirmed"
    assert write(service, pack, base, plan, title="Other")["refused"] == "changed_since_preview"
    for target, reason in ((base, "source_or_program_folder"), (pack, "source_or_program_folder"), (tmp_path / "no", "folder_missing")):
        assert write(service, pack, base, plan, destination=str(target))["refused"] == reason
    (pack / "fx/new.png").write_bytes(b"nEw")  # same size
    assert write(service, pack, base, plan)["refused"] == "changed_since_preview"
    assert not (tmp_path / "app/exports").exists()


def test_failed_write_leaves_nothing(service, pack, base, tmp_path, monkeypatch):
    plan = check(service, pack, base)
    real = op._write
    monkeypatch.setattr(op, "_write", lambda b, p, raw: (_ for _ in ()).throw(OSError("full")) if p == "manifest.json" else real(b, p, raw))
    assert write(service, pack, base, plan)["refused"] == "io"
    assert list((tmp_path / "app/exports").iterdir()) == []


def test_manifest_with_a_path_outside_is_refused(service, base, tmp_path):
    (tmp_path / "r").mkdir()
    (tmp_path / "r/manifest.json").write_text(json.dumps({"kind": "overwrite", "files": [{"path": "../x", "sha256": "0", "original_sha256": None}]}))
    assert service.status(str(tmp_path / "r"), game=str(base))["refused"] == "not_a_result"


def test_links_are_not_followed(service, base, tmp_path):
    pack = put(tmp_path / "p", {"fx/a.png": b"1"})
    (tmp_path / "secret.png").write_bytes(b"s")
    try:
        (pack / "fx/link.png").symlink_to(tmp_path / "secret.png")
    except OSError:
        pytest.skip("no links here")
    assert [f["path"] for f in check(service, pack, base)["files"]] == ["fx/a.png"]
