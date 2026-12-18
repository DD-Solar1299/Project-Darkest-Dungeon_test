"""HD-U01 app-owned staged comic data. No external-path loading or game edits."""
from dataclasses import dataclass,field
from enum import Enum
from hashlib import sha256
from urllib.parse import urlsplit
from uuid import UUID
from dd_viewer.shared.models.build_library import exact,hero_key
from dd_viewer.shared.models.identity import RecordRef,SourceType,require_uuid,require_revision
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus

# Provisional session limits, not final product acceptance thresholds.
MAX_COMIC_PAGES=32
MAX_COMIC_PAGE_BYTES=4*1024*1024
MAX_COMIC_BYTES=32*1024*1024
MAX_LIBRARY_BYTES=128*1024*1024
MAX_COMICS=128

class ComicOrigin(str,Enum):
    PUBLISHER_OFFICIAL="PUBLISHER_OFFICIAL"
    HERO_MOD_INCLUDED="HERO_MOD_INCLUDED"

MOD_SOURCES=(SourceType.LOCAL_MOD,SourceType.STEAM_MOD,SourceType.USER_CUSTOM)

def publisher_reference(value):
    # A citation, never a loadable asset or proof of official authorship.
    if not isinstance(value,str) or not 1<=len(value)<=2048 or any(ord(c)<33 or ord(c)==127 for c in value):
        raise ValueError("bounded publisher citation required")
    url=urlsplit(value)
    if url.scheme!="https" or not url.hostname or url.username is not None or url.password is not None or "\\" in value:
        raise ValueError("HTTPS provenance citation required")

def mod_file(ref,hero):
    if (not isinstance(ref,FileRef) or ref.source_id!=hero.source_id or ref.source!=hero.source
        or ref.absolute_path is not None or ref.read_status is not ReadStatus.PRESENT or ref.fingerprint is None):
        raise ValueError("exact same-source provenance required")
    ref.require_exact()

@dataclass(frozen=True,slots=True)
class ComicPage:
    payload: bytes=field(repr=False)
    source_file: FileRef|None=None
    def __post_init__(self):
        if type(self.payload) is not bytes or not 1<=len(self.payload)<=MAX_COMIC_PAGE_BYTES:
            raise ValueError("bounded immutable page bytes required")
        if self.source_file is not None and not isinstance(self.source_file,FileRef):
            raise ValueError("typed provenance required")
    @property
    def digest(self):
        return sha256(self.payload).hexdigest()

@dataclass(frozen=True,slots=True)
class ComicDraft:
    hero_ref: RecordRef
    origin: ComicOrigin
    pages: tuple[ComicPage,...]
    publisher_url: str|None=None
    hero_info: FileRef|None=None
    def __post_init__(self):
        exact(self.hero_ref,"hero_class")
        if not isinstance(self.origin,ComicOrigin):
            raise ValueError("unsupported origin")
        if type(self.pages) is not tuple or not 1<=len(self.pages)<=MAX_COMIC_PAGES or any(not isinstance(p,ComicPage) for p in self.pages):
            raise ValueError("bounded ordered comic pages required")
        if self.byte_count>MAX_COMIC_BYTES or len({p.digest for p in self.pages})!=len(self.pages):
            raise ValueError("duplicate pages or byte limit")
        if self.origin is ComicOrigin.PUBLISHER_OFFICIAL:
            publisher_reference(self.publisher_url)
            if self.hero_info is not None or any(p.source_file is not None for p in self.pages):
                raise ValueError("publisher and mod provenance cannot be mixed")
        else:
            if self.publisher_url is not None or self.hero_ref.source not in MOD_SOURCES:
                raise ValueError("hero mod required, not a standalone comic mod")
            mod_file(self.hero_info,self.hero_ref)
            folder,_,filename=self.hero_info.path.rpartition("/")
            key=self.hero_ref.data_id
            if not folder or filename!=key+".info.darkest" or not (folder=="heroes/"+key or folder.endswith("/heroes/"+key)):
                raise ValueError("exact hero definition provenance required")
            for page in self.pages:
                mod_file(page.source_file,self.hero_ref)
                if not page.source_file.path.startswith(folder+"/") or page.source_file.path==self.hero_info.path or page.digest!=page.source_file.fingerprint.digest:
                    raise ValueError("page must match claimed hero folder and fingerprint")
    @property
    def byte_count(self):
        return sum(len(p.payload) for p in self.pages)

@dataclass(frozen=True,slots=True)
class ComicRecord:
    comic_id: UUID
    revision: int
    draft: ComicDraft
    def __post_init__(self):
        require_uuid(self.comic_id,"comic id")
        require_revision(self.revision,"comic revision")
        if not isinstance(self.draft,ComicDraft):raise ValueError("typed draft required")

@dataclass(frozen=True,slots=True)
class ComicLibrary:
    revision: int=0
    records: tuple[ComicRecord,...]=()
    def __post_init__(self):
        require_revision(self.revision,"library revision")
        if type(self.records) is not tuple or len(self.records)>MAX_COMICS or any(not isinstance(r,ComicRecord) for r in self.records):
            raise ValueError("bounded comic records required")
        if len({r.comic_id for r in self.records})!=len(self.records) or len({(hero_key(r.draft.hero_ref),r.draft.origin) for r in self.records})!=len(self.records):
            raise ValueError("duplicate comic identity")
        if sum(r.draft.byte_count for r in self.records)>MAX_LIBRARY_BYTES:
            raise ValueError("library byte limit")

@dataclass(frozen=True,slots=True)
class ComicObservation:
    comic_id: UUID
    revision: int
    origin: ComicOrigin
    page_count: int
    page_digests: tuple[str,...]
    status: str
    publisher_url: str|None=None

@dataclass(frozen=True,slots=True)
class ComicLookup:
    hero_ref: RecordRef
    library_revision: int
    status: str
    candidates: tuple[ComicObservation,...]=()
    # Only staged claims exist until trusted ingestion, author/source checks
    # and format/decoder verification. Never expose staged bytes to Codex.
    display_allowed: bool=False
