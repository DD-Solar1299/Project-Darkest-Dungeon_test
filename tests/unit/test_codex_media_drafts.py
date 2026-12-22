"""Codex Settings: narration lines, subtitles, journal pages, sound banks, videos, and saved drafts."""
from dataclasses import replace
import json
import pytest
from dd_viewer.backend.services.common.codex_drafts import CodexDraftService
from dd_viewer.backend.services.modding.codex_template import (CodexTemplateService, DraftError, copy_group, plan, remove_group, rows, set_value)
from dd_viewer.backend.settings.codex_draft_storage import CodexDraftStorage
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.address import parse_address
from dd_viewer.shared.models.codex_draft import DRAFT_BY_ID, Draft, DraftProject
from tests.unit.test_codex_library import opened, setup

NARRATION, SUBTITLE, JOURNAL, SOUND, VIDEO = (DRAFT_BY_ID[k] for k in ("narration", "subtitle", "journal", "sound", "video"))
KNOWN = (("narration", ("kill_monster",)), ("event", ("/vo/ruin",)), ("subtitle", ("vo_ruin",)), ("journal", ("0", "1")),
    ("journal_drop", ("0", "1", "2")), ("video", ("video/intro.ogv",)))
GUID = "{6b72a619-f8a8-42b9-b592-82531b997f14}"
BANK, OGV, PNG = b"RIFF\x10\0\0\0FEV FMT ", b"OggS\0\2data", b"\x89PNG\r\n\x1a\nrest"


def codes(result, level=None):
    return [f.code for f in result.findings if level in (None, f.level)]


def content(result, path):
    return next(f.content for f in result.files if f.path == path)


def made(*drafts, known=KNOWN):
    return plan(drafts, mod_id="mm", known=known)


def simple(kind, data_id, **more):
    return Draft(kind.type_id, json.dumps({"id": data_id}), **more)


def line(event, situation="kill_monster", **values):
    text = json.loads(NARRATION.template)
    text["id"] = situation
    text["audio_events"][0].update(audio_event=event, **values)
    return json.dumps(text)


def sound(name="my_voice", event="event:/vo/my/line_01", guid=GUID, when="campaign", **more):
    return Draft("sound", json.dumps({"id": name, "load_when": when, "event_guid_overrides": [{"event_id": event, "guid_override": guid}]}), **more)


def service(tmp_path):
    store, scopes, catalog, allowed = setup(tmp_path)
    drafts = CodexDraftService(store)
    def read(scope, **filters):
        return drafts.read(Query("codex." + scope, "english", filters=filters), allowed_sources=allowed, scopes=scopes, cancelled=lambda: False)
    return read, catalog, allowed


def test_records_are_read_as_drafts(tmp_path):
    read, _, _ = service(tmp_path)
    ids = lambda type_id: [i.data_id for i in read("choices", type=type_id).data.items]
    assert ids("narration") == ["combat_start"] and "vo_ruin" in ids("subtitle") and ids("journal") == ["0", "1", "10"]
    assert ids("video") == ["video/intro.ogv"] and ids("sound") == []
    known = dict(read("choices", type="journal").data.known)
    assert known["journal_drop"] == ("0", "1") and "/vo/ruin" in known["event"] and known["narration"] == ("combat_start",)
    # One line is the sample; copying the rest would say every line of the game twice as often.
    base = read("record", type="narration", id="combat_start").data
    assert [e["audio_event"] for e in json.loads(base.text)["audio_events"]] == ["/vo/ruin"]
    names = {lang: (name, text) for lang, name, text in read("record", type="subtitle", id="vo_ruin").data.names}
    assert names["english"] == ("", "Ruin has come\nto our family.")
    names = {lang: (name, text) for lang, name, text in read("record", type="journal", id="0").data.names}
    assert names["english"] == ("First", "Dear reader")
    assert read("record", type="video", id="video/intro.ogv").data.path == "video/intro.ogv"
    for type_id, data_id in (("journal", "99"), ("sound", "x"), ("subtitle", "vo_none")):
        assert read("record", type=type_id, id=data_id).status is not ResultStatus.OK


def test_detail_buttons_open_the_right_type(tmp_path):
    _, catalog, allowed = service(tmp_path)
    for category, data_id, expected in (("narration", "entry:combat_start", ("narration", "combat_start")), ("narration", "line:vo_ruin", ("subtitle", "vo_ruin")),
            ("journal", "0", ("journal", "0")), ("media", "video/intro.ogv", ("video", "video/intro.ogv"))):
        _, sections = opened(catalog, allowed, category, data_id)
        params = dict(parse_address(sections["make_mod"].links[0].address).params)
        assert (params["type"], params["id"]) == expected
    assert "make_mod" not in opened(catalog, allowed, "media", "audio/town.bank")[1]


def test_narration_adds_lines():
    text = line("/vo/ruin", filter="plot_4")
    text = copy_group(NARRATION, text, ("audio_events", 0, "chance"))
    text = set_value(NARRATION, text, ("audio_events", 1, "audio_event"), "/vo/my/line_01")
    result = made(Draft("narration", text, "kill_monster", line("/vo/ruin")), sound(attachment=""))
    assert result.ok and "adds_lines" in codes(result) and "redefines" not in codes(result)
    assert "unknown_reference" not in codes(result)            # the bank in this mod brings the second event
    data = json.loads(content(result, "audio/mm.narration.json"))
    assert data["filters"] == ["plot_4"] and [e["audio_event"] for e in data["entries"][0]["audio_events"]] == ["/vo/ruin", "/vo/my/line_01"]
    assert made(Draft("narration", line("/vo/ruin"))).ok        # adding to a known situation from the blank sample
    assert {"unknown_situation", "unknown_reference"} <= set(codes(made(Draft("narration", line("/vo/none", "odd"))), "warning"))
    assert codes(made(Draft("narration", line("/vo/ruin"), "kill_monster", line("/vo/ruin"))), "error") == ["no_change"]
    empty = json.dumps({"id": "kill_monster", "audio_events": []})
    assert "no_lines" in codes(made(Draft("narration", empty)), "error")


def test_groups():
    text = line("/vo/ruin")
    twice = copy_group(NARRATION, text, ("audio_events", 0, "tags"))
    assert len([p for p, _ in rows(NARRATION, twice) if p[-1] == "chance"]) == 3
    assert json.loads(remove_group(NARRATION, twice, ("audio_events", 1, "chance"))) == json.loads(text)
    with pytest.raises(DraftError):
        remove_group(NARRATION, text, ("audio_events", 0, "chance"))
    for path in (("id",), ()):
        with pytest.raises(DraftError):
            copy_group(NARRATION, text, path)
    effect = DRAFT_BY_ID["effect"]
    with pytest.raises(DraftError):
        copy_group(effect, effect.template, ("name", 0))


def test_subtitles_and_journal_are_texts_only():
    old = (("english", "", "Ruin has come\nto our family."),)
    kept = simple(SUBTITLE, "vo_ruin", original_id="vo_ruin", original_text='{"id": "vo_ruin"}', original_names=old)
    result = made(replace(kept, names=(("english", "", "Ruin!\n\nIt came.\nAgain."),)))
    table = content(result, "localization/mm.string_table.xml")
    assert result.ok and [f"str_vo_ruin_{i}" in table for i in range(4)] == [True, True, True, False] and "It came." in table
    assert [f.path for f in result.files] == ["project.xml", "localization/mm.string_table.xml"]
    # Fewer lines would leave the old last line in the game.
    assert "subtitle_parts" in codes(made(replace(kept, names=(("english", "", "One"),))), "error")
    assert "no_change" in codes(made(kept), "error")
    assert "no_text" in codes(made(simple(SUBTITLE, "vo_new")), "error")
    assert "invalid_id" in codes(made(simple(SUBTITLE, "new", names=(("english", "", "x"),))), "error")
    page = simple(JOURNAL, "2", names=(("koreana", "제목", "본문"),))
    result = made(page)
    assert result.ok and "not_dropped" not in codes(result) and 'id="journal_page_text_2"' in content(result, "localization/mm.string_table.xml")
    assert "not_dropped" in codes(made(replace(page, text='{"id": "7"}')), "warning")
    assert "used_id" in codes(made(replace(page, text='{"id": "1"}')), "error")
    assert "invalid_id" in codes(made(replace(page, text='{"id": "x"}')), "error")


def test_sound_bank_files(tmp_path):
    bank = tmp_path / "Built.bank"
    bank.write_bytes(BANK)
    result = made(sound(attachment=str(bank)))
    assert result.ok and result.attachments == ((str(bank), "audio/secondary_banks/my_voice.bank"),) and "needs_icon" not in codes(result)
    assert json.loads(content(result, "audio/my_voice.campaign.load_order.json")) == {"load_order": ["secondary_banks/my_voice.bank"]}
    assert json.loads(content(result, "audio/my_voice.campaign.guid_overrides.json")) == {
        "event_guid_overrides": [{"event_id": "event:/vo/my/line_01", "guid_override": GUID}]}
    done = CodexTemplateService().write(result, tmp_path / "made")["result"]
    assert (tmp_path / "made/audio/secondary_banks/my_voice.bank").read_bytes() == BANK and done["borrowed_art"] == ["audio/secondary_banks/my_voice.bank"]
    without = made(sound())
    assert without.ok and "needs_icon" in codes(without)
    for bad in (sound(guid=""), sound(event="/vo/x"), sound(event="event:/vo/")):
        assert codes(made(bad), "error") == ["event_guid"]
    assert codes(made(sound(when="../x")), "error") == ["load_when"]
    assert "invalid_id" in codes(made(sound("../x")), "error")
    bank.unlink()
    assert CodexTemplateService().write(result, tmp_path / "again") == {"refused": "attachment_missing"}
    assert not (tmp_path / "again").exists()


def test_video_and_picture_attachments(tmp_path):
    video, icon = tmp_path / "a.ogv", tmp_path / "i.png"
    video.write_bytes(OGV)
    icon.write_bytes(PNG)
    same = simple(VIDEO, "video/intro.ogv", original_id="video/intro.ogv", original_text='{"id": "video/intro.ogv"}')
    result = made(replace(same, attachment=str(video)))
    assert result.ok and result.attachments == ((str(video), "video/intro.ogv"),) and "replaces_file" in codes(result)
    assert "no_change" in codes(made(same), "error")
    assert made(simple(VIDEO, "video/new.ogv", attachment=str(video))).ok
    for bad in ("video/../x.ogv", "x.ogv", "video/a.bik"):
        assert "invalid_id" in codes(made(simple(VIDEO, bad, attachment=str(video))), "error")
    trinket = DRAFT_BY_ID["trinket"]
    ring = Draft("trinket", set_value(trinket, trinket.template, ("id",), "ring"), names=(("english", "Ring", ""),))
    result = made(replace(ring, attachment=str(icon)))
    assert result.attachments == ((str(icon), "panels/icons_equip/trinket/inv_trinket+ring.png"),) and "needs_icon" not in codes(result)
    fake = tmp_path / "fake.png"
    fake.write_bytes(b"text")
    for path in (video, fake, tmp_path / "none.png", "relative.png"):
        assert "attachment" in codes(made(replace(ring, attachment=str(path))), "error")
    buff = DRAFT_BY_ID["buff"]
    assert "attachment" in codes(made(Draft("buff", set_value(buff, buff.template, ("id",), "b"), attachment=str(icon))), "error")


def project(name="work"):
    draft = Draft("journal", '{"id": "2"}', names=(("koreana", "제목", "한 줄\n두 줄"),), attachment="")
    return DraftProject(name, "my_mod", "내 모드", (draft,), replace(draft, text='{"id": "3"}', original_names=(("english", "a", "b"),)))


def test_saved_drafts_survive_a_restart(tmp_path):
    storage = CodexDraftStorage(tmp_path)
    saved = storage.save(project("  my   work "))
    assert saved.name == "my work" and CodexDraftStorage(tmp_path).list() == (saved,)
    assert replace(saved, name="work", saved_at="") == project()
    storage.save(replace(project("my work"), title="둘째"))
    assert [p.title for p in CodexDraftStorage(tmp_path).list()] == ["둘째"]
    storage.delete("my work")
    assert CodexDraftStorage(tmp_path).list() == ()
    for bad in ("", " ", "x" * 81):
        with pytest.raises(ValueError):
            storage.save(project(bad))
    memory = CodexDraftStorage()
    memory.save(project())
    assert not memory.persistent and len(memory.list()) == 1


@pytest.mark.parametrize("text", ["{", "[]", '{"schema": 9, "projects": []}', '{"schema": 1, "projects": [{"name": "a"}]}'])
def test_unreadable_saves_are_kept_aside(tmp_path, text):
    (tmp_path / "codex_drafts.json").write_text(text, encoding="utf-8")
    storage = CodexDraftStorage(tmp_path)
    assert storage.load_failed and storage.list() == ()
    storage.save(project())
    assert [p.read_text(encoding="utf-8") for p in tmp_path.glob("codex_drafts.unreadable-*.json")] == [text]
    assert len(CodexDraftStorage(tmp_path).list()) == 1


def test_nothing_is_called_missing_when_no_data_is_registered():
    page = simple(JOURNAL, "7", names=(("english", "T", "x"),))
    result = made(page, Draft("narration", line("/vo/ruin")), known=())
    assert result.ok and "unchecked" in codes(result, "info") and not {"not_dropped", "unknown_situation", "unknown_reference"} & set(codes(result))
