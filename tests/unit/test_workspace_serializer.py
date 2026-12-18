"""Execute the actual I03 parser through I08's isolated lexical adapter."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.backend.discovery.scanner import classify
from dd_viewer.backend.parser.formats import parse_bytes
from dd_viewer.backend.workspace.serializer import LexicalSerializer
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceOrigin
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.parsed import ParseStatus,JsonObject
from dd_viewer.shared.models.identity import SourceRef,SourceType,SourceStatus,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.validation import RuleVerification as V

def serializer():
    return LexicalSerializer(classify=classify,parse=parse_bytes)

def file(path,raw):
    return WorkspaceFile(uuid4(),path,raw)

def edit(f,old,new):
    start=f.content.index(old)
    return TokenEdit(f.file_id,f.fingerprint,start,start+len(old),new)

def test_darkest_bom_unicode_crlf_repeated_fields_and_comments_preserved():
    s=serializer()
    uid=uuid4()
    raw=b'\xef\xbb\xbf// comment\r\nrecord: .unknown "\xed\x95\x9c\xea\xb8\x80" .target 1 .effect "old" .effect "again" .empty // trailing\r\n'
    f=file("heroes/a/a.info.darkest",raw)
    e=edit(f,b'"old"',b'"new longer"')
    changed=s.apply_token(uid,f,e)
    assert changed.content==raw.replace(b'"old"',b'"new longer"')
    r=s.inspect(uid,changed,base=f,edits=(e,))
    assert r.syntax is ParseStatus.OK and r.preservation is V.PASS
    assert s.inspect(uid,changed,base=f).preservation is V.UNKNOWN
    assert f.content==raw

def test_multiple_token_replay_exact_sequence_and_fingerprint():
    s=serializer()
    uid=uuid4()
    f=file("effects/a.effects.darkest",b'effect: .name old .buff_ids a a .chance 0')
    e1=edit(f,b"old",b"longer")
    f1=s.apply_token(uid,f,e1)
    e2=edit(f1,b" 0",b" 2")
    e2=replace(e2,start=e2.start+1,replacement=b"2")
    f2=s.apply_token(uid,f1,e2)
    assert f2.content==b'effect: .name longer .buff_ids a a .chance 2'
    assert s.inspect(uid,f2,base=f,edits=(e1,e2)).preservation is V.PASS
    assert s.inspect(uid,f2,base=f,edits=(e2,e1)).preservation is V.FAIL
    assert s.inspect(uid,f1,base=f,edits=(e1,e2)).preservation is V.FAIL
    with pytest.raises(ValueError):
        s.apply_token(uid,f1,e1)

@pytest.mark.parametrize("replacement",[b'.new_field',b'a b',b'"quoted"',b'//comment',b'x\nother: .a 0'])
def test_darkest_rejects_structural_or_quote_changes(replacement):
    s=serializer()
    f=file("a.darkest",b'row: .value old .unknown 0')
    with pytest.raises(ValueError):
        s.apply_token(uuid4(),f,edit(f,b"old",replacement))

def test_json_string_edit_preserves_duplicate_keys_and_unknown_raw_numbers():
    s=serializer()
    uid=uuid4()
    raw=b'\xef\xbb\xbf{\r\n "dup":1e-3,"dup":2, "unknown": {"k": [0, true, null]}, "label":"old"\r\n}'
    f=file("a.buffs.json",raw)
    e=edit(f,b'"old"',b'"new\\u0020value"')
    changed=s.apply_token(uid,f,e)
    assert changed.content==raw.replace(b'"old"',b'"new\\u0020value"')
    parsed=s.parse(uid,changed)
    assert isinstance(parsed.structured,JsonObject)
    assert [k for k,v in parsed.structured.pairs].count("dup")==2
    assert s.inspect(uid,changed,base=f,edits=(e,)).preservation is V.PASS
    for old,new in ((b'"dup"',b'"new"'),(b'1e-3',b'2'),(b'"old"',b'null'),(b'"old"',b'"\\ud800"')):
        with pytest.raises((ValueError,UnicodeError)):
            s.apply_token(uid,f,edit(f,old,new))

@pytest.mark.parametrize("path,raw",[("project.xml",b'<project><Title>old</Title></project>'),
    ("a.loc2",b"old"),("a.png",b"old"),("a.string_table.xml",b"<root>old</root>")])
def test_noneditable_formats_only_exact_byte_preservation(path,raw):
    s=serializer()
    uid=uuid4()
    f=file(path,raw)
    assert s.inspect(uid,f,base=f).preservation is V.PASS
    e=edit(f,b"old",b"new")
    with pytest.raises(ValueError):
        s.apply_token(uid,f,e)
    changed=replace(f,content=raw.replace(b"old",b"new"))
    assert s.inspect(uid,changed,base=f).preservation is V.UNKNOWN
    assert s.inspect(uid,changed,base=f,edits=(e,)).preservation is V.FAIL

def test_original_evidence_exact_and_no_guessed_baseline():
    s=serializer()
    uid=uuid4()
    raw=b'effect: .name old'
    f=file("a.effects.darkest",raw)
    source=SourceRef(uuid4(),SourceType.LOCAL_MOD,uuid4(),1,SourceStatus.VALID)
    origin=WorkspaceOrigin(source,FileRef(f.path,source=source.source_type,source_id=source.source_id,exists=True,fingerprint=f.fingerprint))
    f=replace(f,origin=origin)
    assert s.inspect(uid,f).preservation is V.PASS
    e=edit(f,b"old",b"new")
    changed=s.apply_token(uid,f,e)
    assert s.inspect(uid,changed,edits=(e,)).preservation is V.UNKNOWN
    assert s.inspect(uid,changed,edits=(e,),original_bytes=raw).preservation is V.PASS
    assert s.inspect(uid,changed,edits=(e,),original_bytes=b"bad").preservation is V.FAIL
    assert s.inspect(uid,replace(f,path="a.loc2")).preservation is V.UNKNOWN

@pytest.mark.parametrize("path,raw",[("a.json",b'{"a":NaN}'),("a.xml",b'<!DOCTYPE a [<!ENTITY x "x">]><a>&x;</a>'),
    ("a.darkest",b'bad header'),("a.json",b'{"x":"\\ud800"}')])
def test_new_malformed_text_blocked_but_exact_old_bytes_preserved(path,raw):
    s=serializer()
    uid=uuid4()
    f=file(path,raw)
    assert s.inspect(uid,f).preservation is V.UNKNOWN
    row=s.inspect(uid,f,base=f)
    assert row.preservation is V.PASS and row.syntax is ParseStatus.ERROR

def test_r01_serializer_rejects_ambiguous_input_and_candidate():
    s=serializer()
    uid=uuid4()
    raw=b'armour: .hp 38 .spd 0'
    f=file("a.darkest",raw)
    with pytest.raises(ValueError,match="result syntax rejected"):
        s.apply_token(uid,f,edit(f,b"38",b"38.spd"))
    assert f.content==raw
    bad=file("a.darkest",b'armour: .hp 38.spd 0')
    with pytest.raises(ValueError,match="input syntax not fully parsed"):
        s.apply_token(uid,bad,edit(bad,b"38.spd",b"38"))
    inspected=s.inspect(uid,bad,base=bad)
    assert inspected.syntax is ParseStatus.ERROR and inspected.preservation is V.PASS
    assert bad.content==b'armour: .hp 38.spd 0'
