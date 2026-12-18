"""A11 session settings. Explicit bounded patch/preview/CAS; no game effects."""
from dataclasses import replace
from dd_viewer.shared.models.preferences import SettingsPatch,SETTINGS_SECTIONS,SETTINGS_FIELDS
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity


def error(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.IDENTITY,Severity.ERROR,key),))


from dd_viewer.backend.services.common.build_library import BuildLibraryService

from dd_viewer.backend.services.common.comic_library import ComicLibraryService

from dd_viewer.backend.services.common.registered_hero_relations import RegisteredHeroRelationService

class SettingsService(BuildLibraryService,ComicLibraryService,RegisteredHeroRelationService):
    def __init__(self,storage):
        self._storage=storage
        RegisteredHeroRelationService.__init__(self,storage)

    def get(self,section=None):
        if section is not None and section not in {s[0] for s in SETTINGS_SECTIONS}:
            return error(ErrorCode.INVALID_INPUT,"settings.section")
        return Result(ResultStatus.OK,self._storage.settings())

    def validate(self,patch):
        prior=self._storage.settings()
        if not isinstance(patch,SettingsPatch):
            return error(ErrorCode.INVALID_INPUT,"settings.patch")
        if patch.expected_revision!=prior.revision:
            return error(ErrorCode.STALE_REVISION,"settings.stale")
        changes=dict(patch.changes)
        if set(changes)-{k for fields in SETTINGS_FIELDS.values() for k in fields}:
            return error(ErrorCode.UNSUPPORTED,"settings.unsupported")
        try:
            updated=replace(prior,**changes)
        except (ValueError,TypeError):
            return error(ErrorCode.INVALID_INPUT,"settings.invalid")
        return Result(ResultStatus.OK,updated)

    def apply(self,patch):
        prior=self._storage.settings()
        result=self.validate(patch)
        if result.status is not ResultStatus.OK:
            return result
        if prior==result.data:
            return Result(ResultStatus.OK,prior)
        try:
            updated=replace(result.data,revision=prior.revision+1)
            self._storage.replace_settings(prior,updated)
        except (ValueError,OSError):
            return error(ErrorCode.CONFLICT,"settings.not_applied")
        return Result(ResultStatus.OK,updated)

    def reset(self,section,*,expected_revision,confirmed):
        if confirmed is not True:
            return error(ErrorCode.APPROVAL_REQUIRED,"settings.reset_confirmation")
        if section not in SETTINGS_FIELDS and section!="ALL":
            return error(ErrorCode.UNSUPPORTED,"settings.reset_unsupported")
        fields=tuple(k for values in SETTINGS_FIELDS.values() for k in values) if section=="ALL" else SETTINGS_FIELDS[section]
        return self.apply(SettingsPatch(expected_revision,tuple((k,getattr(self._storage.defaults,k)) for k in fields)))

    def history(self):
        return Result(ResultStatus.OK,self._storage.history())

    def remember_search(self,text):
        if not isinstance(text,str) or not text.strip() or len(text)>256:
            return error(ErrorCode.INVALID_INPUT,"history.text")
        prior=self._storage.history()
        if not self._storage.settings().history_enabled:
            return Result(ResultStatus.OK,prior)
        text=text.strip()
        return self._save_history(prior,(text,*tuple(v for v in prior if v.casefold()!=text.casefold()))[:20])

    def _save_history(self,prior,updated):
        try:
            self._storage.replace_history(prior,updated)
        except (ValueError,OSError):
            return error(ErrorCode.CONFLICT,"history.not_applied")
        return Result(ResultStatus.OK,updated)

    def remove_history(self,text):
        prior=self._storage.history()
        return self._save_history(prior,tuple(v for v in prior if v!=text))

    def clear_history(self,*,confirmed):
        if confirmed is not True:
            return error(ErrorCode.APPROVAL_REQUIRED,"history.clear_confirmation")
        return self._save_history(self._storage.history(),())
