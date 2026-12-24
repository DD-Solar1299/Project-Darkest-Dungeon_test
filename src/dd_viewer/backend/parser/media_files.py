"""Reads the headers of FMOD banks and Ogg Theora videos. Sound data is neither decoded nor changed.

A .bank is a RIFF file of the type "FEV " that holds one or more FSB5 sound sets; each set starts with
a table of its sounds (length, rate, channels) and their names.
"""
import json
import struct
from dd_viewer.shared.models.game_media import GUID, MAX_SOUNDS, BankContents, BankSound

_RATES = {1: 8000, 2: 11000, 3: 11025, 4: 16000, 5: 22050, 6: 24000, 7: 32000, 8: 44100, 9: 48000}
_CODECS = {1: "PCM8", 2: "PCM16", 3: "PCM24", 4: "PCM32", 5: "PCM float", 7: "IMA ADPCM", 11: "MPEG", 12: "CELT", 15: "Vorbis", 16: "FADPCM"}


def is_bank(raw):
    return raw[:4] == b"RIFF" and raw[8:12] == b"FEV "


def bank_version(raw):
    if is_bank(raw) and raw[12:16] == b"FMT " and len(raw) >= 24:
        return struct.unpack_from("<I", raw, 20)[0]
    return None


def _sound_set(raw, at):
    """(codec, [BankSound], sounds, end) of one FSB5 set."""
    version, count, headers, names, data, mode = struct.unpack_from("<6I", raw, at + 4)
    start = at + (60 if version else 64)
    if version > 1 or count > 1_000_000 or start + headers + names > len(raw):
        raise ValueError("sound set header")
    table, out, where = start + headers, [], start
    for index in range(min(count, MAX_SOUNDS)):
        value, = struct.unpack_from("<Q", raw, where)
        where += 8
        more, rate, channels, samples = value & 1, _RATES.get(value >> 1 & 15, 0), (value >> 5 & 1) + 1, value >> 34
        while more:
            chunk, = struct.unpack_from("<I", raw, where)
            where += 4
            more, size, kind = chunk & 1, chunk >> 1 & 0xFFFFFF, chunk >> 25
            if where + size > table:
                raise ValueError("sound header")
            if kind == 1 and size:
                channels = raw[where]
            elif kind == 2 and size >= 4:
                rate, = struct.unpack_from("<I", raw, where)
            where += size
        name = ""
        if names >= 4 * count:
            offset, = struct.unpack_from("<I", raw, table + 4 * index)
            text = raw[table + offset:table + names] if offset < names else b""
            name = text.split(b"\0", 1)[0].decode("utf-8", errors="replace")
        out.append(BankSound(name, samples / rate if rate else 0.0, channels, rate))
    return _CODECS.get(mode, str(mode)), out, count, table + names + data


def read_bank(raw):
    """BankContents of a .bank or .fsb. ValueError when it is not one. A bank may hold no sounds itself."""
    if not is_bank(raw) and raw[:4] != b"FSB5":
        raise ValueError("not a sound bank")
    sounds, codecs, total, at = [], [], 0, raw.find(b"FSB5")
    while at >= 0:
        try:
            codec, found, count, end = _sound_set(raw, at)
        except struct.error as error:
            raise ValueError("cut off sound set") from error
        sounds += found[:MAX_SOUNDS - len(sounds)]
        total += count
        if codec not in codecs:
            codecs.append(codec)
        at = raw.find(b"FSB5", max(end, at + 4))
    return BankContents(bank_version(raw), ", ".join(codecs), tuple(sounds), total)


def theora_size(raw):
    """(width, height) of an Ogg Theora video. ValueError when it has no Theora picture."""
    at = raw[:65536].find(b"\x80theora")
    if raw[:4] != b"OggS" or at < 0 or len(raw) < at + 20:
        raise ValueError("not an Ogg Theora video")
    return int.from_bytes(raw[at + 14:at + 17], "big"), int.from_bytes(raw[at + 17:at + 20], "big")


def check_header(path, raw):
    """ValueError unless the content is what the file name says, as far as the first bytes tell."""
    name = path.casefold()
    if name.endswith(".ogv"):
        theora_size(raw)
    elif name.endswith((".bank", ".fsb")):
        read_bank(raw)
    else:
        starts = {".ogg": (b"OggS",), ".wav": (b"RIFF",), ".mp3": (b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2", b"\xff\xfa"),
            ".bik": (b"BIK",), ".bk2": (b"KB2",), ".webm": (b"\x1aE\xdf\xa3",)}
        wanted = starts.get("." + name.rpartition(".")[2])
        if not raw or wanted and not raw.startswith(wanted):
            raise ValueError("other content")


def _json(raw):
    value = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("object required")
    return value


def load_order(raw):
    """Bank paths of a *.load_order.json, as written."""
    rows = _json(raw).get("load_order")
    return tuple(r for r in rows if isinstance(r, str)) if isinstance(rows, list) else ()


def event_rows(raw):
    """((event, GUID), ...) of a *.guid_overrides.json."""
    rows = _json(raw).get("event_guid_overrides")
    return tuple((r["event_id"], r["guid_override"]) for r in rows if isinstance(r, dict) and isinstance(r.get("event_id"), str)
        and isinstance(r.get("guid_override"), str) and GUID.fullmatch(r["guid_override"])) if isinstance(rows, list) else ()


def list_when(path):
    """"campaign" of audio/<name>.campaign.guid_overrides.json."""
    parts = path.rpartition("/")[2].split(".")
    return parts[-3] if len(parts) >= 3 else ""


def write_load_order(banks):
    return (json.dumps({"load_order": list(banks)}, ensure_ascii=False, indent="\t") + "\n").encode()


def write_events(rows):
    return (json.dumps({"event_guid_overrides": [{"event_id": e, "guid_override": g} for e, g in rows]},
        ensure_ascii=False, indent="\t") + "\n").encode()
