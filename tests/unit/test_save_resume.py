"""SCN-RESUME: DSON decoding and read-only summary, synthetic saves only (tmp_path)."""
import json
import os
import pytest
from tests.unit._dson_writer import encode, I, F, B, S, IV, FILE
from dd_viewer.backend.save.dson import DsonError, Opaque, decode, load, string_hash
from dd_viewer.backend.services.common.resume import ResumeService, MISSION_EVENT_RTTI
from dd_viewer.backend.settings.resume_notes_storage import FileResumeNotesStorage
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.resume import ResumeNotes


def hero(name, cls, hp, stress, status=1, quirks=None):
    return {"hero_file_data": FILE({"base_root": {
        "roster.status": I(status), "heroClass": I(string_hash(cls)), "resolveXp": I(12), "m_Stress": F(stress),
        "actor": {"name": S(name), "current_hp": F(hp)},
        "quirks": quirks or {"fear_of_beasts": {"is_locked": B(False)}, "quick_reflexes": {"is_locked": B(True)}}}})}


def roster():
    return encode({"base_root": {"dismissed_hero_count": I(0), "heroes": {
        "1": hero("Reynauld", "crusader", 33.0, 12.0),
        "2": hero("Dismas", "highwayman", 20.0, 85.0, status=0),
        "3": hero("Stranger", "some_mod_class", 10.0, 0.0, status=0)},
        "last_party": {"last_party_guids": IV([1])}}})


def estate():
    return encode({"base_root": {"wallet": {"0": {"amount": I(4250), "type": S("gold")},
                                            "1": {"amount": I(3), "type": S("bust")}}}})


def campaign():
    return encode({"base_root": {"total_weeks": I(17), "chapters": {"0": {
        "0": {"rtti": I(MISSION_EVENT_RTTI), "dungeon_type": I(string_hash("weald")), "difficulty": I(1),
              "length": I(2), "start": B(True), "success": B(False), "heroes": {}},
        "1": {"rtti": I(MISSION_EVENT_RTTI), "dungeon_type": I(string_hash("weald")), "difficulty": I(1),
              "length": I(2), "start": B(False), "success": B(True),
              "heroes": {"0": {"name": S("Reynauld"), "died": B(False)}, "1": {"name": S("Paras"), "died": B(True)}}},
        "2": {"rtti": I(-1), "x": I(0)}}}}})


def write_profile(folder, **files):
    folder.mkdir()
    for name, data in files.items():
        (folder / name).write_bytes(data)
    return folder


def test_string_hash_is_signed_32bit():
    assert string_hash("") == 0 and string_hash("a") == 97
    assert -2**31 <= string_hash("base_root" * 20) < 2**31


def test_decode_round_trip_types_and_embedded_file():
    doc = decode(roster())
    base = doc["base_root"]
    h = base["heroes"]["1"]["hero_file_data"]["base_root"]
    assert h["actor"]["name"] == "Reynauld" and h["m_Stress"] == pytest.approx(12.0)
    assert h["actor"]["current_hp"] == pytest.approx(33.0) and h["roster.status"] == 1
    assert h["quirks"]["quick_reflexes"]["is_locked"] is True
    assert base["last_party"]["last_party_guids"] == [1]


def test_decode_rejects_bad_data_and_keeps_unknown_bytes_opaque():
    with pytest.raises(DsonError):
        decode(b"\x01\xb1\x00\x00" + b"\0" * 10)
    with pytest.raises(DsonError):
        load(b"not a save")
    with pytest.raises(DsonError):
        decode(estate().replace(b"wallet\0", b"wallex\0"))  # name no longer matches its hash
    weird = decode(encode({"base_root": {"blob": ("str", "x"), "n": I(1)}}))
    assert weird["base_root"]["blob"] == "x"
    assert isinstance(decode(encode({"base_root": {"v": ("ivec", [1, 2])}}))["base_root"]["v"], Opaque)
    assert load(json.dumps({"base_root": {"a": 1}}).encode()) == {"base_root": {"a": 1}}


def test_resume_summary_reads_known_values_and_marks_unknowns(tmp_path):
    folder = write_profile(tmp_path / "profile_0", **{"persist.roster.json": roster(), "persist.estate.json": estate(),
                                                       "persist.campaign_log.json": campaign()})
    before = {p.name: (p.stat().st_mtime_ns, p.read_bytes()) for p in folder.iterdir()}
    result = ResumeService().read(folder)
    assert result.status is ResultStatus.OK
    s = result.data
    assert [h.name for h in s.heroes] == ["Reynauld", "Dismas", "Stranger"]  # last party first
    first, second, third = s.heroes
    assert first.in_last_party and first.hero_class == "crusader" and first.status == "squad"
    assert second.stress == pytest.approx(85.0) and second.status == "available"
    assert third.hero_class is None and third.class_hash == string_hash("some_mod_class")  # no guessing
    assert {q.quirk_id: q.locked for q in first.quirks} == {"fear_of_beasts": False, "quick_reflexes": True}
    assert s.resources == (("gold", 4250), ("bust", 3)) and s.weeks == 17
    m = s.last_mission
    assert m.dungeon == "weald" and m.success is True and m.heroes == (("Reynauld", False), ("Paras", True))
    assert all(f.state == "read" and f.modified for f in s.files)
    after = {p.name: (p.stat().st_mtime_ns, p.read_bytes()) for p in folder.iterdir()}
    assert after == before and sorted(before) == sorted(p.name for p in folder.iterdir())  # untouched


def test_resume_partial_missing_and_error_cases(tmp_path):
    folder = write_profile(tmp_path / "p", **{"persist.estate.json": estate(), "persist.roster.json": b"garbage"})
    result = ResumeService().read(folder)
    assert result.status is ResultStatus.PARTIAL and result.data.heroes is None and result.data.weeks is None
    states = {f.name: f.state for f in result.data.files}
    assert states == {"persist.roster.json": "unreadable", "persist.estate.json": "read",
                      "persist.campaign_log.json": "missing"}
    assert {w.message_key for w in result.warnings} == {"resume.file_unreadable", "resume.file_missing"}
    empty = ResumeService().read(write_profile(tmp_path / "e"))
    assert empty.status is ResultStatus.ERROR and empty.errors[0].message_key == "resume.no_save_files"
    assert ResumeService().read(tmp_path / "nope").errors[0].message_key == "resume.folder_invalid"
    assert ResumeService().read("relative").status is ResultStatus.ERROR


@pytest.mark.skipif(os.name == "nt", reason="symlink creation needs privileges on Windows")
def test_resume_refuses_linked_files(tmp_path):
    folder = write_profile(tmp_path / "p", **{"persist.estate.json": estate()})
    (tmp_path / "elsewhere.json").write_bytes(roster())
    (folder / "persist.roster.json").symlink_to(tmp_path / "elsewhere.json")
    states = {f.name: f.state for f in ResumeService().read(folder).data.files}
    assert states["persist.roster.json"] == "unreadable"


def test_notes_persist_in_app_data_only(tmp_path):
    app, save = tmp_path / "app", write_profile(tmp_path / "save", **{"persist.estate.json": estate()})
    service = ResumeService(FileResumeNotesStorage(app))
    assert service.persistent
    notes = service.notes().data
    assert service.update_notes(save_folder=str(save), stress_threshold=50, note="buy torches",
                                hero_notes=notes.with_hero_note(1, "keep for crypts")).status is ResultStatus.OK
    assert service.update_notes(stress_threshold=999).status is ResultStatus.ERROR
    again = FileResumeNotesStorage(app).load()
    assert again.note == "buy torches" and again.hero_note(1) == "keep for crypts" and again.stress_threshold == 50
    assert [p.name for p in save.iterdir()] == ["persist.estate.json"]
    with pytest.raises(ValueError):
        ResumeNotes(hero_notes=((1, "a"), (1, "b")))
    assert ResumeNotes(hero_notes=((1, "a"),)).with_hero_note(1, "") == ()


def test_object_info_high_flag_bit_and_string_hero_class(tmp_path):
    """Real saves set bit 31 in some object field infos and store heroClass as text."""
    import struct
    data = bytearray(estate())
    meta2_offset = struct.unpack_from("<i", data, 8 + 4 * 9)[0]
    info = struct.unpack_from("<I", data, meta2_offset + 8)[0]
    struct.pack_into("<I", data, meta2_offset + 8, info | 0x80000000)
    assert decode(bytes(data))["base_root"]["wallet"]["0"]["type"] == "gold"
    text_roster = encode({"base_root": {"heroes": {"5": {"hero_file_data": FILE({"base_root": {
        "heroClass": S("duelist"), "actor": {"name": S("Mod Hero")}}})}}}})
    folder = write_profile(tmp_path / "p", **{"persist.roster.json": text_roster})
    h = ResumeService().read(folder).data.heroes[0]
    assert h.hero_class == "duelist" and h.class_hash is None and h.hp is None and h.quirks is None
