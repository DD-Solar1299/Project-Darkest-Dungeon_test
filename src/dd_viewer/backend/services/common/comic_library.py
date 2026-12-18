"""A11 app-only staged comics. I11 session CAS; no filesystem, index, network or MCP."""
from dataclasses import replace
from uuid import uuid4,UUID
from dd_viewer.shared.models.build_library import exact,hero_key
from dd_viewer.shared.models.comic_library import ComicDraft,ComicRecord,ComicLookup,ComicObservation
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity

def error(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.RESOURCE,Severity.ERROR,key),))

class ComicLibraryService:
    def comic_lookup(self,hero_ref):
        try:exact(hero_ref,"hero_class")
        except ValueError:return error(ErrorCode.INVALID_INPUT,"comic.hero_ref")
        prior=self._storage.comic_library()
        records=tuple(r for r in prior.records if hero_key(r.draft.hero_ref)==hero_key(hero_ref))
        observations=tuple(ComicObservation(r.comic_id,r.revision,r.draft.origin,len(r.draft.pages),
            tuple(p.digest for p in r.draft.pages),"PROVENANCE_AND_FORMAT_UNVERIFIED" if r.draft.hero_ref==hero_ref else "HERO_REVISION_MISMATCH",r.draft.publisher_url)
            for r in records)
        status="NOT_REGISTERED" if not records else "HERO_REVISION_MISMATCH" if all(r.draft.hero_ref!=hero_ref for r in records) else "STAGED_UNVERIFIED"
        data=ComicLookup(hero_ref,prior.revision,status,observations)
        if not records:return Result(ResultStatus.OK,data,verification=Verification.UNVERIFIED)
        return Result(ResultStatus.PARTIAL,data,warnings=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"comic.display_gate"),),verification=Verification.UNVERIFIED)

    def _comic_guard(self,expected_revision,confirmed):
        prior=self._storage.comic_library()
        if confirmed is not True:return prior,error(ErrorCode.APPROVAL_REQUIRED,"comic.confirmation_required")
        if type(expected_revision) is not int or prior.revision!=expected_revision:return prior,error(ErrorCode.STALE_REVISION,"comic.library_stale")
        return prior,None

    def _comic_commit(self,prior,records,hero_ref):
        try:updated=replace(prior,revision=prior.revision+1,records=records)
        except (ValueError,TypeError):return error(ErrorCode.INVALID_INPUT,"comic.limit_or_duplicate")
        try:self._storage.replace_comic_library(prior,updated)
        except (ValueError,OSError):return error(ErrorCode.CONFLICT,"comic.not_applied")
        return self.comic_lookup(hero_ref)

    def stage_comic(self,draft,*,expected_revision,confirmed,expected_comic_revision=None):
        prior,err=self._comic_guard(expected_revision,confirmed)
        if err is not None:return err
        if not isinstance(draft,ComicDraft):return error(ErrorCode.INVALID_INPUT,"comic.invalid_draft")
        old=next((r for r in prior.records if hero_key(r.draft.hero_ref)==hero_key(draft.hero_ref) and r.draft.origin is draft.origin),None)
        if old is None:
            if expected_comic_revision is not None:return error(ErrorCode.STALE_REVISION,"comic.record_stale")
            record=ComicRecord(uuid4(),0,draft)
            records=(*prior.records,record)
        else:
            if type(expected_comic_revision) is not int or old.revision!=expected_comic_revision:
                return error(ErrorCode.STALE_REVISION,"comic.record_stale")
            record=replace(old,revision=old.revision+1,draft=draft)
            records=tuple(record if r.comic_id==old.comic_id else r for r in prior.records)
        return self._comic_commit(prior,records,draft.hero_ref)

    def _comic_record(self,prior,hero_ref,comic_id,expected_comic_revision):
        try:exact(hero_ref,"hero_class")
        except ValueError:return None
        if not isinstance(comic_id,UUID) or type(expected_comic_revision) is not int:return None
        return next((r for r in prior.records if r.comic_id==comic_id and r.revision==expected_comic_revision and r.draft.hero_ref==hero_ref),None)

    def reorder_comic(self,hero_ref,comic_id,order,*,expected_revision,expected_comic_revision,confirmed):
        prior,err=self._comic_guard(expected_revision,confirmed)
        if err is not None:return err
        record=self._comic_record(prior,hero_ref,comic_id,expected_comic_revision)
        if record is None:return error(ErrorCode.STALE_REVISION,"comic.record_stale")
        pages=record.draft.pages
        if type(order) is not tuple or any(type(i) is not int for i in order) or sorted(order)!=list(range(len(pages))):
            return error(ErrorCode.INVALID_INPUT,"comic.invalid_order")
        updated=replace(record,revision=record.revision+1,draft=replace(record.draft,pages=tuple(pages[i] for i in order)))
        return self._comic_commit(prior,tuple(updated if r.comic_id==comic_id else r for r in prior.records),hero_ref)

    def delete_comic(self,hero_ref,comic_id,*,expected_revision,expected_comic_revision,confirmed):
        prior,err=self._comic_guard(expected_revision,confirmed)
        if err is not None:return err
        record=self._comic_record(prior,hero_ref,comic_id,expected_comic_revision)
        if record is None:return error(ErrorCode.STALE_REVISION,"comic.record_stale")
        return self._comic_commit(prior,tuple(r for r in prior.records if r.comic_id!=comic_id),hero_ref)
