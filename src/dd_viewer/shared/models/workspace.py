"""Pure Workspace snapshot contracts. No physical paths, I/O or authority."""
from dataclasses import dataclass,field
from uuid import UUID
from hashlib import sha256
import json
from dd_viewer.shared.models.identity import (SourceRef,SourceType,RecordRef,Fingerprint,
    require_uuid,require_revision,require_text)
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus,_relative_path

ORIGINAL_TYPES=frozenset((SourceType.BASE_GAME,SourceType.LOCAL_MOD,SourceType.STEAM_MOD,SourceType.USER_CUSTOM))


def _digest(value):
    return Fingerprint(sha256(json.dumps(value,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode("utf-8")).hexdigest())


@dataclass(frozen=True,slots=True)
class WorkspaceRef:
    """Only a committed immutable revision. Drafts have their own descriptor."""
    workspace_id: UUID
    revision: int

    def __post_init__(self):
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.revision,"revision")


@dataclass(frozen=True,slots=True)
class WorkspaceOrigin:
    source_ref: SourceRef
    file_ref: FileRef
    record_ref: RecordRef|None=None

    def __post_init__(self):
        source,file=self.source_ref,self.file_ref
        if not isinstance(source,SourceRef) or source.source_type not in ORIGINAL_TYPES:
            raise ValueError("explicit original game/mod source required")
        if not isinstance(file,FileRef):
            raise TypeError("typed original file required")
        file.require_exact()
        if (file.absolute_path is not None or file.read_status is not ReadStatus.PRESENT or file.fingerprint is None or
            file.source_id!=source.source_id or file.source is not source.source_type):
            raise ValueError("exact redacted present original fingerprint required")
        if self.record_ref is not None:
            ref=self.record_ref
            if (not isinstance(ref,RecordRef) or ref.record_revision is None or ref.source_id!=source.source_id
                or ref.source is not source.source_type or ref.source_mod_id!=source.mod_id):
                raise ValueError("exact matching source record required")

    def canonical(self):
        s,f,r=self.source_ref,self.file_ref,self.record_ref
        return [str(s.source_id),s.source_type.value,str(s.root_ref),s.source_revision,s.mod_id,
            f.path,f.file_type.value,f.fingerprint.digest,
            None if r is None else [str(r.record_id),r.entity_type,r.data_id,r.record_revision]]


@dataclass(frozen=True,slots=True)
class WorkspaceFile:
    """Copy identity independent of origin, with immutable byte payload.
    Bytes are an in-memory test projection, not supported serialization.
    """
    file_id: UUID
    path: str
    content: bytes=field(repr=False)
    origin: WorkspaceOrigin|None=None

    def __post_init__(self):
        require_uuid(self.file_id,"copy file_id")
        if not _relative_path(self.path):
            raise ValueError("canonical relative workspace path required")
        if type(self.content) is not bytes:
            raise TypeError("immutable bytes required")
        if self.origin is not None:
            if not isinstance(self.origin,WorkspaceOrigin):
                raise TypeError("typed origin required")
            if self.origin.record_ref is not None and self.file_id==self.origin.record_ref.record_id:
                raise ValueError("copy identity must be independent")
            if self.file_id in (self.origin.source_ref.source_id,self.origin.source_ref.root_ref):
                raise ValueError("copy identity must be independent")

    @property
    def fingerprint(self):
        return Fingerprint(sha256(self.content).hexdigest())

    def canonical(self):
        return [str(self.file_id),self.path,self.fingerprint.digest,len(self.content),
            self.origin.canonical() if self.origin else None]


def validated_files(files):
    if not isinstance(files,(tuple,list)) or any(not isinstance(f,WorkspaceFile) for f in files):
        raise TypeError("typed workspace file collection required")
    files=tuple(sorted(files,key=lambda f:(f.path.casefold(),f.path)))
    seen=set()
    directories={}
    ids=set()
    for f in files:
        key=f.path.casefold()
        if key in seen or key in directories or f.file_id in ids:
            raise ValueError("duplicate workspace file identity or path collision")
        parts=f.path.split("/")
        for i in range(1,len(parts)):
            parent="/".join(parts[:i])
            folded=parent.casefold()
            if folded in seen or (folded in directories and directories[folded]!=parent):
                raise ValueError("file/directory or case-variant path collision")
            directories[folded]=parent
        seen.add(key)
        ids.add(f.file_id)
    return files


def files_fingerprint(files):
    return _digest([f.canonical() for f in validated_files(files)])


@dataclass(frozen=True,slots=True)
class WorkspaceSnapshot:
    ref: WorkspaceRef
    parent_revision: int|None
    transaction_id: UUID
    files: tuple[WorkspaceFile,...]

    def __post_init__(self):
        if not isinstance(self.ref,WorkspaceRef):
            raise TypeError("typed committed reference required")
        require_uuid(self.transaction_id,"transaction_id")
        if self.ref.revision==0:
            if self.parent_revision is not None:
                raise ValueError("initial revision has no parent")
        elif type(self.parent_revision) is not int or self.parent_revision!=self.ref.revision-1:
            raise ValueError("committed parent must be prior revision")
        object.__setattr__(self,"files",validated_files(self.files))

    @property
    def fingerprint(self):
        return _digest([str(self.ref.workspace_id),self.ref.revision,self.parent_revision,
            str(self.transaction_id),files_fingerprint(self.files).digest])


@dataclass(frozen=True,slots=True)
class WorkspaceDraft:
    workspace_id: UUID
    base_ref: WorkspaceRef|None
    base_fingerprint: Fingerprint|None
    generation: int
    files: tuple[WorkspaceFile,...]

    def __post_init__(self):
        require_uuid(self.workspace_id,"workspace_id")
        require_revision(self.generation,"generation")
        if self.base_ref is None:
            if self.base_fingerprint is not None:
                raise ValueError("uncommitted draft cannot claim base fingerprint")
        elif (not isinstance(self.base_ref,WorkspaceRef) or self.base_ref.workspace_id!=self.workspace_id
            or not isinstance(self.base_fingerprint,Fingerprint)):
            raise ValueError("exact base reference and file fingerprint required")
        object.__setattr__(self,"files",validated_files(self.files))

    @property
    def fingerprint(self):
        return _digest([str(self.workspace_id),None if self.base_ref is None else self.base_ref.revision,
            None if self.base_fingerprint is None else self.base_fingerprint.digest,self.generation,files_fingerprint(self.files).digest])

    @property
    def dirty(self):
        return self.base_ref is None or files_fingerprint(self.files)!=self.base_fingerprint
