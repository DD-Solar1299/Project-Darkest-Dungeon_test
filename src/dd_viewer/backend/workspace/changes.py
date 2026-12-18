"""I08 pure atomic byte-group projection and reversible deltas."""
from dataclasses import replace
import json
from dd_viewer.shared.models.changes import ChangeSet,ChangeEntry,ChangeOperation
from dd_viewer.shared.models.workspace import WorkspaceDraft,validated_files


def span_change(file,start,end,replacement):
    if type(start) is not int or type(end) is not int or not 0<=start<=end<=len(file.content) or type(replacement) is not bytes:
        raise ValueError("exact byte span and immutable replacement required")
    after=replace(file,content=file.content[:start]+replacement+file.content[end:])
    return ChangeEntry(ChangeOperation.MODIFY,file,after,(start,end))


def project_entries(draft,entries,*,reverse=False):
    """No mutation of input. Validate every intermediate state; entire group succeeds or fails."""
    files={f.file_id:f for f in draft.files}
    for entry in reversed(entries) if reverse else entries:
        before,after=(entry.after,entry.before) if reverse else (entry.before,entry.after)
        if files.get(entry.file_id)!=before:
            raise ValueError("exact before-state mismatch")
        if after is None:
            del files[entry.file_id]
        else:
            files[entry.file_id]=after
        validated_files(tuple(files.values()))
    return replace(draft,generation=draft.generation+1,files=tuple(files.values()))


def project_changes(draft,changes):
    if not isinstance(draft,WorkspaceDraft) or not isinstance(changes,ChangeSet):
        raise TypeError("typed draft and changes required")
    if (draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint)!=(
        changes.workspace_id,changes.base_ref,changes.draft_generation,changes.input_fingerprint):
        raise ValueError("stale or unrelated change group")
    used={f.file_id for f in draft.files}
    for entry in changes.entries:
        if entry.operation is ChangeOperation.ADD:
            if entry.file_id in used:
                raise ValueError("copy identity cannot be reused")
            used.add(entry.file_id)
    result=project_entries(draft,changes.entries)
    if result.files==draft.files:
        raise ValueError("net no-op group")
    return result


def history_cost(changes):
    """Deterministic conservative logical byte count, not Python heap measurement.
    Count each before/after payload plus canonical metadata, even if shared.
    """
    return len(json.dumps(changes.canonical(),ensure_ascii=False,separators=(",",":")).encode("utf-8"))+sum(
        len(f.content) for e in changes.entries for f in (e.before,e.after) if f is not None)
