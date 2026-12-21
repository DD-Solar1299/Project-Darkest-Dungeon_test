"""String-table translation edits in a Workspace copy (REQ-LOC-001 LOC-006 write path).

Synthetic tables only. Only the CDATA text of one entry may change; the strict reader must
accept the result with the same entries in the same order.
"""
from uuid import uuid4
import pytest
from dd_viewer.backend.discovery.scanner import classify
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.workspace.serializer import LexicalSerializer, copyable
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.workspace import WorkspaceFile

TABLE = '''<?xml version="1.0" encoding="UTF-8"?>
<root>
  <language id="english">
    <entry id="hello"><![CDATA[Hello %s]]></entry>
    <entry id="bark"><![CDATA[One]]></entry>
    <entry id="bark"><![CDATA[Two]]></entry>
    <entry id="plain">plain text</entry>
  </language>
  <language id="koreana">
    <entry id="hello"><![CDATA[안녕 %]]></entry>
    <entry id="bark"><![CDATA[하나]]></entry>
    <entry id="bark"><![CDATA[둘]]></entry>
    <entry id="multi"><![CDATA[첫 줄
둘째 줄]]></entry>
  </language>
</root>'''.encode()


def setup():
    s = LexicalSerializer(classify=classify, parse=parse_bytes)
    return s, uuid4(), WorkspaceFile(uuid4(), "localization/test.string_table.xml", TABLE)


def test_entries_tokens_and_locate():
    s, uid, f = setup()
    entries = s.localization_entries(uid, f)
    assert [(e[3], e[4], e[5], e[2]) for e in entries][:4] == [
        ("english", "hello", 0, "Hello %s"), ("english", "bark", 0, "One"), ("english", "bark", 1, "Two"),
        ("koreana", "hello", 0, "안녕 %")]
    a, b, raw = s.localization_token(uid, f, "koreana", "bark", 1)
    assert f.content[a:b].decode() == raw == "둘"
    assert s.localization_token(uid, f, "koreana", "missing") is None
    assert s.localization_token(uid, f, "english", "plain") is None      # not CDATA: not editable
    rows, truncated = s.editable_tokens(uid, f)
    assert (a, b, raw) in rows and not truncated
    assert s.is_editable_token(uid, f, a, b, raw) and not s.is_editable_token(uid, f, a, b + 1, raw)
    assert s.inspect(uid, f).syntax is ParseStatus.OK


def test_edit_one_entry_keeps_everything_else():
    s, uid, f = setup()
    a, b, raw = s.localization_token(uid, f, "koreana", "hello")
    after = s.apply_token(uid, f, TokenEdit(f.file_id, f.fingerprint, a, b, "안녕 %s".encode()))
    assert s.localization_token(uid, after, "koreana", "hello")[2] == "안녕 %s"
    assert [e[2] for e in s.localization_entries(uid, after)] == [
        "Hello %s", "One", "Two", "안녕 %s", "하나", "둘", "첫 줄\n둘째 줄"]
    # Multi-line text is allowed inside CDATA.
    a, b, _ = s.localization_token(uid, after, "koreana", "bark", 0)
    two = s.apply_token(uid, after, TokenEdit(after.file_id, after.fingerprint, a, b, "하나\n더".encode()))
    assert s.localization_token(uid, two, "koreana", "bark", 0)[2] == "하나\n더"


@pytest.mark.parametrize("replacement", ["x]]>y", "a</entry><entry id=\"z\"><![CDATA[b"])
def test_edit_cannot_break_structure(replacement):
    s, uid, f = setup()
    a, b, _ = s.localization_token(uid, f, "koreana", "hello")
    with pytest.raises(ValueError):
        s.apply_token(uid, f, TokenEdit(f.file_id, f.fingerprint, a, b, replacement.encode()))


def test_span_must_be_exact_entry_text_and_binary_tables_are_not_copied():
    s, uid, f = setup()
    a, b, _ = s.localization_token(uid, f, "koreana", "hello")
    with pytest.raises(ValueError):
        s.apply_token(uid, f, TokenEdit(f.file_id, f.fingerprint, a - 3, b, b"zzz"))
    assert copyable(FileKind.LOCALIZATION, "localization/x.string_table.xml")
    assert not copyable(FileKind.LOCALIZATION, "localization/koreana.loc2")
    broken = WorkspaceFile(uuid4(), "localization/bad.string_table.xml", b"<root><language id='en'>")
    assert s.localization_entries(uid, broken) is None and s.inspect(uid, broken).syntax is ParseStatus.ERROR
