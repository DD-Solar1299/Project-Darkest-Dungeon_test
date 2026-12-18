"""HD-U01 staged byte-only app state; no real comic images or provenance claims."""
from dataclasses import replace
from hashlib import sha256
from uuid import uuid4
import pytest
from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.services.common.settings import SettingsService
from dd_viewer.shared.models.preferences import SettingsSnapshot
from dd_viewer.shared.models.identity import RecordRef,SourceType,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.comic_library import ComicOrigin,ComicDraft,ComicPage,MAX_COMIC_PAGE_BYTES
from dd_viewer.shared.contracts.result import ResultStatus

def hero(source=SourceType.LOCAL_MOD):
    return RecordRef("hero_class",uuid4(),"alpha",source,uuid4(),record_revision=1)

def provenance(h,path,raw):
    return FileRef(path,source=h.source,source_id=h.source_id,exists=True,fingerprint=Fingerprint(sha256(raw).hexdigest()))

def official(h):
    return ComicDraft(h,ComicOrigin.PUBLISHER_OFFICIAL,(ComicPage(b"synthetic-page-1"),ComicPage(b"synthetic-page-2")),
        publisher_url="https://example.invalid/publisher-provenance")

def mod(h):
    info=provenance(h,"heroes/alpha/alpha.info.darkest",b"info")
    raw=b"synthetic-mod-page"
    page=ComicPage(raw,provenance(h,"heroes/alpha/extra/page",raw))
    return ComicDraft(h,ComicOrigin.HERO_MOD_INCLUDED,(page,),hero_info=info)

def service():
    return SettingsService(SessionPreferencesStorage(SettingsSnapshot()))

def test_comic_session_lifecycle_and_exact_scope():
    s=service()
    h=hero()
    d=official(h)
    assert s.comic_lookup(h).data.status=="NOT_REGISTERED"
    assert s.stage_comic(d,expected_revision=0,confirmed=False).status is ResultStatus.ERROR
    a=s.stage_comic(d,expected_revision=0,confirmed=True)
    assert a.status is ResultStatus.PARTIAL and a.data.status=="STAGED_UNVERIFIED" and not a.data.display_allowed
    assert not hasattr(a.data.candidates[0],"payload")
    c=a.data.candidates[0]
    assert c.origin is ComicOrigin.PUBLISHER_OFFICIAL
    assert s.stage_comic(d,expected_revision=0,confirmed=True).status is ResultStatus.ERROR
    assert s.stage_comic(d,expected_revision=1,confirmed=True).status is ResultStatus.ERROR
    reordered=s.reorder_comic(h,c.comic_id,(1,0),expected_revision=1,expected_comic_revision=0,confirmed=True)
    assert reordered.data.candidates[0].page_digests==tuple(reversed(c.page_digests))
    assert s.reorder_comic(h,c.comic_id,(1,1),expected_revision=2,expected_comic_revision=1,confirmed=True).status is ResultStatus.ERROR
    b=s.stage_comic(d,expected_revision=2,expected_comic_revision=1,confirmed=True)
    assert b.data.candidates[0].revision==2 and b.data.candidates[0].page_digests==c.page_digests
    assert s.comic_lookup(hero()).data.status=="NOT_REGISTERED"
    assert s.comic_lookup(replace(h,record_revision=2)).data.status=="HERO_REVISION_MISMATCH"
    m=s.stage_comic(mod(h),expected_revision=3,confirmed=True)
    assert len(m.data.candidates)==2 and not m.data.display_allowed
    assert s.delete_comic(h,c.comic_id,expected_revision=4,expected_comic_revision=2,confirmed=False).status is ResultStatus.ERROR
    removed=s.delete_comic(h,c.comic_id,expected_revision=4,expected_comic_revision=2,confirmed=True)
    assert len(removed.data.candidates)==1 and removed.data.candidates[0].origin is ComicOrigin.HERO_MOD_INCLUDED
    assert service().comic_lookup(h).data.status=="NOT_REGISTERED"

def test_comic_origin_and_claim_boundaries():
    h=hero()
    d=mod(h)
    assert set(ComicOrigin)=={ComicOrigin.PUBLISHER_OFFICIAL,ComicOrigin.HERO_MOD_INCLUDED}
    for kind in ("FAN_ART","STANDALONE_COMIC_MOD","USER_CREATED"):
        with pytest.raises(ValueError):replace(d,origin=kind)
    with pytest.raises(ValueError):replace(official(h),publisher_url="file:///outside")
    with pytest.raises(ValueError):replace(d,hero_ref=hero())
    with pytest.raises(ValueError):mod(hero(SourceType.BASE_GAME))
    page=d.pages[0]
    with pytest.raises(ValueError):replace(d,pages=(replace(page,source_file=replace(page.source_file,path="other/page")),))
    with pytest.raises(ValueError):replace(d,pages=(replace(page,payload=b"tampered"),))
    with pytest.raises(ValueError):replace(d,pages=(replace(page,source_file=replace(page.source_file,absolute_path="C:/outside")),))
    with pytest.raises(ValueError):ComicPage(b"x"*(MAX_COMIC_PAGE_BYTES+1))
    with pytest.raises(ValueError):replace(d,pages=(page,page))
