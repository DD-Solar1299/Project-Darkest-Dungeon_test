"""Last resource edits on a saved Workspace copy (CR-V2-RES-001 N04): synthetic files only."""
from uuid import uuid4
import pytest
from dd_viewer.backend.services.modding.saved_resources import COMMANDS, Refused, SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import (FileWorkspaceSaveStorage, SavedProject,
    SessionWorkspaceSaveStorage, now)
from dd_viewer.shared.models.saved_resources import REFUSALS
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files
from tests.unit.test_resource_browser import atlas, png

FILES = {"project.xml": b"<project><Title>A &amp; B</Title></project>", "fx/hit/hit.atlas": atlas("hit.png"),
    "fx/hit/hit.png": png(8, 8), "panels/icon.png": png(4, 4), "scripts/rules.json": b'{"a": 1}',
    "audio/x.bank": b"bank", "heroes/h/anim/h.atlas": atlas("h.png"), "heroes/h/h_A/anim/h.png": png(8, 8, 3)}


def make(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    saves = FileWorkspaceSaveStorage(root)
    files = validated_files([WorkspaceFile(uuid4(), p, raw) for p, raw in FILES.items()])
    project = SavedProject(uuid4(), 0, now(), files)
    saves.save(project)
    return saves, SavedResourceService(saves), project.workspace_id


def write(tmp_path, name, raw):
    path = tmp_path / name
    path.write_bytes(raw)
    return str(path)


def refused(call, reason):
    with pytest.raises(Refused) as error:
        call()
    assert error.value.reason == reason and reason in REFUSALS


def test_open_and_file(tmp_path):
    _, service, copy = make(tmp_path)
    view = service.open(str(copy))
    assert view.title == "A & B" and {f.path for f in view.files} == set(FILES) and not view.can_undo
    texture = service.file(copy, "fx/hit/hit.png")
    assert texture.used_by == ("fx/hit/hit.atlas",) and texture.image.status == "PNG_READY"
    assert service.file(copy, "heroes/h/h_A/anim/h.png").used_by == ("heroes/h/anim/h.atlas",)
    assert service.file(copy, "audio/x.bank").image is None
    assert {c["access"] for c in COMMANDS.values()} == {"read", "approved_write"}


def test_replace_add_remove_and_undo(tmp_path):
    saves, service, copy = make(tmp_path)
    view = service.open(copy)
    before = saves.get(copy)
    source = write(tmp_path, "new.png", png(16, 8))
    change = service.check("REPLACE", copy, view.token, "fx/hit/hit.png", source)
    assert change.warnings == ("SIZE_DIFFERS", "ATLAS_USES") and change.after.dimensions == (16, 8)
    assert saves.get(copy).generation == 0                                  # checking never writes
    same_size = service.check("REPLACE", copy, view.token, "fx/hit/hit.png", write(tmp_path, "s.png", png(8, 8, 9)))
    assert same_size.warnings == ()
    one = service.apply(change)
    stored = {f.path: f for f in saves.get(copy).files}
    old = next(f for f in before.files if f.path == "fx/hit/hit.png")
    assert stored["fx/hit/hit.png"].content == png(16, 8) and stored["fx/hit/hit.png"].file_id == old.file_id
    assert saves.get(copy).generation == 1 and one.can_undo
    two = service.apply(service.check("ADD", copy, one.token, "panels\\extra\\new.png", source))
    assert "panels/extra/new.png" in {f.path for f in two.files}
    three = service.apply(service.check("REMOVE", copy, two.token, "audio/x.bank"))
    assert "audio/x.bank" not in {f.path for f in three.files}
    for _ in range(3):
        three = service.undo(copy, three.token)
    assert not three.can_undo and {f.path: f.content for f in saves.get(copy).files} == FILES
    refused(lambda: service.undo(copy, three.token), "nothing_to_undo")


def test_refusals_leave_the_copy_unchanged(tmp_path):
    saves, service, copy = make(tmp_path)
    token = service.open(copy).token
    good = write(tmp_path, "good.png", png(4, 4, 5))
    check = lambda action, path, source=None, t=token: lambda: service.check(action, copy, t, path, source)
    refused(check("REPLACE", "panels/icon.png", write(tmp_path, "bad.png", b"text")), "unreadable")
    refused(check("REPLACE", "panels/icon.png", write(tmp_path, "icon.json", b"{}")), "other_type")
    refused(check("REPLACE", "scripts/rules.json", write(tmp_path, "r.json", b'{"a": ')), "unreadable")
    refused(check("REPLACE", "panels/icon.png", write(tmp_path, "same.png", png(4, 4))), "same_content")
    refused(check("REPLACE", "panels/icon.png", str(tmp_path / "none.png")), "file_missing")
    refused(check("REPLACE", "nope.png", good), "file_missing")
    refused(check("ADD", "PANELS/icon.png", good), "file_exists")
    refused(check("ADD", "../out.png", good), "bad_path")
    refused(check("ADD", "panels/icon.png/x.png", good), "bad_path")
    refused(check("REMOVE", "panels/icon.png", t="old"), "changed")
    refused(lambda: service.open(uuid4()), "copy_missing")
    refused(lambda: service.open("not-an-id"), "copy_missing")
    # Saved elsewhere between the check and the approval.
    change = service.check("REPLACE", copy, token, "panels/icon.png", good)
    current = saves.get(copy)
    saves.save(SavedProject(copy, 5, now(), current.files))
    refused(lambda: service.apply(change), "changed")
    assert saves.get(copy).generation == 5 and {f.path: f.content for f in saves.get(copy).files} == FILES
    refused(lambda: SavedResourceService(SessionWorkspaceSaveStorage()).open(copy), "no_app_data")


def test_last_file_and_opaque_types(tmp_path):
    saves, service, copy = make(tmp_path)
    only = SavedProject(uuid4(), 0, now(), (WorkspaceFile(uuid4(), "audio/x.bank", b"a"),))
    saves.save(only)
    token = service.open(only.workspace_id).token
    refused(lambda: service.check("REMOVE", only.workspace_id, token, "audio/x.bank"), "last_file")
    done = service.apply(service.check("REPLACE", only.workspace_id, token, "audio/x.bank", write(tmp_path, "y.bank", b"b")))
    assert done.files[0].size_bytes == 1


def test_string_table_warns_about_an_older_loc2(tmp_path):
    saves, service, _ = make(tmp_path)
    table = lambda text: (f'<root><language id="english"><entry id="a"><![CDATA[{text}]]></entry></language></root>').encode()
    name = "localization/my.string_table.xml"
    copy = uuid4()
    saves.save(SavedProject(copy, 0, now(), validated_files([WorkspaceFile(uuid4(), name, table("old")),
        WorkspaceFile(uuid4(), "localization/MY_english.loc2", b"compiled"),
        WorkspaceFile(uuid4(), "localization/other_english.loc2", b"compiled")])))
    source = write(tmp_path, "my.string_table.xml", table("new"))
    change = service.check("REPLACE", copy, service.open(copy).token, name, source)
    assert change.warnings == ("OLD_LOC2",) and change.old_loc2 == ("localization/MY_english.loc2",)
    assert service.check("ADD", copy, change.token, "localization/x.string_table.xml", source).warnings == ()
    view = service.apply(service.check("REMOVE", copy, change.token, "localization/MY_english.loc2"))
    assert service.check("REPLACE", copy, view.token, name, source).warnings == ()
