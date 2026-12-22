"""Compiled .loc2 writer/reader. Synthetic text only; expected bytes are written out by hand."""
import struct
import pytest
from dd_viewer.backend.localization.loc2 import (
    BUCKETS, RECORDS, Loc2Error, build_loc2, compile_string_table, encode_text, key_hash, read_loc2,
    restore_formats, table_entries, text_flags)


def test_exact_bytes_of_a_small_file():
    # hash("a") = 97, hash("b") = 98: both in bucket 0; "b" repeats and keeps its order.
    raw = build_loc2((("b", "B1"), ("a", "A"), ("b", "B2")))
    lists = RECORDS + 24
    expected = struct.pack("<3I", lists, lists + 16, lists + 16 + 36)
    expected += struct.pack("<2I", 0x100C, 2) + bytes(8 * (BUCKETS - 1))
    expected += struct.pack("<6I", 97, 0, 1, 98, 1, 1)
    expected += struct.pack("<4I", 0, 1, 1, 2)
    expected += struct.pack("<9I", 0, 2, 256, 2, 3, 256, 5, 3, 256)
    expected += b"A\0B1\0B2\0"
    assert raw == expected


def test_buckets_use_the_top_nine_bits():
    keys = [f"str_key_{i}" for i in range(400)]
    raw = build_loc2((k, k) for k in keys)
    seen = 0
    for i in range(BUCKETS):
        start, count = struct.unpack_from("<2I", raw, 12 + 8 * i)
        hashes = [struct.unpack_from("<I", raw, start + 12 * n)[0] for n in range(count)]
        assert all(h >> 23 == i for h in hashes) and hashes == sorted(hashes)
        seen += count
    assert seen == 400
    table = read_loc2(raw)
    assert all(table[key_hash(k)][0].raw == k.encode() for k in keys)


def test_colour_tags_and_flags():
    # Tag bytes seen in published mods; "stun" holds a 0x80 byte that must not become UTF-8.
    assert encode_text("{colour_start|buff}가{colour_end}!") == b"<c>Lf|yAA" + "가".encode() + b"</c>!"
    assert encode_text("{colour_start|stun}x") == b"<c>S\x80eCBAx"
    assert encode_text("{other} \\n") == b"{other} \\n"
    assert encode_text("{colour_start|stressNOT1}x") == encode_text("{colour_start|stress}x")
    assert [text_flags(t) for t in ("%d%%", "+5% HP", "", "a\nb", "a\r\nb", "+5%")] == [256, 256, 256, 0, 0, 0]


def test_labels_are_removed_and_lost_formats_restored():
    assert encode_text("{?hero_name}%s ({?level}%d)") == b"%s (%d)"
    english = "{?names}%s won. ({?level}%+d)"
    assert restore_formats("{?names}% 영웅 ({?level}%+d) {?other}x", english) == "{?names}%s영웅 ({?level}%+d) {?other}x"
    assert restore_formats("{?names} 영웅", english) == "{?names}%s 영웅"
    xml = ('<root><language id="english"><entry id="k">{?n}%s won</entry></language>'
           '<language id="koreana"><entry id="k">{?n}% 승리</entry></language></root>').encode()
    korean = dict(compile_string_table("t.string_table.xml", xml))["t_koreana.loc2"]
    assert read_loc2(korean)[key_hash("k")][0].raw == "%s승리".encode()


def test_compile_one_file_per_language_and_keep_crlf():
    xml = ('\ufeff<?xml version="1.0"?>\r\n<root>\r\n<language id="english"><entry id="k"><![CDATA[a\r\nb]]></entry>'
           '</language>\r\n<language id="koreana"><entry id="k">가 &gt;</entry><entry id="e"></entry></language>'
           '<language id="french"></language></root>').encode()
    assert table_entries(xml)["english"] == [("k", "a\r\nb")]
    files = dict(compile_string_table("localization/my.mod-1.string_table.xml", xml))
    assert list(files) == ["localization/my_mod_1_english.loc2", "localization/my_mod_1_koreana.loc2"]
    korean = read_loc2(files["localization/my_mod_1_koreana.loc2"])
    assert korean[key_hash("k")][0].raw == "가 >".encode() and korean[key_hash("e")][0].raw == b""


def test_refusals():
    # 'bA' and 'av' share a hash: 98*53+65 == 97*53+118.
    assert key_hash("bA") == key_hash("av")
    with pytest.raises(Loc2Error) as error:
        build_loc2((("bA", "1"), ("av", "2")))
    assert error.value.code == "ID_HASH_COLLISION"
    for xml in (b"<root><language id='en'>", b"<x/>", b"<root><language id='../x'/></root>", b"\xff"):
        with pytest.raises(Loc2Error) as error:
            compile_string_table("t.string_table.xml", xml)
        assert error.value.code == "INVALID_XML"
    good = build_loc2((("a", "A"),))
    for bad in (b"", good[:-1], good[:100], b"\xff" * len(good)):
        with pytest.raises(Loc2Error):
            read_loc2(bad)
