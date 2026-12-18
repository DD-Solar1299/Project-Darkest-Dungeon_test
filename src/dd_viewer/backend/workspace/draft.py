"""I08 pure in-memory staging helpers. No filesystem, registry or commit.
Input bytes must come from a trusted test/adapter boundary; no caller self-certification.
"""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.shared.models.workspace import (WorkspaceDraft,WorkspaceSnapshot,WorkspaceFile,WorkspaceOrigin,
    files_fingerprint)
from dd_viewer.shared.models.identity import Fingerprint,require_revision


def copy_origin(origin,content,*,destination):
    if not isinstance(origin,WorkspaceOrigin):
        raise TypeError("exact original reference required")
    file=WorkspaceFile(uuid4(),destination,content,origin)
    if file.fingerprint!=origin.file_ref.fingerprint:
        raise ValueError("original bytes differ from exact reference")
    return file


def new_draft(workspace_id,files=()):
    return WorkspaceDraft(workspace_id,None,None,0,files)


def open_snapshot(snapshot):
    if not isinstance(snapshot,WorkspaceSnapshot):
        raise TypeError("immutable snapshot required")
    return WorkspaceDraft(snapshot.ref.workspace_id,snapshot.ref,files_fingerprint(snapshot.files),0,snapshot.files)


def replace_bytes(draft,*,file_id,expected_generation,expected_fingerprint,content):
    """Synthetic draft change only; NOT a production editing or approval API."""
    if not isinstance(draft,WorkspaceDraft) or not isinstance(expected_fingerprint,Fingerprint):
        raise TypeError("exact draft and fingerprint required")
    require_revision(expected_generation,"expected generation")
    if draft.generation!=expected_generation:
        raise ValueError("stale draft generation")
    found=[f for f in draft.files if f.file_id==file_id]
    if len(found)!=1 or found[0].fingerprint!=expected_fingerprint:
        raise ValueError("stale or unknown copy")
    updated=replace(found[0],content=content)
    if updated==found[0]:
        return draft
    return replace(draft,generation=draft.generation+1,files=tuple(updated if f.file_id==file_id else f for f in draft.files))
