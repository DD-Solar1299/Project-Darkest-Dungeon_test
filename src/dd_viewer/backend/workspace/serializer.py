"""I08 bounded lexical serialization via trusted composition parser adapter.

No re-emission of parsed trees, no inferred fields or type conversion. Only
Darkest value tokens and JSON string values are edited. XML and unsupported
formats have exact-byte preservation only. No physical writes.
"""
from dataclasses import replace
import json
import re
from dd_viewer.shared.models.workspace import WorkspaceFile
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.parsed import ParseResult,ParseStatus
from dd_viewer.shared.models.serialization import TokenEdit,FileInspection
from dd_viewer.shared.models.validation import RuleVerification

DARKEST=frozenset((FileKind.HERO_INFO,FileKind.HERO_ART,FileKind.EFFECT,FileKind.DARKEST,FileKind.MONSTER_INFO,FileKind.MONSTER_ART,FileKind.DUNGEON_MASH,FileKind.DUNGEON_PROPS))
JSON_KINDS=frozenset((FileKind.BUFF,FileKind.UPGRADE,FileKind.TRINKET,FileKind.TRINKET_SET,FileKind.QUIRK_LIBRARY,FileKind.JSON,FileKind.DUNGEON,FileKind.TOWN_BUILDING))
XML_KINDS=frozenset((FileKind.XML,FileKind.MOD_METADATA))
TEXT=DARKEST|JSON_KINDS|XML_KINDS
MAX_BYTES=8*1024*1024
MAX_EDITS=256
_JSON_STRING=re.compile(rb'"(?:\\.|[^"\\])*"')


class LexicalSerializer:
    def __init__(self,*,classify,parse):
        if not callable(classify) or not callable(parse):
            raise TypeError("trusted parser composition required")
        self._classify=classify
        self._parse=parse

    def kind(self,path):
        return self._classify(path)[0]

    def parse(self,workspace_id,file):
        kind,file_type=self._classify(file.path)
        ref=FileRef(file.path,file_type=file_type,source=SourceType.WORKSPACE,
            exists=True,source_id=workspace_id,fingerprint=file.fingerprint)
        result=self._parse(ref,kind,file.content,expected=file.fingerprint)
        if (not isinstance(result,ParseResult) or result.ref!=ref or result.kind is not kind or
            result.fingerprint!=file.fingerprint or result.raw!=file.content):
            raise ValueError("parser evidence mismatch or input exceeds parser limit")
        return result

    def _darkest_values(self,parsed):
        raw=parsed.raw
        bom=3 if raw.startswith(b"\xef\xbb\xbf") else 0
        text=raw.decode("utf-8-sig")
        lines=text.splitlines(keepends=True)
        offsets=[]
        pos=bom
        for line in lines:
            offsets.append(pos)
            pos+=len(line.encode("utf-8"))
        values=[]
        structure=[]
        for node in parsed.nodes:
            fields=[]
            for field in node.fields:
                tokens=[]
                for token in field.values:
                    line=lines[token.line-1]
                    start=offsets[token.line-1]+len(line[:token.column-1].encode("utf-8"))
                    end=start+len(token.raw.encode("utf-8"))
                    if raw[start:end]!=token.raw.encode("utf-8"):
                        raise ValueError("token byte evidence mismatch")
                    values.append((start,end,token.raw,token.quoted))
                    tokens.append((token.raw,token.quoted))
                fields.append((field.name,tuple(tokens)))
            structure.append((node.name,tuple(fields)))
        return values,tuple(structure)

    def editable_tokens(self,workspace_id,file):
        """Exact lexical spans; bounded UI projection, not an edit authorization."""
        parsed=self.parse(workspace_id,file)
        if parsed.status is not ParseStatus.OK:
            return (),False
        if parsed.kind in DARKEST:
            spans=((a,b,raw) for a,b,raw,_ in self._darkest_values(parsed)[0])
        elif parsed.kind in JSON_KINDS:
            spans=((m.start(),m.end(),m.group().decode("utf-8")) for m in _JSON_STRING.finditer(file.content)
                if not file.content[m.end():].lstrip(b" \t\r\n").startswith(b":"))
        else:
            return (),False
        rows=[]
        truncated=False
        for a,b,raw in spans:
            if len(raw)>256:
                truncated=True
                continue
            if len(rows)>=250:
                truncated=True
                break
            rows.append((a,b,raw))
        return tuple(rows),truncated

    def apply_token(self,workspace_id,file,edit):
        if not isinstance(file,WorkspaceFile) or not isinstance(edit,TokenEdit):
            raise TypeError("typed file/edit required")
        if edit.file_id!=file.file_id or edit.expected!=file.fingerprint or edit.end>len(file.content):
            raise ValueError("stale file or invalid span")
        if len(file.content)-edit.end+edit.start+len(edit.replacement)>MAX_BYTES:
            raise ValueError("serialized size limit")
        parsed=self.parse(workspace_id,file)
        if parsed.status is not ParseStatus.OK:
            raise ValueError("input syntax not fully parsed")
        if parsed.kind in DARKEST:
            values,structure=self._darkest_values(parsed)
            matches=[v for v in values if v[:2]==(edit.start,edit.end)]
            if len(matches)!=1:
                raise ValueError("edit is not an exact parsed value token")
            old=matches[0]
            replacement=edit.replacement.decode("utf-8",errors="strict")
            if len(replacement.splitlines())!=1 or "\r" in replacement or "\n" in replacement:
                raise ValueError("multiline token not supported")
            candidate=replace(file,content=file.content[:edit.start]+edit.replacement+file.content[edit.end:])
            after=self.parse(workspace_id,candidate)
            if after.status is not ParseStatus.OK:
                raise ValueError("result syntax rejected")
            after_values,after_structure=self._darkest_values(after)
            expected=[]
            index=0
            for name,fields in structure:
                next_fields=[]
                for field_name,tokens in fields:
                    next_tokens=[]
                    for raw,quoted in tokens:
                        token=values[index]
                        index+=1
                        next_tokens.append((replacement,quoted) if token==old else (raw,quoted))
                    next_fields.append((field_name,tuple(next_tokens)))
                expected.append((name,tuple(next_fields)))
            if tuple(expected)!=after_structure:
                raise ValueError("edit altered token/field/record structure")
            if sum(v[:2]==(edit.start,edit.start+len(edit.replacement)) for v in after_values)!=1:
                raise ValueError("replacement token boundary changed")
        elif parsed.kind in JSON_KINDS:
            matches=[m for m in _JSON_STRING.finditer(file.content) if m.span()==(edit.start,edit.end)]
            if len(matches)!=1 or file.content[edit.end:].lstrip(b" \t\r\n").startswith(b":"):
                raise ValueError("only exact JSON string values supported, not keys")
            if not _JSON_STRING.fullmatch(edit.replacement):
                raise ValueError("exact JSON string token required")
            value=json.loads(edit.replacement.decode("utf-8",errors="strict"))
            if type(value) is not str:
                raise ValueError("JSON string required")
            value.encode("utf-8",errors="strict")
            candidate=replace(file,content=file.content[:edit.start]+edit.replacement+file.content[edit.end:])
            after=self.parse(workspace_id,candidate)
            if after.status is not ParseStatus.OK:
                raise ValueError("result syntax rejected")
        else:
            raise ValueError("format has no verified lexical edit adapter")
        if candidate==file:
            raise ValueError("no-op token edit")
        return candidate

    def inspect(self,workspace_id,file,*,base=None,edits=(),original_bytes=None,baseline_available=True):
        """Recompute exact candidate from trusted baseline, never accept a success flag."""
        kind=self.kind(file.path)
        syntax=ParseStatus.ERROR
        try:
            if kind in TEXT:
                syntax=self.parse(workspace_id,file).status
            else:
                syntax=ParseStatus.UNSUPPORTED
        except (ValueError,TypeError,UnicodeError,RecursionError):
            syntax=ParseStatus.ERROR
        state=RuleVerification.UNKNOWN
        reason="baseline_unavailable"
        try:
            if not baseline_available:
                pass
            elif type(edits) is not tuple or len(edits)>MAX_EDITS or any(not isinstance(e,TokenEdit) or e.file_id!=file.file_id for e in edits):
                state,reason=RuleVerification.FAIL,"invalid_edit_sequence"
            elif base is not None:
                if (base.file_id,base.path,base.origin)!=(file.file_id,file.path,file.origin):
                    state,reason=RuleVerification.FAIL,"copy_identity_or_origin_changed"
                else:
                    state,reason=self._compare(workspace_id,base,file,edits)
            elif file.origin is not None:
                if self.kind(file.origin.file_ref.path) is not kind:
                    state,reason=RuleVerification.UNKNOWN,"origin_format_changed"
                elif file.fingerprint==file.origin.file_ref.fingerprint and not edits:
                    state,reason=RuleVerification.PASS,"exact_origin_bytes_preserved"
                elif type(original_bytes) is bytes:
                    original=replace(file,content=original_bytes)
                    if original.fingerprint!=file.origin.file_ref.fingerprint:
                        state,reason=RuleVerification.FAIL,"origin_fingerprint_mismatch"
                    else:
                        state,reason=self._compare(workspace_id,original,file,edits)
                else:
                    state,reason=RuleVerification.UNKNOWN,"exact_original_bytes_required"
            elif not edits and kind in TEXT and syntax is ParseStatus.OK:
                state,reason=RuleVerification.PASS,"new_text_syntax_preserved"
            else:
                state,reason=RuleVerification.UNKNOWN,"new_or_changed_format_not_verified"
        except (ValueError,TypeError,UnicodeError,RecursionError):
            state,reason=RuleVerification.FAIL,"lexical_replay_failed"
        return FileInspection(file.file_id,file.path,file.fingerprint,kind,syntax,state,reason)

    def _compare(self,workspace_id,base,file,edits):
        if not edits:
            return ((RuleVerification.PASS,"exact_base_bytes_preserved") if base==file else
                (RuleVerification.UNKNOWN,"unproven_changed_bytes"))
        current=base
        for edit in edits:
            current=self.apply_token(workspace_id,current,edit)
        if current!=file:
            return RuleVerification.FAIL,"replayed_bytes_mismatch"
        return RuleVerification.PASS,"exact_lexical_replay"
