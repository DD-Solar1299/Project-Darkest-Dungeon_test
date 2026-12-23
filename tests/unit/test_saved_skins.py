"""Hero skins and image sets of a saved copy (CR-V2-RES-001 R004): synthetic files only."""
import pytest
from dd_viewer.backend.services.modding.saved_resources import SavedResourceService
from dd_viewer.backend.services.modding.saved_skins import COMMANDS, SavedSkinService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage
from dd_viewer.shared.models.image_edit import ImageEdit
from tests.unit.test_resource_browser import atlas, png, skel
from tests.unit.test_saved_resources import refused

Image = pytest.importorskip("PIL.Image")
TEAL = ImageEdit(brightness=50)


def skin_folder(root, name="crusader_B", shade=90, files=("crusader_portrait_roster.png", "anim/crusader.sprite.idle.png")):
    folder = root / name
    for i, path in enumerate(files):
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(png(6, 6, shade + i))
    return folder


@pytest.fixture
def ready(tmp_path):
    root = tmp_path / "app"
    root.mkdir()
    saves = FileWorkspaceSaveStorage(root)
    resources = SavedResourceService(saves)
    service = SavedSkinService(resources)
    change = service.check_add(None, None, skin_folder(tmp_path / "mod"), "crusader", "E", "My <skin>")
    view = service.apply(change)
    return tmp_path, saves, resources, service, view


def files(saves, view):
    return {f.path: f.content for f in saves.get(view.copy_id).files}


def test_new_copy_starts_with_a_skin(ready):
    _, saves, _, service, view = ready
    stored = files(saves, view)
    assert view.title == "My <skin>" and set(stored) == {"project.xml", "heroes/crusader/crusader_E/crusader_portrait_roster.png",
        "heroes/crusader/crusader_E/anim/crusader.sprite.idle.png"}
    skin, = service.list(view.copy_id).sets
    assert (skin.kind, skin.owner, skin.slot, skin.files) == ("HERO", "crusader", "E", 2)
    assert skin.picture.endswith("portrait_roster.png") and skin.image.status == "PNG_READY"
    assert {c["access"] for c in COMMANDS.values()} == {"read", "approved_write"}


def test_folder_name_gives_hero_and_slot(tmp_path):
    folder = skin_folder(tmp_path, "plague_doctor_c")
    found = SavedSkinService.inspect_folder(folder)
    assert (found.hero, found.slot, found.files) == ("plague_doctor", "C", 2)
    unknown = SavedSkinService.inspect_folder(skin_folder(tmp_path, "my skin"))
    assert (unknown.hero, unknown.slot) == (None, None)


def test_add_second_skin_with_notes(ready):
    tmp, saves, _, service, view = ready
    mod = tmp / "other" / "heroes" / "crusader"
    folder = skin_folder(mod, "crusader_A", 10, ("crusader_portrait_roster.png",))
    (folder / "readme.txt").write_text("x")
    (tmp / "other" / "project.xml").write_bytes(b"<project/>")
    (mod / "anim").mkdir()
    (mod / "anim" / "crusader.sprite.idle.skel").write_bytes(skel())
    before = {p: p.read_bytes() for p in mod.rglob("*") if p.is_file()}
    change = service.check_add(view.copy_id, view.token, folder, "crusader", "A")
    assert dict(change.warnings) == {"ORIGINAL_SLOT": ("A",), "MISSING_FILES": ("anim/crusader.sprite.idle.png",),
        "OWN_ANIMATION": ("anim/crusader.sprite.idle.skel",), "LEFT_OUT": ("readme.txt",)}
    assert saves.get(view.copy_id).generation == 0                       # checking never writes
    view = service.apply(change)
    assert service.list(view.copy_id).used_slots("Crusader") == {"A", "E"}
    assert {p: p.read_bytes() for p in mod.rglob("*") if p.is_file()} == before
    refused(lambda: service.check_add(view.copy_id, view.token, folder, "crusader", "E"), "slot_taken")
    refused(lambda: service.check_add(view.copy_id, view.token, folder, "../x", "F"), "bad_hero")
    refused(lambda: service.check_add(view.copy_id, view.token, folder, "crusader", "1"), "bad_slot")
    refused(lambda: service.check_add(view.copy_id, "old", folder, "crusader", "F"), "changed")
    (mod / "empty").mkdir()
    refused(lambda: service.check_add(view.copy_id, view.token, mod / "empty", "crusader", "F"), "no_images")
    (folder / "bad.png").write_bytes(b"text")
    refused(lambda: service.check_add(view.copy_id, view.token, folder, "crusader", "F"), "unreadable")


def test_copy_recolour_move_swap_remove_and_undo(ready):
    _, saves, resources, service, view = ready
    start = files(saves, view)
    skin = "heroes/crusader/crusader_E"
    copied = service.apply(service.check_copy(view.copy_id, view.token, skin, "F", TEAL))
    after = files(saves, copied)
    portrait = "/crusader_portrait_roster.png"
    assert after[skin + portrait] == start[skin + portrait] != after["heroes/crusader/crusader_F" + portrait]
    ids = {f.path: f.file_id for f in saves.get(view.copy_id).files}
    change = service.check_move(view.copy_id, copied.token, skin, "F")
    assert change.action == "SWAP" and change.count == 4
    swapped = service.apply(change)
    now = files(saves, swapped)
    assert now[skin + portrait] == after["heroes/crusader/crusader_F" + portrait] and len(now) == len(after)
    assert {f.path: f.file_id for f in saves.get(view.copy_id).files}["heroes/crusader/crusader_F" + portrait] == ids[skin + portrait]
    moved = service.apply(service.check_move(view.copy_id, swapped.token, skin, "Z"))
    assert "heroes/crusader/crusader_Z" + portrait in files(saves, moved)
    recoloured = service.check_recolour(view.copy_id, moved.token, "heroes/crusader/crusader_Z", TEAL)
    assert recoloured.count == 2 and recoloured.warnings == ()
    dark = service.apply(recoloured)
    removed = service.apply(service.check_remove(view.copy_id, dark.token, "heroes/crusader/crusader_Z"))
    assert [s.slot for s in service.list(view.copy_id).sets] == ["F"]
    for _ in range(5):                                                    # one undo for each whole-skin change
        removed = resources.undo(view.copy_id, removed.token)
    assert files(saves, removed) == start and not removed.can_undo
    refused(lambda: service.check_move(view.copy_id, removed.token, skin, "E"), "same_slot")
    refused(lambda: service.check_recolour(view.copy_id, removed.token, skin, ImageEdit()), "same_content")
    refused(lambda: service.check_remove(view.copy_id, removed.token, "heroes/crusader/crusader_Q"), "file_missing")


def test_old_slot_name_in_other_files_is_reported(ready):
    tmp, _, resources, service, view = ready
    note = tmp / "a.darkest"
    note.write_bytes(b'art: .path "heroes/crusader/CRUSADER_E/anim"\n')
    view = resources.apply(resources.check("ADD", view.copy_id, view.token, "heroes/crusader/a.darkest", str(note)))
    change = service.check_move(view.copy_id, view.token, "heroes/crusader/crusader_E", "G")
    assert ("SLOT_NAMED", ("heroes/crusader/a.darkest",)) in change.warnings


def test_other_content_is_recoloured_by_folder_only(ready):
    tmp, saves, resources, service, view = ready
    (tmp / "i.png").write_bytes(png(6, 6, 80))
    (tmp / "a.atlas").write_bytes(atlas("rat.png"))
    for path, source in (("monsters/rat/anim/rat.png", "i.png"), ("monsters/rat/anim/rat.atlas", "a.atlas"),
            ("props/crypts/curios/chest/chest.png", "i.png"), ("dungeons/crypts/crypts.room.png", "i.png"),
            ("campaign/town/buildings/abbey/abbey.png", "i.png")):
        view = resources.apply(resources.check("ADD", view.copy_id, view.token, path, str(tmp / source)))
    sets = {s.kind: s for s in service.list(view.copy_id).sets}
    assert {k: s.owner for k, s in sets.items()} == {"HERO": "crusader", "MONSTER": "rat", "CURIO": "chest",
        "DUNGEON": "crypts", "TOWN": "abbey"} and sets["MONSTER"].slot is None
    before = files(saves, view)
    changed = service.apply(service.check_recolour(view.copy_id, view.token, "monsters/rat", TEAL))
    after = files(saves, changed)
    assert [p for p in after if after[p] != before[p]] == ["monsters/rat/anim/rat.png"]
    for call in (lambda: service.check_move(view.copy_id, changed.token, "monsters/rat", "B"),
            lambda: service.check_remove(view.copy_id, changed.token, "monsters/rat")):
        refused(call, "not_a_skin")


def test_image_that_cannot_be_recoloured_is_kept_and_named(ready, monkeypatch):
    from dd_viewer.backend.services.modding import saved_skins as module
    _, _, _, service, view = ready
    real, calls = module.edit_png, []

    def second_fails(raw, edit):
        calls.append(raw)
        if raw == png(6, 6, 91):
            raise ValueError("too large")
        return real(raw, edit)

    monkeypatch.setattr(module, "edit_png", second_fails)
    change = service.check_recolour(view.copy_id, view.token, "heroes/crusader/crusader_E", TEAL)
    assert change.count == 1 and change.warnings == (("NOT_RECOLOURED",
        ("heroes/crusader/crusader_E/anim/crusader.sprite.idle.png",)),)


def test_links_are_not_followed(ready):
    tmp, _, _, service, view = ready
    folder = skin_folder(tmp / "linked")
    (tmp / "secret.png").write_bytes(png(4, 4))
    try:
        (folder / "link.png").symlink_to(tmp / "secret.png")
    except OSError:
        pytest.skip("links need a permission here")
    change = service.check_add(view.copy_id, view.token, folder, "crusader", "H")
    assert dict(change.warnings)["LEFT_OUT"] == ("link.png",) and change.count == 2


def test_shared_animation_is_reported_for_mods_only(ready):
    tmp, _, _, service, view = ready
    for root, is_mod in ((tmp / "game", False), (tmp / "a_mod", True), (tmp / "dlc_mod" / "dlc" / "1", True)):
        hero = root / "heroes" / "crusader"
        folder = skin_folder(hero, "crusader_A")
        for name in ("anim/crusader.sprite.idle.skel", "fx/crusader.fx.skel"):
            (hero / name).parent.mkdir(exist_ok=True)
            (hero / name).write_bytes(skel())
        (hero / "crusader.info.darkest").write_bytes(b"id_index: .index 1\n")     # overhaul mods hold it too
        if is_mod:
            (tmp / root.relative_to(tmp).parts[0] / "project.xml").write_bytes(b"<project/>")
        change = service.check_add(view.copy_id, view.token, folder, "crusader", "H")
        assert dict(change.warnings).get("OWN_ANIMATION") == (("anim/crusader.sprite.idle.skel",) if is_mod else None)
