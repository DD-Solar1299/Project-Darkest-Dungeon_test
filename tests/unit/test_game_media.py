import json
import struct
import pytest
from dd_viewer.backend.parser.media_files import check_header, event_rows, list_when, load_order, read_bank, theora_size
from dd_viewer.backend.services.modding.saved_media import SavedMediaService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import FileWorkspaceSaveStorage

GUID_A, GUID_B = "{00000000-0000-0000-0000-00000000000a}", "{00000000-0000-0000-0000-00000000000b}"


def fsb(*sounds, mode=15):
    """sounds: (name, samples, stereo, rate override or None)."""
    headers = b""
    for name, samples, stereo, rate in sounds:
        headers += struct.pack("<Q", (1 if rate else 0) | 8 << 1 | int(stereo) << 5 | samples << 34)
        if rate:
            headers += struct.pack("<II", 4 << 1 | 2 << 25, rate)
    names, table = b"", []
    for name, *_ in sounds:
        table.append(4 * len(sounds) + len(names))
        names += name.encode() + b"\0"
    names = struct.pack(f"<{len(table)}I", *table) + names
    return b"FSB5" + struct.pack("<6I", 1, len(sounds), len(headers), len(names), 8, mode) + bytes(32) + headers + names + bytes(8)


def bank(*sounds, version=66):
    body = b"FEV FMT " + struct.pack("<III", 8, version, version) + b"LIST" + fsb(*sounds)
    return b"RIFF" + struct.pack("<I", len(body)) + body


def ogv(width=1920, height=1080):
    return b"OggS" + bytes(24) + b"\x80theora" + b"\3\2\1" + struct.pack(">HH", 120, 68) + width.to_bytes(3, "big") + height.to_bytes(3, "big") + bytes(40)


def test_headers():
    found = read_bank(bank(("vo_a", 44100, False, None), ("vo_b", 24000, True, 48000)))
    assert (found.version, found.codec, found.total) == (66, "Vorbis", 2)
    assert [(s.name, s.seconds, s.channels, s.rate) for s in found.sounds] == [("vo_a", 1.0, 1, 44100), ("vo_b", .5, 2, 48000)]
    assert read_bank(b"RIFF\0\0\0\0FEV FMT ").sounds == ()          # a bank of events only
    assert theora_size(ogv(1280, 720)) == (1280, 720)
    for path, raw in (("a.bank", b"RIFF1234WAVE"), ("a.bank", bank(("x", 9, False, None))[:70]), ("a.ogv", b"OggS"), ("a.wav", b""), ("a.mp3", b"RIFF")):
        with pytest.raises(ValueError):
            check_header(path, raw)
    assert load_order(b'{"load_order": ["secondary_banks/x.bank", 3]}') == ("secondary_banks/x.bank",)
    assert event_rows(json.dumps({"event_guid_overrides": [{"event_id": "event:/a", "guid_override": GUID_A}, {"event_id": 1}]}).encode()) == (("event:/a", GUID_A),)
    assert list_when("audio/x.campaign.guid_overrides.json") == "campaign"


def test_saved_media(tmp_path):
    (tmp_path / "app").mkdir()
    pick = lambda name, raw: ((tmp_path / name).write_bytes(raw), tmp_path / name)[1]
    resources = SavedResourceService(FileWorkspaceSaveStorage(tmp_path / "app"))
    service = SavedMediaService(resources)
    change = service.check_replace(None, None, "video/intro.ogv", pick("my.ogv", ogv(1280, 720)), title="Media")
    assert change.warnings == (("VIDEO_SIZE", "1280×720"), ("RIGHTS", ""))
    view = service.apply(change)
    with pytest.raises(Refused) as bad:
        service.check_replace(view.copy_id, view.token, "video/intro.ogv", pick("bad.ogv", b"OggS nothing"))
    assert bad.value.reason == "bad_media"
    new = pick("mine.bank", bank(("a", 10, False, None), version=70))
    change = service.check_bank(view.copy_id, view.token, "My_Bank", "town", new, (("event:/vo/x", GUID_A[1:-1]),), version=66)
    assert change.paths == ("audio/secondary_banks/my_bank.bank", "audio/my_bank.town.load_order.json", "audio/my_bank.town.guid_overrides.json")
    assert ("BANK_VERSION", "66 → 70") in change.warnings
    usual = pick("usual.bank", bank(("a", 10, False, None), version=64))       # what mods use, next to the game's 103
    assert not any(k.startswith("BANK_") for v in (103, None) for k, _ in service.check_bank(view.copy_id, view.token, "usual", "town", usual, version=v).warnings)
    view = service.apply(change)
    assert service.events(view.copy_id) == {"event:/vo/x": (GUID_A, "audio/my_bank.town.guid_overrides.json")}
    assert service.bank(view.copy_id, "audio/secondary_banks/my_bank.bank").total == 1
    with pytest.raises(Refused):
        service.check_bank(view.copy_id, view.token, "my_bank", "town", new)
    # An event is changed where the copy has it; another one goes to the copy's own list.
    view = service.apply(service.check_event(view.copy_id, view.token, "event:/vo/x", GUID_B, "town"))
    view = service.apply(service.check_event(view.copy_id, view.token, "event:/vo/y", GUID_B, "raid"))
    assert service.events(view.copy_id) == {"event:/vo/x": (GUID_B, "audio/my_bank.town.guid_overrides.json"),
        "event:/vo/y": (GUID_B, "audio/media_sound.raid.guid_overrides.json")}
    with pytest.raises(Refused) as bad:
        service.check_event(view.copy_id, view.token, "vo/x", GUID_B, "town")
    assert bad.value.reason == "bad_event"
    view = service.apply(service.check_event_reset(view.copy_id, view.token, "event:/vo/y"))
    view = service.apply(service.check_reset(view.copy_id, view.token, "audio/secondary_banks/my_bank.bank"))
    assert {f.path for f in view.files} == {"project.xml", "video/intro.ogv"}
