"""A11 app-only relation CRUD; independent of A06/A08 and game state."""
from dataclasses import replace
from uuid import UUID,uuid4
from dd_viewer.shared.models.build_library import exact,hero_key
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationDraft,RegisteredRelation,RegisteredRelationItem,RegisteredRelationLookup
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity

def error(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.RELATION,Severity.ERROR,key),))

class RegisteredHeroRelationService:
    def __init__(self,storage):
        self._relation_storage=storage

    def relation_lookup(self,hero_ref):
        try:exact(hero_ref,"hero_class")
        except ValueError:return error(ErrorCode.INVALID_INPUT,"registered_relation.hero_ref")
        library=self._relation_storage.registered_relations()
        key=hero_key(hero_ref)
        rows=[]
        for record in library.records:
            a,b=record.draft.endpoints
            if hero_key(a)==key:selected,other=a,b
            elif hero_key(b)==key:selected,other=b,a
            else:continue
            rows.append(RegisteredRelationItem(record,selected,other,
                "EXACT_SELECTED_REVISION" if selected==hero_ref else "HERO_REVISION_MISMATCH"))
        status="NOT_REGISTERED" if not rows else ("REVISION_MISMATCH" if all(r.selected_revision_status=="HERO_REVISION_MISMATCH" for r in rows) else "USER_REGISTERED")
        projection=RegisteredRelationLookup(hero_ref,library.revision,tuple(rows),status)
        if not rows:return Result(ResultStatus.OK,projection,verification=Verification.UNVERIFIED)
        return Result(ResultStatus.PARTIAL,projection,verification=Verification.UNVERIFIED,
            warnings=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RELATION,Severity.WARNING,"registered_relation.destination_recheck"),))

    def _guard(self,expected_revision,confirmed):
        prior=self._relation_storage.registered_relations()
        if confirmed is not True:return prior,error(ErrorCode.APPROVAL_REQUIRED,"registered_relation.confirmation")
        if type(expected_revision) is not int or prior.revision!=expected_revision:
            return prior,error(ErrorCode.STALE_REVISION,"registered_relation.library_stale")
        return prior,None

    def _commit(self,prior,records,hero_ref):
        try:updated=replace(prior,revision=prior.revision+1,records=records)
        except (ValueError,TypeError):return error(ErrorCode.INVALID_INPUT,"registered_relation.duplicate_or_limit")
        try:self._relation_storage.replace_registered_relations(prior,updated)
        except (ValueError,OSError):return error(ErrorCode.CONFLICT,"registered_relation.not_applied")
        return self.relation_lookup(hero_ref)

    def save_relation(self,hero_ref,draft,*,expected_revision,confirmed,relation_id=None,expected_relation_revision=None):
        prior,err=self._guard(expected_revision,confirmed)
        if err is not None:return err
        try:exact(hero_ref,"hero_class")
        except ValueError:return error(ErrorCode.INVALID_INPUT,"registered_relation.hero_ref")
        if not isinstance(draft,RegisteredRelationDraft) or hero_ref not in draft.endpoints:
            return error(ErrorCode.INVALID_INPUT,"registered_relation.selected_endpoint")
        if relation_id is None:
            if expected_relation_revision is not None:return error(ErrorCode.INVALID_INPUT,"registered_relation.revision")
            return self._commit(prior,(*prior.records,RegisteredRelation(uuid4(),0,draft)),hero_ref)
        old=self._record(prior,hero_ref,relation_id,expected_relation_revision)
        if old is None:return error(ErrorCode.STALE_REVISION,"registered_relation.record_stale")
        # Editing relation text/type does not silently rebind endpoints or their revisions.
        if draft.endpoints!=old.draft.endpoints:
            return error(ErrorCode.INVALID_INPUT,"registered_relation.endpoint_change_requires_new")
        updated=replace(old,revision=old.revision+1,draft=draft)
        return self._commit(prior,tuple(updated if r.relation_id==relation_id else r for r in prior.records),hero_ref)

    def _record(self,prior,hero_ref,relation_id,expected_relation_revision):
        try:exact(hero_ref,"hero_class")
        except ValueError:return None
        if not isinstance(relation_id,UUID) or type(expected_relation_revision) is not int:return None
        return next((r for r in prior.records if r.relation_id==relation_id and r.revision==expected_relation_revision and hero_ref in r.draft.endpoints),None)

    def delete_relation(self,hero_ref,relation_id,*,expected_revision,expected_relation_revision,confirmed):
        prior,err=self._guard(expected_revision,confirmed)
        if err is not None:return err
        # A stale endpoint cannot edit/delete a current relation via the Codex.
        if self._record(prior,hero_ref,relation_id,expected_relation_revision) is None:
            return error(ErrorCode.STALE_REVISION,"registered_relation.record_stale")
        return self._commit(prior,tuple(r for r in prior.records if r.relation_id!=relation_id),hero_ref)
