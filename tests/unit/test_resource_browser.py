"""Resource browser (CR-V2-RES-001 S01/S02): synthetic files only, no game assets."""
import struct
import zlib
from uuid import uuid4
from dd_viewer.backend.services.common.resource_browser import ResourceBrowserService, COMMANDS
from dd_viewer.shared.contracts.query import Query, PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.resource_browser import group_of, resource_address, support_of
from tests.unit.test_catalog import index, put, scope


def png(width, height, shade=0):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xffffffff)
    rows = b"".join(b"\0" + bytes((shade,)) * width for _ in range(height))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 0, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def atlas(*pages):
    return "\n\n".join(f"{p}\nsize: 8,8\nformat: RGBA8888\nfilter: Linear,Linear\nrepeat: none\nbody\n  rotate: false\n"
        "  xy: 0, 0\n  size: 4, 4\n  orig: 4, 4\n  offset: 0, 0\n  index: -1" for p in pages).encode()


def skel(version=b"2.1.27"):
    return bytes((5,)) + b"hash" + bytes((len(version) + 1,)) + version


HERO = b"id_index: .index 1\n"
ICON = png(4, 4, 7)


def fill_base(root):
    put(root, "heroes/crusader/crusader.info.darkest", HERO)
    # Atlas beside the skeleton; texture inside the palette folder, as in the install layout.
    put(root, "heroes/crusader/anim/crusader.sprite.idle.skel", skel())
    put(root, "heroes/crusader/anim/crusader.sprite.idle.atlas", atlas("crusader.sprite.idle.png"))
    put(root, "heroes/crusader/crusader_A/anim/crusader.sprite.idle.png", png(8, 8))
    put(root, "fx/hit/hit.atlas", atlas("hit.png", "hit2.png"))
    put(root, "fx/hit/hit.png", png(8, 8, 1))
    put(root, "fx/lonely/lonely.skel", skel())
    put(root, "fx/old/old.skel", skel(b"3.8.99"))
    put(root, "fx/old/old.atlas", atlas("old.png"))
    put(root, "fx/old/old.png", b"not a png")
    put(root, "panels/icons_equip/trinket/inv_trinket+sun_ring.png", ICON)
    put(root, "audio/general.bank", b"bank")
    put(root, "readme", b"x")


def service(tmp_path):
    def mod(tmp):
        s = scope(tmp / "mod", SourceType.LOCAL_MOD)
        put(s.root, "panels/icons_equip/trinket/inv_trinket+sun_ring.png", png(4, 4, 9))
        put(s.root, "panels/copy.png", ICON)
        # A mod atlas may rely on a texture that only the base game has.
        put(s.root, "fx/hit/hit.atlas", atlas("hit.png"))
        return s
    # index() creates the base folder first, so the extra files are written by the first builder.
    def base_files(tmp):
        fill_base(tmp / "base")
        return mod(tmp)
    store, scopes = index(tmp_path, base_files)
    sources = tuple((s.ref.source_id, label) for s, label in zip(scopes, ("game", "mod")))
    return ResourceBrowserService(store), sources


def listing(svc, sources, text=None, limit=500, source_filter=None, **filters):
    return svc.list(Query("resource.list", "english", source_filter=source_filter, text=text, filters=filters,
        page_request=PageRequest(limit)), sources=sources)


def section(detail, name):
    return next((s for s in detail.sections if s.title_key == "alpha.resource.section." + name), None)


def test_groups_and_support():
    assert [group_of(p) for p in ("a/b.PNG", "a.skel", "a.bank", "x.string_table.xml", "f.fnt", "town.layout.darkest",
        "x.info.darkest", "LICENSE")] == ["IMAGE", "ANIMATION", "MEDIA", "TEXT", "FONT", "LAYOUT", "DATA", "OTHER"]
    assert (support_of("a.png"), support_of("a.atlas"), support_of("a.string_table.xml"), support_of("a.json", True),
        support_of("a.bank")) == ("PREVIEW", "METADATA", "TRANSLATION", "RECORDS", "LIST_ONLY")
    assert set(COMMANDS) == {"resource.list", "resource.get", "resource.gallery"}
    address = resource_address("panels/icons_equip/trinket/inv_trinket+sun ring&x.png", uuid4())
    assert parse_address(address).param("path") == "panels/icons_equip/trinket/inv_trinket+sun ring&x.png"
    assert resource_address("한" * 200) is None


def test_list_filters_counts_and_paging(tmp_path):
    svc, sources = service(tmp_path)
    page = listing(svc, sources).data
    by = {(r.source_label, r.path): r for r in page.rows}
    assert page.files_total == page.total == len(page.rows) and sum(n for _, n in page.counts) == page.total
    assert dict(page.counts)["MEDIA"] == 1 and "heroes" in page.folders and "" in page.folders
    icon = by[("game", "panels/icons_equip/trinket/inv_trinket+sun_ring.png")]
    assert icon.dimensions == (4, 4) and icon.same_path == 1
    # Issues: only what the inventory shows.
    issues = {(r.source_label, r.path): r.issue for r in page.rows if r.issue}
    assert issues == {("game", "fx/hit/hit.atlas"): "PAGE_NOT_FOUND", ("game", "fx/lonely/lonely.skel"): "ATLAS_NOT_FOUND",
        ("game", "fx/old/old.skel"): "UNSUPPORTED_VERSION", ("game", "fx/old/old.png"): "UNREADABLE"}
    assert page.issues_total == 4 and listing(svc, sources, issue=True).data.total == 4
    assert {r.path for r in listing(svc, sources, group="ANIMATION", folder="heroes").data.rows} == {
        "heroes/crusader/anim/crusader.sprite.idle.skel", "heroes/crusader/anim/crusader.sprite.idle.atlas"}
    assert [r.path for r in listing(svc, sources, folder="").data.rows] == ["readme"]
    assert {r.source_label for r in listing(svc, sources, text="SUN_RING").data.rows} == {"game", "mod"}
    # Narrowing to the mod keeps lookups against the base game.
    mod = listing(svc, sources, source_filter=(sources[1][0],)).data
    assert mod.files_total == 3 and mod.issues_total == 0
    second = listing(svc, sources, limit=5, offset=5).data
    assert [r.path for r in second.rows] == [r.path for r in page.rows[5:10]] and second.truncated
    assert listing(svc, ()).data.files_total == 0


def test_list_rejects_bad_input_and_cancels(tmp_path):
    svc, sources = service(tmp_path)
    for bad in ({"group": "X"}, {"offset": -1}, {"issue": 1}, {"folder": 3}):
        assert listing(svc, sources, **bad).status is ResultStatus.ERROR
    assert listing(svc, sources, text="x" * 129).status is ResultStatus.ERROR
    assert svc.list(Query("resource.list", "english"), sources=sources, cancelled=lambda: True).status is ResultStatus.CANCELLED
    assert listing(svc, sources).status is ResultStatus.OK


def test_detail_references(tmp_path):
    svc, sources = service(tmp_path)
    get = lambda path, source=None: svc.detail(path, sources=sources, source_id=source).data
    texture = get("heroes/crusader/crusader_A/anim/crusader.sprite.idle.png")
    assert texture.support == "PREVIEW"
    used = section(texture, "used_by_atlas").links
    assert [parse_address(l.address).param("path") for l in used] == ["heroes/crusader/anim/crusader.sprite.idle.atlas"]
    assert [l.address for l in texture.links] == ["dd1://hero.list?q=crusader"]
    base_atlas = get("fx/hit/hit.atlas")
    assert section(base_atlas, "pages").rows == (("hit.png", "1"), ("hit2.png", "∅"))
    assert section(base_atlas, "pages").note_key == "alpha.resource.note.pages_missing"
    mod_atlas = get("fx/hit/hit.atlas", sources[1][0])
    assert mod_atlas.row.source_label == "mod" and section(mod_atlas, "pages").links[0].label == "fx/hit/hit.png · game"
    assert section(get("fx/lonely/lonely.skel"), "partner").note_key == "alpha.resource.note.partner_missing"
    idle = get("heroes/crusader/anim/crusader.sprite.idle.skel")
    assert ("spine_version", "2.1.27") in section(idle, "file").rows and len(section(idle, "partner").links) == 1


def test_detail_records_duplicates_and_missing(tmp_path):
    svc, sources = service(tmp_path)
    get = lambda path, source=None: svc.detail(path, sources=sources, source_id=source).data
    icon = get("PANELS\\icons_equip/trinket/inv_trinket+sun_ring.png")     # base game preferred, any case/slash
    assert icon.row.source_label == "game" and section(icon, "same_path").rows == (("mod", "≠"),)
    assert [l.label for l in section(icon, "same_content").links] == ["panels/copy.png · mod"]
    assert "dd1://codex.trinket?id=sun_ring" in [l.address for l in icon.links]
    monster = get("monsters/skeleton_defender/skeleton_defender_A/skeleton_defender_A.info.darkest")
    assert monster.support == "RECORDS" and monster.links[0].address.startswith("dd1://monster.list?id=skeleton_defender_A")
    text = get("localization/misc.string_table.xml")
    assert text.support == "TRANSLATION" and [l.address for l in text.links] == ["dd1://tools.resource_manager?area=text"]
    assert svc.detail("nope.png", sources=sources).status is ResultStatus.ERROR
    assert svc.detail("panels/copy.png", sources=sources[:1]).status is ResultStatus.ERROR     # out of scope
    assert svc.detail(None, sources=sources).status is ResultStatus.ERROR


def test_categories():
    from dd_viewer.shared.models.resource_browser import category_of
    for path, menu in (("heroes/a/a.info.darkest", "hero"), ("dlc/5_x/heroes/a/a.png", "hero"), ("upgrades/heroes/a.upgrades.json", "hero"),
            ("raid/camping/a.json", "hero"), ("raid/ai/a.json", "monster"), ("raid/skill_attributes/a.png", ""), ("monsters/m/m_A/fx/a.skel", "monster"), ("curios/a.csv", "curio"),
            ("modes/x/dungeons/c/c.dungeon.json", "dungeon"), ("campaign/quest/a.json", "dungeon"), ("campaign/town/buildings/a/a.png", "hamlet"),
            ("campaign/town_events/a.json", "hamlet"), ("upgrades/building/a.json", "hamlet"), ("shared/buffs/a.json", "codex"),
            ("panels/icons_equip/trinket/a.png", "codex"), ("panels/icons_curio_tracker/a.png", "curio"), ("panels/icons_map/a.png", "dungeon"), ("campaign/provision/a.json", "codex"),
            ("fx/town_abbey_level01/a.png", "hamlet"), ("dlc/x/fx/estate_districts/a.skel", "hamlet"), ("fx/torch/a.png", ""), ("panels/a.png", ""), ("heroes.png", ""), ("fonts/a.fnt", "")):
        assert category_of(path) == menu, path


def test_list_by_category(tmp_path):
    svc, sources = service(tmp_path)
    page = listing(svc, sources).data
    counts = dict(page.categories)
    assert counts["hero"] == sum(r.path.startswith("heroes/") for r in page.rows) and counts["codex"] >= 3
    found = listing(svc, sources, category="hero").data
    assert found.total == counts["hero"] and all(r.path.startswith("heroes/") for r in found.rows) and dict(found.categories) == counts
    assert listing(svc, sources, category="x").status is not ResultStatus.OK
