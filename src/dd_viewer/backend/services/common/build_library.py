"""A11 logical library methods; no game/index access. Only the share file touches the disk."""
from dataclasses import replace
from datetime import datetime,timezone
from pathlib import Path
from uuid import uuid4,UUID
from dd_viewer.shared.models.build_library import BuildDraft,BuildRecord,UserHeroMetadata,hero_key
from dd_viewer.shared.models.build_share import MAX_BYTES,SUFFIX,ShareError,from_text,to_text
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity

def error(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.IDENTITY,Severity.ERROR,key),))

class BuildLibraryService:
    def build_library(self):
        return Result(ResultStatus.OK,self._storage.build_library())

    def _commit_library(self,prior,updated):
        try:self._storage.replace_build_library(prior,replace(updated,revision=prior.revision+1))
        except (ValueError,OSError):return error(ErrorCode.CONFLICT,"build.library_not_applied")
        return self.build_library()

    def _guard_library(self,expected_revision,confirmed):
        prior=self._storage.build_library()
        if confirmed is not True:return prior,error(ErrorCode.APPROVAL_REQUIRED,"build.library_confirmation")
        if type(expected_revision) is not int or expected_revision!=prior.revision:
            return prior,error(ErrorCode.STALE_REVISION,"build.library_stale")
        return prior,None

    def save_hero_metadata(self,value,*,expected_revision,confirmed):
        prior,err=self._guard_library(expected_revision,confirmed)
        if err is not None:return err
        if not isinstance(value,UserHeroMetadata):return error(ErrorCode.INVALID_INPUT,"build.metadata_invalid")
        key=hero_key(value.hero_ref)
        previous=tuple(x for x in prior.metadata if hero_key(x.hero_ref)!=key)
        if len(previous)>=1000:return error(ErrorCode.INVALID_INPUT,"build.metadata_limit")
        updated=replace(prior,metadata=(*previous,value))
        return self._commit_library(prior,updated)

    def save_build(self,draft,*,expected_revision,confirmed,build_id=None,expected_build_revision=None):
        prior,err=self._guard_library(expected_revision,confirmed)
        if err is not None:return err
        if not isinstance(draft,BuildDraft):return error(ErrorCode.INVALID_INPUT,"build.invalid_draft")
        now=datetime.now(timezone.utc).isoformat()
        if build_id is None:
            if expected_build_revision is not None or len(prior.records)>=1000:
                return error(ErrorCode.INVALID_INPUT,"build.library_limit_or_revision")
            record=BuildRecord(uuid4(),0,draft,now,now)
            updated=replace(prior,records=(*prior.records,record))
        else:
            old=next((x for x in prior.records if x.build_id==build_id),None)
            if not isinstance(build_id,UUID) or old is None or type(expected_build_revision) is not int or old.revision!=expected_build_revision:
                return error(ErrorCode.STALE_REVISION,"build.record_stale")
            if hero_key(old.draft.hero_ref)!=hero_key(draft.hero_ref):
                return error(ErrorCode.INVALID_INPUT,"build.hero_identity_change")
            record=replace(old,revision=old.revision+1,draft=draft,updated_at=now)
            updated=replace(prior,records=tuple(record if x.build_id==build_id else x for x in prior.records))
        return self._commit_library(prior,updated)

    def copy_build(self,build_id,name,*,expected_revision,expected_build_revision,confirmed):
        prior,err=self._guard_library(expected_revision,confirmed)
        if err is not None:return err
        old=next((x for x in prior.records if x.build_id==build_id),None)
        if not isinstance(build_id,UUID) or old is None or type(expected_build_revision) is not int or old.revision!=expected_build_revision:
            return error(ErrorCode.STALE_REVISION,"build.record_stale")
        try:draft=replace(old.draft,name=name)
        except ValueError:return error(ErrorCode.INVALID_INPUT,"build.invalid_name")
        return self.save_build(draft,expected_revision=expected_revision,confirmed=True)

    def delete_build(self,build_id,*,expected_revision,expected_build_revision,confirmed):
        prior,err=self._guard_library(expected_revision,confirmed)
        if err is not None:return err
        old=next((x for x in prior.records if x.build_id==build_id),None)
        if not isinstance(build_id,UUID) or old is None or type(expected_build_revision) is not int or old.revision!=expected_build_revision:
            return error(ErrorCode.STALE_REVISION,"build.record_stale")
        return self._commit_library(prior,replace(prior,records=tuple(x for x in prior.records if x.build_id!=build_id)))

    # -- share file (HB-U03) ------------------------------------------
    def save_build_file(self,build,folder,*,sources=()):
        """{"path","refused"}: one new file. ``sources``: registered folders, which are never written."""
        from dd_viewer.backend.settings.new_file import refused_folder,write_new
        from dd_viewer.bootstrap import _export_guard
        from dd_viewer.modules import app_context
        context=app_context()
        refused=refused_folder(folder,guard=_export_guard(context.protected_roots,context.app_root),sources=sources)
        if refused or not Path(folder).is_dir():
            return {"path":None,"refused":refused or "no_folder"}
        return {"path":str(write_new(folder,build.name,SUFFIX,to_text(build).encode("utf-8"))),"refused":None}

    def open_build_file(self,path):
        """SharedBuild, or ShareError with the reason."""
        try:
            with open(path,"rb") as handle:data=handle.read(MAX_BYTES+1)
        except OSError as error:raise ShareError("unreadable") from error
        if len(data)>MAX_BYTES:raise ShareError("not_a_build")
        try:return from_text(data.decode("utf-8-sig"))
        except UnicodeDecodeError as error:raise ShareError("not_a_build") from error
