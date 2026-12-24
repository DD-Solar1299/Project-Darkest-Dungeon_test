"""Animation sets and skill effects (CR-V2-RES-001 R004): synthetic files only."""
import pytest
from uuid import uuid4
from dd_viewer.backend.parser.animations import holds_name, rename_pages, skill_effects, write_effect
from dd_viewer.backend.resources.metadata import atlas_pages
from dd_viewer.backend.services.modding.saved_animations import SavedAnimationService
from dd_viewer.shared.models.game_animations import AnimationSet, SetFiles, actor_of, set_name
from tests.unit.test_resource_browser import atlas, png, skel
from tests.unit.test_saved_resources import make, refused

ART = (b'// combat_skill: .id "no"\r\nweapon: .name "w" .fx "x"\r\ncombat_skill: .id "smite" .icon "one" .anim "attack" .fx "smite" .targchestfx "blood"\r\n'
    b"combat_skill: .id heal\t.anim cast .targfx  glow .extra 1 2 // .fx no\r\n")


def test_skill_effects():
    assert skill_effects(ART) == (("smite", "attack", (("fx", "smite"), ("targchestfx", "blood"))), ("heal", "cast", (("targfx", "glow"),)))
    assert write_effect(ART, "smite", "fx", "new") == ART.replace(b'.fx "smite"', b'.fx "new"')
    assert write_effect(ART, "smite", "fx", "") == ART.replace(b' .fx "smite"', b"")
    assert write_effect(ART, "heal", "targfx", "") == ART.replace(b" .targfx  glow", b"")
    assert write_effect(ART, "heal", "targheadfx", "new") == ART.replace(b".id heal", b".id heal .targheadfx new")
    assert write_effect(ART, "smite", "targfx", "new") == ART.replace(b'.id "smite"', b'.id "smite" .targfx "new"')
    monster = b'commonfx: .deathfx death_medium\nskill: .id "stab" .anim "attack" .fx "stabby"\nriposte_skill: .id "back" .anim "a"\n'
    assert skill_effects(monster) == (("stab", "attack", (("fx", "stabby"),)), ("back", "a", ()))
    assert write_effect(monster, "stab", "fx", "new") == monster.replace(b"stabby", b"new")
    for skill, field, name in (("none", "fx", "a"), ("smite", "anim", "a"), ("smite", "fx", 'a" b'), ("heal", "fx", "")):
        with pytest.raises(ValueError):
            write_effect(ART, skill, field, name)
    assert actor_of("dlc/x/heroes/Abc/fx/a.skel") == "dlc/x/heroes/abc" and actor_of("fx/a.skel") == ""
    assert set_name("heroes/a/fx/a.sprite.smite.skel") == "smite" and set_name("fx/hit.skel") == "hit"


def test_rename_pages():
    raw = atlas("a.png", "b.png")
    out = rename_pages(raw, ["b.png", "c.png"])
    assert [p.name for p in atlas_pages(out)] == ["b.png", "c.png"] and [p.regions for p in atlas_pages(out)] == [p.regions for p in atlas_pages(raw)]
    with pytest.raises(ValueError):
        rename_pages(raw, ["only.png"])
    assert holds_name(b"\x01\x05idle\x02", "idle") and not holds_name(b"idle", "idle")


def test_replace_and_effect(tmp_path):
    _, resources, copy_id = make(tmp_path)[:3]
    service = SavedAnimationService(resources)
    token = resources.open(copy_id).token
    count = len(resources.load(copy_id).files)
    stem = "heroes/a/anim/a.sprite.idle"
    skins = ("heroes/a/a_A/anim/a.sprite.idle.png", "heroes/a/a_B/anim/a.sprite.idle.png")
    target = AnimationSet(uuid4(), "m", stem + ".skel", stem + ".atlas", (("a.sprite.idle.png", skins),), "2.1.27")
    old = SetFiles(stem + ".skel", skel() + b"\x05idle", atlas("a.sprite.idle.png"), (("a.sprite.idle.png", png(8, 8)),))
    new = SetFiles("x/new.skel", skel(b"2.1.08"), atlas("n.png", "n2.png"), (("n.png", png(8, 8, 3)), ("n2.png", png(4, 4, 3))))
    change = service.check_replace(copy_id, token, target, old, new)
    assert dict(change.warnings) == {"MANY_SKINS": "2", "SPINE_VERSION": "2.1.27 → 2.1.08", "NAME_MISSING": "idle", "RIGHTS": "",
        "PAGE_SIZE": dict(change.warnings).get("PAGE_SIZE")}
    view = service.apply(change)
    files = {f.path: f.content for f in resources.load(copy_id).files}
    extra = "heroes/a/a_A/anim/a.sprite.idle2.png"
    assert files[stem + ".skel"] == new.skel_raw and files[skins[0]] == files[skins[1]] == png(8, 8, 3) and files[extra] == png(4, 4, 3)
    assert [p.name for p in atlas_pages(files[stem + ".atlas"])] == ["a.sprite.idle.png", "a.sprite.idle2.png"]
    refused(lambda: service.check_replace(copy_id, view.token, target, old, new), "same_content")
    refused(lambda: service.check_replace(copy_id, token, target, old, new), "changed")
    refused(lambda: service.check_replace(copy_id, view.token, target, old, SetFiles("x", b"", b"bad", ())), "bad_set")
    view = service.apply(service.check_reset(copy_id, view.token, "idle", (stem + ".skel", stem + ".atlas", *skins, extra)))
    assert len(resources.load(copy_id).files) == count
    # an effect of another actor comes with its files
    art = "heroes/a/a.art.darkest"
    change = service.check_effect(copy_id, view.token, art, ART, "smite", "fx", "glow_2", SetFiles("heroes/b/fx/b.sprite.glow.skel", *(
        skel(), atlas("b.sprite.glow.png"), (("b.sprite.glow.png", png(8, 8)),))))
    assert ("OTHER_NAME", "glow → glow_2") in change.warnings
    view = service.apply(change)
    files = {f.path: f.content for f in resources.load(copy_id).files}
    assert {f"heroes/a/fx/a.sprite.glow_2.{e}" for e in ("skel", "atlas", "png")} <= set(files)
    assert service.arts(copy_id) == {art: (art, ART.replace(b'.fx "smite"', b'.fx "glow_2"'))}
    refused(lambda: service.check_effect(copy_id, view.token, art, ART, "smite", "fx", "x"), "changed")
    refused(lambda: service.check_effect(copy_id, view.token, art, files[art], "smite", "fx", "a b"), "bad_effect")
    refused(lambda: service.check_effect(copy_id, view.token, art, files[art], "smite", "fx", "glow_2"), "same_content")


def test_from_pc(tmp_path):
    (tmp_path / "n.skel").write_bytes(skel())
    refused(lambda: SavedAnimationService.from_pc(tmp_path / "n.skel"), "unreadable")
    (tmp_path / "n.atlas").write_bytes(atlas("n.png"))
    (tmp_path / "n.png").write_bytes(png(8, 8))
    found = SavedAnimationService.from_pc(tmp_path / "n.skel")
    assert found.pages == (("n.png", png(8, 8)),) and found.skel == "n.skel"
    (tmp_path / "n.atlas").write_bytes(b"")
    refused(lambda: SavedAnimationService.from_pc(tmp_path / "n.skel"), "bad_set")
