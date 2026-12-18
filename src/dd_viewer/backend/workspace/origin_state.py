"""Pure current source-link observation. Does not modify stored provenance."""
from enum import Enum
from dd_viewer.shared.models.workspace import WorkspaceOrigin
from dd_viewer.shared.models.identity import SourceRef,SourceStatus
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus

class OriginState(str,Enum):
    MATCH="MATCH"
    CHANGED="CHANGED"
    MISSING="MISSING"
    UNKNOWN="UNKNOWN"


def observe_origin(origin,source,file):
    if not isinstance(origin,WorkspaceOrigin):
        raise TypeError("typed stored origin required")
    if not isinstance(source,SourceRef):
        return OriginState.UNKNOWN
    prior=origin.source_ref
    if (source.source_id,source.source_type,source.root_ref,source.mod_id)!=(
        prior.source_id,prior.source_type,prior.root_ref,prior.mod_id):
        return OriginState.UNKNOWN
    if source.source_revision<prior.source_revision:
        return OriginState.UNKNOWN
    if source.status is SourceStatus.MISSING:
        return OriginState.MISSING
    if source.status is not SourceStatus.VALID:
        return OriginState.UNKNOWN
    if not isinstance(file,FileRef) or file.absolute_path is not None or file.source_id!=source.source_id or file.source is not source.source_type or file.path!=origin.file_ref.path:
        return OriginState.UNKNOWN
    if file.read_status is ReadStatus.MISSING:
        return OriginState.MISSING
    if file.read_status is not ReadStatus.PRESENT or file.fingerprint is None:
        return OriginState.UNKNOWN
    if source.source_revision!=prior.source_revision or file.fingerprint!=origin.file_ref.fingerprint or file.file_type is not origin.file_ref.file_type:
        return OriginState.CHANGED
    # File-level match only. An optional RecordRef still needs record validation.
    return OriginState.MATCH
