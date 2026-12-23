"""Tools > DLL Edit service: read a hand-made DLL, collect changes, check them, write a copy. No real DLL is used."""
import hashlib
import json
import struct

import pytest

from dd_viewer.backend.services.modding import dll_edit as de
from dd_viewer.backend.services.modding.dll_check import KNOWN_BUILDS
from tests.unit.test_mod_check_dll_br import CODE, MASK, game

BASE = 0x180000000
TEXT_AT, DATA_AT, DEBUG_AT = 0x400, 0x600, 0xE00        # file positions; memory adds 0xC00, 0x1A00, 0x2200


def make_dll(*needs, extra=b"", flags=0x2022, signed=False, half=0.5):
    """.text (code), .rdata (names, texts, numbers, records) and a debug section that is never shown."""
    data = bytearray(0x800)
    def put(at, raw):
        data[at:at + len(raw)] = raw
        return 0x2000 + at
    lib, func = put(0x100, b"KERNEL32.dll\0"), put(0x110, b"\0\0Get Tick Count\0")
    lookup = put(0x130, struct.pack("<QQ", func, 0))
    imports = put(0x0, struct.pack("<5I", lookup, 0, 0, lib, lookup) + bytes(20))
    own, offered = put(0x150, b"Mod.dll\0"), put(0x158, b"Mod Start Now\0")
    exports = put(0x40, struct.pack("<IIHHIIIIIII", 0, 0, 0, 0, own, 1, 1, 1, 0, put(0x170, struct.pack("<I", offered)), 0))
    put(0x180, b"Torch is now %d of %s\0" + "횃불이 꺼졌다\0".encode() + b"QuirkRollChance\0Settings.ini\0")
    put(0x200, "Wide text here\0".encode("utf-16-le"))
    put(0x240, struct.pack("<ffi", half, 7.25, 1234567))
    put(0x250, extra)
    blob = 0x400
    for n, (rva, code, mask) in enumerate(needs):
        at = BASE + put(blob, code)
        put(blob + len(code), mask)
        put(0x300 + 32 * n, struct.pack("<IIIIQQ", rva, len(code), 0, 8, at, at + len(code)))
        blob += 2 * len(code)
    code = (b"\x90" * 16 + struct.pack("<f", half) + b"Code text here\0").ljust(0x200, b"\xcc")
    debug = b"Debug text here\0".ljust(0x200, b"\0")
    head = b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40)
    head += struct.pack("<4sHH12xHH", b"PE\0\0", 0x8664, 3, 240, flags)
    optional = bytearray(240)
    struct.pack_into("<H", optional, 0, 0x20B)
    struct.pack_into("<Q", optional, 24, BASE)
    struct.pack_into("<II", optional, 56, 0x4000, 0x400)
    for n, pair in enumerate(((exports, 40), (imports, 40), (0, 0), (0, 0), (0x1000, 8) if signed else (0, 0))):
        struct.pack_into("<II", optional, 112 + 8 * n, *pair)
    table = b"".join(struct.pack("<8sIIII12xI", name, size, at, size, offset, kind) for name, at, size, offset, kind in (
        (b".text", 0x1000, 0x200, TEXT_AT, 0x60000020), (b".rdata", 0x2000, 0x800, DATA_AT, 0x40000040),
        (b".debug", 0x3000, 0x200, DEBUG_AT, 0x42000040)))
    return (head + bytes(optional) + table).ljust(0x400, b"\0") + code + bytes(data) + debug


@pytest.fixture
def made(tmp_path):
    mod = tmp_path / "mods" / "m"
    mod.mkdir(parents=True)
    path = mod / "Mod.dll"
    path.write_bytes(make_dll())
    (tmp_path / "app").mkdir()
    return str(path), de.DllEditService(tmp_path / "app"), tmp_path


def install(root, program):
    folder = root / "game/_windows/win64"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Darkest.exe").write_bytes(program)
    return str(root / "game")


def at(found, text):
    return next(r for r in found["texts"] if text in r["text"])


def test_what_a_dll_is(made):
    path, service, _ = made
    info = service.inspect(path)["dll"]
    assert (info["name"], info["bits"], info["signed"], info["game"]) == ("Mod.dll", 64, False, None)
    assert info["imports"] == ["KERNEL32.dll"] and info["exports"] == ["Mod Start Now"] and info["settings"] == ["Settings.ini"]


def test_texts_leave_out_code_debug_data_and_function_names(made):
    path, service, _ = made
    every = service.texts(path, sentences=False)
    assert [r["text"] for r in every["texts"]] == ["Torch is now %d of %s", "횃불이 꺼졌다", "QuirkRollChance", "Settings.ini", "Wide text here"]
    assert [r["text"] for r in service.texts(path)["texts"]] == ["Torch is now %d of %s", "횃불이 꺼졌다", "Wide text here"]
    assert service.texts(path, text="TORCH")["total"] == 1
    assert at(every, "횃불")["room"] == len("횃불이 꺼졌다".encode()) and at(every, "Wide")["kind"] == "text16"


def test_game_records_are_not_texts(tmp_path):
    code = b"Looks like a text"
    (tmp_path / "Mod.dll").write_bytes(make_dll((0x1000, code + b"\0" * 7, b"\xff" * 24)))
    assert "Looks" not in str(de.DllEditService().texts(str(tmp_path / "Mod.dll")))


def test_values_are_found_in_the_data_before_the_code(made):
    path, service, _ = made
    found = service.find_value(path, "float", "0.5")
    assert [(r["at"], r["place"]) for r in found["found"]] == [(DATA_AT + 0x240, "data"), (TEXT_AT + 16, "code")]
    assert service.find_value(path, "int32", "0x12d687")["total"] == 1
    for kind, value, reason in (("float", "x", "bad_value"), ("float", "nan", "bad_value"), ("int32", str(2**31), "bad_value"), ("byte", "1", "bad_kind")):
        assert service.find_value(path, kind, value)["refused"] == reason


def test_a_change_must_fit(made):
    path, service, _ = made
    texts = service.texts(path, sentences=False)
    torch, korean = at(texts, "Torch"), at(texts, "횃불")
    done = service.edit(path, {"at": korean["at"], "kind": "text", "value": "불이 꺼짐"})
    assert done["edit"]["old_shown"] == "횃불이 꺼졌다" and done["edit"]["new_shown"] == "불이 꺼짐" and not done["problems"]
    assert len(done["edit"]["new"]) == 2 * korean["room"]
    assert service.edit(path, {"at": korean["at"], "kind": "text", "value": "횃불이 꺼졌다!"})["refused"] == "text_too_long"
    assert service.edit(path, {"at": torch["at"], "kind": "text", "value": "%s then %d"})["problems"] == ["extra_marks"]
    assert service.edit(path, {"at": torch["at"], "kind": "text", "value": "Torch 100%% %d"})["problems"] == []
    assert service.edit(path, {"at": hex(DATA_AT + 0x240), "kind": "float", "value": "0.5"})["same"]
    for change, reason in (({"at": "zz", "kind": "float", "value": 1}, "bad_position"), ({"at": 0xFFFFFF, "kind": "byte", "value": 1}, "bad_position"),
                           ({"at": -1, "kind": "byte", "value": 1}, "bad_position"), ({"at": 0x500, "kind": "bytes", "value": "9"}, "bad_bytes"),
                           ({"at": 0x500, "kind": "bytes"}, "bad_bytes"), ({"at": 0x500, "kind": "what"}, "bad_edit"), ("x", "bad_edit"),
                           ({"at": 0x500, "kind": "bytes", "old": "00", "new": "0000"}, "bad_edit")):
        assert service.edit(path, change)["refused"] == reason, change


def test_plan_names_every_problem(made):
    path, service, _ = made
    def codes(*edits):
        return {f["code"]: f["level"] for f in service.plan(path, list(edits))["plan"]["findings"]}
    assert codes() == {"no_edits": "error"}
    assert codes({"at": DATA_AT + 0x240, "kind": "bytes", "old": "11", "new": "22"}) == {"old_differs": "error"}
    a, b = ({"at": DATA_AT + 0x240 + n, "kind": "bytes", "new": "2222"} for n in (0, 1))
    assert codes(b, a) == {"overlap": "error"}
    assert codes({"at": 0x10, "kind": "byte", "value": 1}, {"at": DATA_AT + 0x101, "kind": "byte", "value": 1},
                 {"at": TEXT_AT, "kind": "byte", "value": 1}) == {"place_header": "warning", "place_names": "warning", "place_code": "warning"}
    (made[2] / "S.dll").write_bytes(make_dll(signed=True))
    assert "signed" in str(service.plan(str(made[2] / "S.dll"), [a])["plan"]["findings"])


def test_fit_with_the_game_before_and_after(tmp_path):
    folder = install(tmp_path, game(CODE))
    path, service = tmp_path / "Mod.dll", de.DllEditService()
    path.write_bytes(make_dll((0x1000, CODE[::-1], MASK)))
    assert service.inspect(str(path), game=folder)["dll"]["game"] == {"needed": 1, "missing": ["0x1000"], "old_build": False}
    fix = [{"at": DATA_AT + 0x400, "kind": "bytes", "new": CODE.hex()}]
    plan = service.plan(str(path), fix, game=folder)["plan"]
    assert plan["game_before"]["missing"] and not plan["game_after"]["missing"] and plan["ok"]
    path.write_bytes(make_dll((0x1000, CODE, MASK)))
    broken = service.plan(str(path), [{"at": DATA_AT + 0x400, "kind": "bytes", "new": CODE[::-1].hex()}], game=folder)["plan"]
    assert [f["code"] for f in broken["findings"]] == ["game_part_lost"]


@pytest.mark.parametrize("form", (lambda b: b, lambda b: b.hex().upper().encode()))
def test_a_leftover_check_for_an_old_game_is_reported(tmp_path, form):
    program = game(CODE)
    folder, path, service = install(tmp_path, program), tmp_path / "Mod.dll", de.DllEditService()
    path.write_bytes(make_dll((0x1000, CODE, MASK), extra=form(KNOWN_BUILDS[0])))
    half = [{"at": DATA_AT + 0x240, "kind": "float", "value": 0.25}]
    assert [f["code"] for f in service.plan(str(path), half, game=folder)["plan"]["findings"]] == ["old_build"]
    new = form(hashlib.sha256(program).digest())
    both = [*half, {"at": DATA_AT + 0x250, "kind": "bytes", "new": new.hex()}]
    assert not service.plan(str(path), both, game=folder)["plan"]["findings"]


def test_write_then_load_the_list_again(made):
    path, service, root = made
    before = open(path, "rb").read()
    torch = at(service.texts(path), "Torch")
    edits = [service.edit(path, c)["edit"] for c in ({"at": torch["at"], "kind": "text", "value": "Fire %d of %s", "note": "짧게"},
                                                    {"at": DATA_AT + 0x240, "kind": "float", "value": "0.25"})]
    plan = service.plan(path, edits)["plan"]
    write = lambda **k: service.write(path, edits, k.pop("digest", plan["digest"]), **{"accepted": True, **k})
    assert write(accepted=False)["refused"] == "not_confirmed" and write(digest="x")["refused"] == "changed_since_preview"
    assert write(destination=str(root / "mods"), forbidden=(str(root / "mods"),))["refused"] == "source_or_program_folder"
    assert not (root / "app/exports").exists()
    out = write()
    folder = root / "app/exports" / out["folder"].replace("\\", "/").rsplit("/", 1)[1]
    assert sorted(p.name for p in folder.iterdir()) == ["1_changed", "2_original", "README_DLL.txt", "dll_edits.json"]
    changed = (folder / "1_changed/Mod.dll").read_bytes()
    assert (folder / "2_original/Mod.dll").read_bytes() == open(path, "rb").read() == before
    assert changed[torch["at"]:].startswith(b"Fire %d of %s\0") and struct.unpack_from("<f", changed, DATA_AT + 0x240) == (0.25,)
    assert sum(a != b for a, b in zip(before, changed)) and len(before) == len(changed)
    found = service.read_list(str(folder / "dll_edits.json"), source=path)["list"]
    assert service.plan(path, found["edits"])["plan"]["result_sha256"] == hashlib.sha256(changed).hexdigest()
    assert found["edits"][0]["note"] == "짧게" or found["edits"][1]["note"] == "짧게"
    assert service.read_list(str(folder / "dll_edits.json"), source=str(folder / "1_changed/Mod.dll"))["refused"] == "already_changed"
    other = root / "Mod.dll"
    other.write_bytes(make_dll(half=0.75))
    assert service.read_list(str(folder / "dll_edits.json"), source=str(other))["refused"] == "other_dll"
    # the difference of the two files is the same list, texts recognised
    again = service.compare(path, str(folder / "1_changed/Mod.dll"))["edits"]
    assert [e["kind"] for e in again] == ["text", "bytes"]
    assert service.plan(path, again)["plan"]["result_sha256"] == hashlib.sha256(changed).hexdigest()


def test_list_only_has_no_dll(made):
    path, service, _ = made
    edits = [{"at": DATA_AT + 0x240, "kind": "float", "value": 1}]
    out = service.write(path, edits, service.plan(path, edits)["plan"]["digest"], kind="list", accepted=True)
    import pathlib
    [only] = pathlib.Path(out["folder"]).iterdir()
    assert only.name == "dll_edits.json" and json.loads(only.read_text(encoding="utf-8"))["edits"][0]["at"] == hex(DATA_AT + 0x240)


def test_files_that_are_refused(made):
    path, service, root = made
    (root / "a.dll").write_bytes(make_dll(flags=0x22))              # a program, not a library
    (root / "b.dll").write_bytes(b"MZ" + b"\xff" * 200)
    (root / "c.txt").write_bytes(make_dll())
    (root / "long.dll").write_bytes(make_dll() + b"\0")
    for name in ("a.dll", "b.dll", "c.txt"):
        assert service.inspect(str(root / name))["refused"] == "not_a_dll"
    assert service.inspect("Mod.dll")["refused"] == service.inspect(None)["refused"] == "dll_missing"
    assert service.compare(path, str(root / "long.dll"))["refused"] == "size_differs"
    good = {"format": de.FORMAT, "schema": 1, "dll": {"name": "x", "sha256": "0" * 64}, "edits": []}
    for value, reason in (([], "not_a_list"), ({**good, "format": "x"}, "not_a_list"), ({**good, "schema": 2}, "newer_list"),
                          ({**good, "edits": [{"at": "0x1", "old": "00", "new": "0000"}]}, "not_a_list"), ({**good, "edits": [1]}, "not_a_list")):
        (root / "l.json").write_text(json.dumps(value), encoding="utf-8")
        assert service.read_list(str(root / "l.json"))["refused"] == reason, value


def test_damaged_tables_do_not_stop_reading(made):
    path, service, root = made
    raw = bytearray(make_dll())
    struct.pack_into("<I", raw, 0x40 + 24 + 112, 0xFFFFF000)          # export table outside the file
    struct.pack_into("<I", raw, DATA_AT, 0x7FFFFFFF)                 # import lookup outside the file
    (root / "d.dll").write_bytes(raw)
    assert service.inspect(str(root / "d.dll"))["dll"]["exports"] == []
    for cut in range(0, 0x400, 7):
        (root / "d.dll").write_bytes(raw[:cut])
        assert service.inspect(str(root / "d.dll"))["refused"] in (None, "not_a_dll")


def test_find_dlls_skips_the_games_own_libraries(made):
    _, service, root = made
    (root / "mods/m/localization").mkdir()
    (root / "mods/m/localization/SDL2.dll").write_bytes(b"MZ")
    folder = install(root, b"MZ")
    (root / "game/_windows/win64/winmm.dll").write_bytes(b"MZ")
    found = service.find_dlls([str(root / "mods/m")], game=folder)
    assert [(d["name"], d["owner"]) for d in found["dlls"]] == [("Mod.dll", "m"), ("winmm.dll", "game")]
