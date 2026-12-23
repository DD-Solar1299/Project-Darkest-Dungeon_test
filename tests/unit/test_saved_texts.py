import pytest
from dd_viewer.backend.localization.loc2 import table_entries
from dd_viewer.backend.localization.xml_edit import new_table, with_texts
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.services.modding.saved_texts import SavedTextService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage

TABLE = ('\ufeff<?xml version="1.0" encoding="utf-8"?>\r\n<root>\r\n\t<!-- <entry id="a">no</entry> -->\r\n\t<language id="English">\r\n'
    '\t\t<entry id="a"><![CDATA[one <b> %d]]></entry>\r\n\t\t<entry id="bark">x &amp; y</entry>\r\n\t\t<entry id="bark"><![CDATA[z]]></entry>\r\n'
    '\t</language>\r\n\t<language id="koreana">\r\n\t\t<entry id="a"><![CDATA[하나]]></entry>\r\n\t\t<entry id="none"/>\r\n\t</language>\r\n</root>\r\n').encode()


def test_xml_edit_keeps_other_bytes():
    assert with_texts(TABLE, "koreana", "a", ["둘"]) == TABLE.replace("하나".encode(), "둘".encode())
    more = with_texts(TABLE, "english", "bark", ["1", "2", "3 ]]> &"])
    assert [t for k, t in table_entries(more)["english"] if k == "bark"] == ["1", "2", "3 ]]> &"]
    assert b'<entry id="none"/>' in more and more.startswith(b"\xef\xbb\xbf") and b'>no</entry> -->' in more
    assert dict(table_entries(with_texts(TABLE, "koreana", "none", ["now"]))["koreana"])["none"] == "now"
    gone = with_texts(TABLE, "english", "bark", [])
    assert b"bark" not in gone and with_texts(gone, "english", "bark", []) == gone
    french = table_entries(with_texts(TABLE, "french", 'k"1', ["un"]))
    assert french["french"] == [('k"1', "un")] and french["english"] == table_entries(TABLE)["english"]
    assert table_entries(new_table("koreana", "a&b", ["x\ny"])) == {"koreana": [("a&b", "x\ny")]}
    with pytest.raises(ValueError):
        with_texts(b"<root>", "koreana", "a", ["x"])


def test_saved_texts(tmp_path):
    resources = SavedResourceService(FileWorkspaceSaveStorage(tmp_path))
    service = SavedTextService(resources)
    # A new book: a repeating key takes all of its texts along.
    change = service.check_set(None, None, "Koreana", "bark", 1, "둘째", others=("가", "나", "다"), title="My Mod")
    view = service.apply(change)
    assert change.path == "localization/my_mod_text.string_table.xml"
    assert [(t.language, t.key, t.texts) for t in service.texts(view.copy_id)] == [("koreana", "bark", ("가", "둘째", "다"))]
    # Another key joins the same file; a lost value mark is reported.
    change = service.check_set(view.copy_id, view.token, "koreana", "a", 0, "없음", reference="%d gold")
    assert change.path.endswith("my_mod_text.string_table.xml") and change.warnings == ("TOKENS",)
    view = service.apply(change)
    with pytest.raises(Refused) as same:
        service.check_set(view.copy_id, view.token, "koreana", "a", 0, "없음")
    assert same.value.reason == "same_content"
    view = service.apply(service.check_set(view.copy_id, view.token, "koreana", "bark", 0, "첫째"))
    assert {t.key: t.texts for t in service.texts(view.copy_id)} == {"bark": ("첫째", "둘째", "다"), "a": ("없음",)}
    with pytest.raises(Refused) as stale:
        service.check_set(view.copy_id, change.token, "koreana", "a", 0, "x")
    assert stale.value.reason == "changed"
    view = service.apply(service.check_reset(view.copy_id, view.token, "koreana", "bark"))
    view = service.apply(service.check_reset(view.copy_id, view.token, "koreana", "a"))
    assert not service.texts(view.copy_id) and not any("localization" in f.path for f in view.files)
    with pytest.raises(Refused):
        service.check_reset(view.copy_id, view.token, "koreana", "a")
