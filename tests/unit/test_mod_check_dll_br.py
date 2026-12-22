"""Mod manager rules L04, L08 (DLL mods) and L09 (Black Reliquary). Hand-made files only."""
import hashlib
import struct

from dd_viewer.backend.services.modding.dll_check import HELPER_DLL, KNOWN_BUILDS, GameProgram, outdated
from dd_viewer.shared.models.mod_rules import RULE_BY_ID
from tests.unit.test_mod_manager import BASE, j, project, world  # noqa: F401 - fixture

IMAGE_BASE = 0x180000000
CODE = bytes(range(1, 65))                          # one "game function"
MASK = b"\1" * 20 + b"\0" * 4 + b"\1" * 40          # four bytes hold an address that moves


def pe(name, body, *, machine=0x8664):
    """Smallest 64-bit PE with one section at address 0x1000."""
    head = b"MZ".ljust(0x3C, b"\0") + struct.pack("<I", 0x40)
    head += struct.pack("<4sHH12xHH", b"PE\0\0", machine, 1, 240, 0)
    optional = bytearray(240)
    struct.pack_into("<Q", optional, 24, IMAGE_BASE)
    struct.pack_into("<I", optional, 56, 0x1000 + len(body))
    head += bytes(optional) + struct.pack("<8sIIII16x", name, len(body), 0x1000, len(body), 0x400)
    return head.ljust(0x400, b"\0") + body


def game(code, at=0x1000, **kwargs):
    return pe(b".text", (b"\xcc" * (at - 0x1000) + code).ljust(0x3000, b"\xcc"), **kwargs)


def dll(*functions, extra=b""):
    """A DLL whose .rdata holds one record per (address, bytes, mask)."""
    table, blob, start = b"", b"", 0x1000 + 32 * (len(functions) + 1)
    for rva, code, mask in functions:
        at = IMAGE_BASE + start + len(blob)
        table += struct.pack("<IIIIQQ", rva, len(code), 0, 8, at, at + len(code))
        blob += code + mask
    return pe(b".rdata", table + bytes(32) + blob + extra)


def judge(raw, program):
    return outdated(raw, GameProgram.read(program, hashlib.sha256(program).hexdigest()))


def test_dll_records_are_compared_with_the_game_code():
    needs = dll((0x1000, CODE, MASK), (0x1100, CODE[::-1], MASK))
    moved = CODE[:20] + b"\xaa\xbb\xcc\xdd" + CODE[24:]
    both = moved.ljust(0x100, b"\xcc") + CODE[::-1]
    assert judge(needs, game(both)) is None                          # masked bytes may differ
    assert judge(needs, game(both, at=0x1500)) is None               # the function may have moved
    assert judge(needs, game(moved)) == "1/2"
    assert judge(needs, game(b"")) == "2/2"


def test_dll_that_demands_one_game_build():
    wants = pe(b".rdata", b"\0" * 64 + KNOWN_BUILDS[0] + b"\0" * 64)
    program = game(CODE)
    assert judge(wants, program) == "Darkest.exe ≠ 4d78fbfa…"
    accepts = pe(b".rdata", KNOWN_BUILDS[0] + hashlib.sha256(program).digest())
    assert judge(accepts, program) is None


def test_unknown_or_broken_dlls_are_not_judged():
    program = game(CODE)
    for raw in (b"", b"MZ", b"MZ" + b"\xff" * 200, pe(b".rdata", b"\0" * 64), program[:0x60], dll((0x1000, CODE, MASK))[:0x410]):
        assert judge(raw, program) is None
    assert GameProgram.read(game(CODE, machine=0x14C), "00") is None  # 32-bit game
    assert GameProgram.read(None, "00") is None
    for name in ("localization/sdl2.dll", "fmodstudio.dll", "x/msvcp120.dll", "steam_api64.dll"):
        assert HELPER_DLL.search(name)
    assert not HELPER_DLL.search("utility.dll") and not HELPER_DLL.search("mysdl2.dll")


def test_dll_mods_are_marked_and_outdated_ones_warned(world):  # noqa: F811
    good, old = dll((0x1000, CODE, MASK)), dll((0x1000, CODE[::-1], MASK))
    mods = {"Good": {"project.xml": project("Good"), "Good.dll": good, "localization/SDL2.dll": old},
            "Old": {"project.xml": project("Old"), "Old.dll": old},
            "Plain": {"project.xml": project("Plain"), "localization/SDL2.dll": old, "loot/a.json": j(1)}}
    check = world(mods, {**BASE, "_windows/win64/Darkest.exe": game(CODE)})
    for _ in range(2):                                               # the second check uses the remembered result
        found = check("Good", "Old", "Plain")
        assert [(m, p) for m, _, p in found["L04"]] == [("Good", (("Good.dll", ""),)), ("Old", (("Old.dll", ""),))]
        assert [(m, p) for m, _, p in found["L08"]] == [("Old", (("Old.dll", "1/1"),))]
    assert not RULE_BY_ID["L08"].confirmed and not RULE_BY_ID["L09"].confirmed
    # A game update changes the answer without restarting the program.
    (check.scopes[""].root / "_windows/win64/Darkest.exe").write_bytes(game(CODE[::-1] + b"\xcc"))
    assert [m for m, _, _ in check("Good", "Old")["L08"]] == ["Good"]


def test_the_program_next_to_the_dll_loader_is_compared(world):  # noqa: F811
    mods = {"M": {"project.xml": project("M"), "M.dll": dll((0x1000, CODE, MASK))}}
    check = world(mods, {**BASE, "_windows/win64/Darkest.exe": game(CODE), "_windowsnosteam/win64/Darkest.exe": game(b""),
                         "_windowsnosteam/win64/winmm.dll": b"MZ"})
    assert "L08" in check("M")


def test_without_a_64_bit_game_program_nothing_is_guessed(world):  # noqa: F811
    check = world({"M": {"project.xml": project("M"), "M.dll": dll((0x1000, CODE, MASK))}})
    assert "L08" not in check("M") and "L04" in check("M")


TYPES = "campaign/quest/quest.types.json"
QUIRK_LIST = "shared/quirk/quirk_library.json"


def goal(name, **data):
    return {"id": name, "type": "activate", "data": data}


RELIQUARY = {
    **{k: v for k, v in BASE.items() if k != QUIRK_LIST},
    "heroes/dredge/dredge.info.darkest": b"stats: .hp 1\n", "heroes/judicator/judicator.info.darkest": b"stats: .hp 1\n",
    "monsters/ghoul/ghoul_A/ghoul_A.info.darkest": b"stats: .hp 1\n",
    "curios/BR_curio_props.csv": b"Curio Prop Name,Sprite Reference,Curio Type\nvase,vase,vase\n",
    "curios/BR_curio_type_library.csv": b",1,Vase\n,,ID STRING,,RESULT TYPES\n,,vase,,Nothing\n",
    "shared/quirk/BR_quirks.quirk_library.json": j({"quirks": [{"id": "brave"}]}),
    "trinkets/base.entries.trinkets.json": j({"entries": [{"id": "ring"}]}),
    TYPES: j({"goals": [goal("cache", curio_name="quest_cache")]}),
}
DD1_MOD = {
    "project.xml": project("Overhaul"),
    TYPES: j({"goals": [goal("a", curio_name="reliquary"), goal("b", curio_name="quest_cache"), goal("c", curio_name="vase"),
                        goal("d", monster_class_ids=["necromancer_A", "Ghoul_A", "own_A"])]}),
    "monsters/own/own_A/own_A.info.darkest": b"stats: .hp 1\n",
    "loot/x.loot.json": j({"loot_tables": [{"id": "T", "entries": [
        {"type": "item", "data": {"type": "trinket", "id": "cc_coven_signet"}}, {"type": "item", "data": {"type": "trinket", "id": "ring"}},
        {"type": "item", "data": {"type": "trinket", "id": ""}}, {"type": "item", "data": {"type": "gold", "id": "nothing"}}]}]}),
}
OWN_MOD = {                                          # made for the game it is in: everything it names exists
    "project.xml": project("Own"), "trinkets/own.entries.trinkets.json": j({"entries": [{"id": "charm"}]}),
    "loot/own.loot.json": j({"loot_tables": [{"id": "O", "entries": [{"type": "item", "data": {"type": "trinket", "id": "charm"}}]}]}),
    "campaign/quest/own.quest.types.json": j({"goals": [goal("q", curio_name="own_quest_curio")]}),
}


def test_darkest_dungeon_1_mod_in_black_reliquary(world):  # noqa: F811
    check = world({"DD1": DD1_MOD, "Own": OWN_MOD}, RELIQUARY)
    (mod, _, places), = check("DD1", "Own")["L09"]
    assert mod == "DD1" and set(places) == {(TYPES, "curio reliquary"), (TYPES, "monster necromancer_A"),
                                          ("loot/x.loot.json", "trinket cc_coven_signet")}
    assert "L09" not in check("Own")


def test_curio_tables_that_name_unknown_types_and_quirks(world):  # noqa: F811
    library = (b",1,Bones\n,,ID STRING,,RESULT TYPES,WEIGHT,%,RESULT 1,W,%,RESULT 2\n,,bones,,Nothing\n"
               b",,,,Quirk,1,5%,kleptomaniac,1,,brave\n,,,,Quirk,1,5%,positive,1,,\n,,,,torch,Quirk,,own_quirk\n")
    files = {"project.xml": project("Rats"), "curios/r_curio_type_library.csv": library,
             "curios/r_curio_props.csv": b"Curio Prop Name;Sprite Reference;Curio Type\nheap;heap;bones\naltar;altar;skull_altar\npot;pot;vase\n",
             "shared/quirk/r.quirk_library.json": j({"quirks": [{"id": "own_quirk"}]})}
    (_, _, places), = world({"Rats": files}, RELIQUARY)("Rats")["L09"]
    assert set(places) == {("curios/r_curio_type_library.csv", "quirk kleptomaniac"), ("curios/r_curio_props.csv", "curio_type skull_altar")}


def test_the_same_mod_in_darkest_dungeon_1_is_fine(world):  # noqa: F811
    assert "L09" not in world({"DD1": DD1_MOD}, {**RELIQUARY, QUIRK_LIST: BASE[QUIRK_LIST]})("DD1")


def test_no_guess_without_a_registered_game(world):  # noqa: F811
    assert "L09" not in world({"DD1": DD1_MOD}, None)("DD1")
