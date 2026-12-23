"""Translation tool table (REQ-LOC-001 LOC-006/009/021/026): synthetic string tables only."""
from dd_viewer.shared.contracts.query import Query, PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.backend.services.common.translation import TranslationService, row_status, key_link, COMMANDS
from tests.unit.test_catalog import index, put, base_fixture

LOC = '''<?xml version="1.0" encoding="UTF-8"?>
<root><language id="english">
<entry id="str_monstername_skeleton_defender_A"><![CDATA[Bone Defender]]></entry>
<entry id="skill_desc"><![CDATA[Deals %d damage {colour_start|red}now{colour_end}]]></entry>
<entry id="only_en"><![CDATA[Untranslated line]]></entry>
<entry id="bark"><![CDATA[First]]></entry>
<entry id="bark"><![CDATA[Second]]></entry>
<entry id="same"><![CDATA[Crusader]]></entry>
<entry id="blank"><![CDATA[Something]]></entry>
</language><language id="koreana">
<entry id="str_monstername_skeleton_defender_A"><![CDATA[해골 방패병]]></entry>
<entry id="skill_desc"><![CDATA[피해 {colour_start|red}즉시{colour_end}]]></entry>
<entry id="bark"><![CDATA[첫째]]></entry>
<entry id="bark"><![CDATA[둘째]]></entry>
<entry id="same"><![CDATA[Crusader]]></entry>
<entry id="blank"><![CDATA[ ]]></entry>
<entry id="only_ko"><![CDATA[추가]]></entry>
</language></root>'''.encode()


def test_row_status_rules():
    assert row_status(None, "x", False) == "EXTRA"
    assert row_status("x", None, False) == "MISSING"
    assert row_status("%d hp", "체력", False) == "TOKENS"
    assert row_status("a {colour_start|red}b", "가 {colour_start|red}나", False) == "TOKENS"   # unbalanced
    assert row_status("Text", " ", False) == "EMPTY"
    assert row_status("Crusader", "Crusader", False) == "SAME"
    assert row_status("100", "100", False) == "OK"
    assert row_status("%s %d", "%s %d", False) == "OK"          # tokens only: nothing to translate
    assert row_status("%s if {colour_start|a}X{colour_end}", "{colour_start|a}엑스{colour_end}이면 %s", False) == "OK"
    assert row_status("a", "가", True) == "MULTI"
    assert set(COMMANDS) == {"translation.table", "loc.resolve"}


def _service(tmp_path):
    def loc(tmp):
        from tests.unit.test_catalog import scope
        from dd_viewer.shared.models.identity import SourceType
        s = scope(tmp / "loc", SourceType.LOCAL_MOD)
        put(s.root, "localization/test.string_table.xml", LOC)
        return s
    store, scopes = index(tmp_path, loc)
    return TranslationService(store), scopes


def test_table_pairs_statuses_filters_and_links(tmp_path):
    service, scopes = _service(tmp_path)
    mod = scopes[1].ref.source_id
    run = lambda **f: service.table(Query("translation", "koreana", text=f.pop("text", None), filters=f,
        page_request=PageRequest(50)), sources=((mod, "mod"),)).data
    page = run(source_language="english")
    by = {(r.key, r.occurrence): r for r in page.rows}
    assert by[("str_monstername_skeleton_defender_A", 0)].status == "OK"
    assert by[("skill_desc", 0)].status == "TOKENS"
    assert by[("only_en", 0)].status == "MISSING" and by[("only_en", 0)].target_text == ""
    assert by[("only_ko", 0)].status == "EXTRA"
    assert (by[("bark", 0)].target_text, by[("bark", 1)].target_text, by[("bark", 1)].status) == ("첫째", "둘째", "MULTI")
    assert by[("same", 0)].status == "SAME" and by[("blank", 0)].status == "EMPTY"
    counts = dict(page.counts)
    assert counts == {"MISSING": 1, "EXTRA": 1, "TOKENS": 1, "EMPTY": 1, "SAME": 1, "MULTI": 2, "OK": 1}
    assert page.translated == (4, 7) and page.keys_total == 7
    assert "koreana" in page.languages and "english" in page.languages
    # Viewer link only for keys whose record exists (base fixture has skeleton_defender_A).
    link = by[("str_monstername_skeleton_defender_A", 0)].link
    assert link is not None and link.address.startswith("dd1://monster.list?id=skeleton_defender_A")
    assert by[("skill_desc", 0)].link is None
    assert [r.key for r in run(status="UNTRANSLATED").rows] == ["only_en", "same", "blank"]
    assert [r.key for r in run(status="TOKENS").rows] == ["skill_desc"]
    assert {r.key for r in run(text="방패").rows} == {"str_monstername_skeleton_defender_A"}
    paged = service.table(Query("translation", "koreana", filters={"offset": 2}, page_request=PageRequest(3)),
        sources=((mod, "mod"),)).data
    assert len(paged.rows) == 3 and paged.offset == 2 and paged.truncated and paged.total == 8


def test_table_rejects_bad_input(tmp_path):
    service, scopes = _service(tmp_path)
    src = ((scopes[1].ref.source_id, "mod"),)
    assert service.table(Query("translation", "english"), sources=src).status is ResultStatus.ERROR
    assert service.table(Query("translation", "koreana", filters={"status": "BAD"}), sources=src).status is ResultStatus.ERROR
    assert service.table(Query("translation", "koreana", filters={"offset": -1}), sources=src).status is ResultStatus.ERROR
    empty = service.table(Query("translation", "koreana"), sources=()).data
    assert empty.rows == () and empty.total == 0


def test_key_link_patterns():
    known = {"trinket": {"sun_ring"}, "curio": {"crate"}, "hero": {"crusader"}}
    assert key_link("str_inventory_title_trinketsun_ring", known).address.startswith("dd1://codex.trinket?id=sun_ring")
    assert key_link("str_curio_content_crate", known).address.startswith("dd1://curio.list?id=crate")
    assert key_link("hero_class_name_crusader", known).address == "dd1://hero.list?q=crusader"
    assert key_link("str_curio_title_unknown", known) is None
