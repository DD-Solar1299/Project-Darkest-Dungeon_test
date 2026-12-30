"""Trusted composition adapter for local P01 intents and fixed I12 RefreshSource.
One owning thread, no Qt. A01 and A05 remain independent; no service-to-service
registration/index call. The fixed refresh handler consumes A04. No disk storage.
"""
from dataclasses import replace
import sqlite3
from pathlib import Path
from uuid import uuid4
from dd_viewer.shared.contracts.read_session import ReadOperation,ReadCommand,SourceRow,CandidateView,SourceUpdate,SOURCE_TYPES
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.contracts.workspace_copy import CopyIntent
from dd_viewer.shared.contracts.workspace_project import ProjectIntent
from dd_viewer.shared.contracts.workspace_store import StoreIntent
from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent
from dd_viewer.shared.models.hero_skins import SkinScanResult
from dd_viewer.shared.models.identity import SourceStatus,SourceType,RevisionContext
from dd_viewer.shared.models.mod_manager import ModFolderView
from dd_viewer.shared.models.refresh_plan import RefreshNeed
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.contracts.query import Page
from dd_viewer.backend.io_readonly import picked_path
from dd_viewer.backend.services.common.mod_drop import WORKSHOP_FOLDER,add_mods,default_candidates,look
from dd_viewer.backend.services.common.source import RegistrationRefused
from dd_viewer.backend.settings.default_paths import DefaultPathStorage
from dd_viewer.backend.discovery.sources import OVERWRITE,source_note
from dd_viewer.shared.errors import ErrorCode,ErrorCategory,ErrorInfo,Severity


def problem(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.TASK,Severity.ERROR,key),))


class LocalReadSession:
    def __init__(self,source,registry,index,search,close_index,*,protected_roots=(),viewer=None,workspace=None,workspace_copy=None,localization=None,catalog=None,translation=None,module_services=None,default_paths=None):
        self._source=source
        self._registry=registry
        self._index=index
        self._search=search
        self._viewer=viewer
        self._localization=localization
        self._catalog=catalog
        self._translation=translation
        self._module_services=dict(module_services or {})   # read_scope -> service
        self._workspace=workspace
        self._workspace_copy=workspace_copy
        self._close_index=close_index
        self._protected_roots=tuple(Path(p) for p in protected_roots)
        self._candidate=None
        self._observations={}
        self._states={}
        self._counts={}
        self._generation={}
        self._blocked=set()
        self._notes={}
        self._restored=False
        self._default_paths=default_paths if default_paths is not None else DefaultPathStorage()
        self._looked=False           # for the default folders

    def _restore(self,cancelled):
        """Once per run: sources read in an earlier run are usable at once. A folder whose files look different
        keeps its old content on the screens and is named as changed; nothing is read again here."""
        saved=getattr(self._index,"saved_sources",dict)()
        if not saved:
            return
        scopes={s.ref.source_id:s for s in self._source.list_scopes()}
        self._index.reconcile_retired_sources(self._registry.snapshot().retired_source_ids,
            expected_index_revision=self._index.plan_refresh(()).index_revision)
        usable=[]
        for sid,(revision,generation,stale,files) in saved.items():
            self._generation[sid]=generation
            scope=scopes.get(sid)
            if scope is None:
                continue
            self._blocked.add(sid)              # until the folder proves to be the one that was read
            if (scope.ref.source_revision!=revision or not scope.root.is_dir()
                    or self._index.plan_refresh((scope,)).items[0].need not in (RefreshNeed.READY,RefreshNeed.NEEDS_REFRESH)):
                continue
            observation,valid=self._source.revalidate(sid)
            if valid:
                self._observations[sid]=observation.status
                usable.append((scope,stale,files))
        # The listings are read a few folders at a time; the index itself is asked by this thread only.
        fresh=self._index.unchanged([scope for scope,stale,_ in usable if not stale],cancelled)
        for scope,stale,files in usable:
            sid=scope.ref.source_id
            self._blocked.discard(sid)
            self._counts[sid]=files
            self._states[sid]="STALE" if stale else "READY" if sid in fresh else "CHANGED"

    def _note(self,scope):
        key=(scope.ref.source_id,scope.ref.source_revision)
        if key not in self._notes:
            try:
                self._notes[key]=source_note(scope.root,scope.ref.source_type) if scope.root.is_dir() else ""
            except OSError:
                return ""
        return self._notes[key]

    def _rows(self):
        used={s.ref.source_id for s in self._source.used_scopes()}
        return tuple(SourceRow(s.ref,str(s.root),self._observations.get(s.ref.source_id,s.ref.status),
            self._states.get(s.ref.source_id,"NOT_SCANNED"),self._counts.get(s.ref.source_id),
            s.ref.source_id in used,default=self._source.is_default(s),note=self._note(s))
            for s in self._source.list_scopes())

    def _look_for_missing(self):
        """A registered folder that was moved or deleted is named at once, not only after a failed refresh."""
        for scope in self._source.list_scopes():
            sid=scope.ref.source_id
            if not scope.root.is_dir():
                self._observations[sid]=SourceStatus.MISSING
                self._notes.pop((sid,scope.ref.source_revision),None)
            elif self._observations.get(sid) is SourceStatus.MISSING and sid not in self._blocked:
                del self._observations[sid]

    def _defaults(self):
        return tuple((kind,str(folder)) for kind,folder in self._source.defaults) if self._looked else None

    def _register_defaults(self,again,cancelled):
        """Registrations only; what is new is read afterwards like any other source. A default the user removed
        stays removed unless ``again``. Nothing found is no error: the program works without any source."""
        wanted=default_candidates(self._source,cancelled=cancelled)
        self._looked=True
        removed=set() if again else self._default_paths.load()
        registered={s.root for s in self._source.list_scopes()}
        new=[c for c in wanted if c.path not in registered and c.path not in removed]
        result=self._register(new,cancelled) if new else self._registered((),"source.list")
        registered={s.root for s in self._source.list_scopes()}
        try:
            self._default_paths.add(c.path for c in wanted if c.path in registered)
        except (OSError,ValueError):
            pass                                     # a removed default may come back at the next start
        if result.status is ResultStatus.ERROR:      # none could be registered, for example inside the program folder
            return self._registered((),"source.list")
        return result

    def _suggested(self):
        return tuple((kind,str(folder)) for kind,folder in self._source.suggested_folders())

    def _look(self,paths,kind,cancelled):
        """(candidates of all picked folders, names of the folders without a usable one)"""
        found,unusable=[],[]
        for path in paths:
            rows=look(self._source,path,kind,cancelled=cancelled)
            if len(paths)>1 and not any(c.status is SourceStatus.CANDIDATE for c in rows):
                unusable.append(path.name)       # also an empty folder: it was most likely picked by mistake
                if found or path!=paths[-1]:
                    continue
            found+=[c for c in rows if all(c.path!=other.path for other in found)]
        if len(found)>1:
            # Usable ones first. The first game registered is the one shown: the original comes before Black Reliquary.
            found.sort(key=lambda c:(c.status not in (SourceStatus.CANDIDATE,SourceStatus.EMPTY),
                kind is SourceType.BASE_GAME and c.status is SourceStatus.CANDIDATE and bool(source_note(c.path,kind))))
        return found,tuple(unusable)

    def _preview(self,paths,shown,kind,cancelled):
        found,unusable=self._look(paths,kind,cancelled)
        token=uuid4()
        self._candidate=(token,tuple(found),self._registry.snapshot().revision)
        first=found[0]
        usable=tuple(c for c in found if c.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY))
        scopes=self._source.list_scopes()
        known={(s.root,s.ref.source_type,s.root_identity) for s in scopes}
        paths={(s.root,s.root_identity) for s in scopes} if len(usable)>1 else ()     # in a folder of mods the type does not matter
        new=tuple(c for c in usable if (c.path,c.source_type,c.root_identity) not in known and (c.path,c.root_identity) not in paths)
        before=self._source.moved_from(first) if usable else None
        return Result(ResultStatus.OK,CandidateView(token,kind,shown,first.status,first.reasons,
            tuple((c.source_type,c.project_title or c.path.name) for c in new),len(usable)-len(new),
            (before.root.name,str(before.root)) if before is not None else None,unusable),verification=Verification.UNVERIFIED)

    def _moved(self,scopes):
        """The old content of these sources is not shown any more; the new folder is read next."""
        for scope in scopes:
            sid=scope.ref.source_id
            for known in (self._observations,self._counts,self._states):
                known.pop(sid,None)
            self._blocked.add(sid)
        return tuple(s.ref for s in scopes)

    def _registered(self,refs,key,*,added=0,refused=()):
        data=SourceUpdate(self._rows(),refs[0] if refs else None,key,refs[1:],added,tuple(refused),self._suggested(),self._defaults())
        return Result(ResultStatus.OK,data,verification=Verification.UNVERIFIED)

    def _register(self,candidates,cancelled):
        refs,refused,known=[],[],0
        usable=[c for c in candidates if c.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY)]
        for candidate in usable or candidates:
            if cancelled():
                break
            try:
                before=self._source.moved_from(candidate)
                if before is not None:
                    refs+=self._moved(self._source.relocate(before.ref.source_id,candidate,
                        expected_revision=before.ref.source_revision,confirmed=True))
                    continue
                scope,refresh=self._source.apply_selected(candidate,confirmed=True)
            except RegistrationRefused as error:
                if error.reason=="other_type" and len(usable)>1:
                    known+=1
                    continue
                refused.append((candidate.project_title or candidate.path.name,"alpha.sourcepaths.refused."+error.reason))
                continue
            if refresh is None:
                known+=1
            else:
                refs.append(scope.ref)
        refs=tuple(dict.fromkeys(refs))
        if not refs and refused:
            return problem(ErrorCode.CONFLICT,refused[0][1])
        return self._registered(refs,"source.registered" if refs else "source.already_registered",added=len(refs),refused=refused)

    def _update(self,key,ref=None,partial=False):
        data=SourceUpdate(self._rows(),ref,key,suggested=self._suggested(),defaults=self._defaults())
        if partial:
            warning=ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,key)
            return Result(ResultStatus.PARTIAL,data,warnings=(warning,),verification=Verification.UNVERIFIED)
        return Result(ResultStatus.OK,data,verification=Verification.UNVERIFIED)

    def _scope(self,command):
        matches=[s for s in self._source.list_scopes() if s.ref.source_id==command.source_id
                 and s.ref.source_revision==command.source_revision]
        if len(matches)!=1:
            raise ValueError("unknown or stale scope")
        return matches[0]

    def _mod_folder(self,path,confirmed,cancelled):
        """Register every recognized mod directly under one folder. Folders are only read."""
        if not path.is_absolute() or ".." in path.parts or path==path.parent or any(
            path==p or path.is_relative_to(p) or p.is_relative_to(path) for p in self._protected_roots):
            return problem(ErrorCode.INVALID_PATH,"source.protected_or_invalid_path")
        kind=SourceType.STEAM_MOD if path.name==WORKSHOP_FOLDER else SourceType.LOCAL_MOD
        found,_=self._source.discover(local_containers=(path,))
        registered={s.root for s in self._source.list_scopes()}
        new,rejected,known=[],[],0
        for item in found:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            if item.path in registered:
                known+=1
                continue
            candidate=self._source.preview(item.path,kind)
            name=candidate.project_title or item.path.name
            if candidate.status not in (SourceStatus.CANDIDATE,SourceStatus.EMPTY):
                rejected.append(name)
                continue
            if confirmed:
                try:
                    self._source.apply_selected(candidate,confirmed=True)
                except ValueError:
                    rejected.append(name)
                    continue
            new.append(name)
        return Result(ResultStatus.OK,ModFolderView(str(path),tuple(new),known,tuple(rejected),confirmed),verification=Verification.UNVERIFIED)

    def execute(self,command,cancelled):
        if not isinstance(command,ReadCommand):
            return problem(ErrorCode.INVALID_INPUT,"session.invalid_command")
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        try:
            if not self._restored:
                self._restored=True
                self._restore(cancelled)
            return self._execute(command,cancelled)
        except sqlite3.DatabaseError as error:
            if not isinstance(error,sqlite3.OperationalError):
                self._index.distrust()          # a damaged file is made again at the next start
            raise

    def _execute(self,command,cancelled):
        op=command.operation
        try:
            if op is ReadOperation.WORKSPACE:
                if isinstance(command.workspace,SkinPlanIntent):
                    if self._workspace_copy is None or self._viewer is None:
                        return problem(ErrorCode.UNSUPPORTED,"session.unsupported")
                    def scan(ref,ids,revision):
                        all_scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in SOURCE_TYPES)
                        ready=tuple(s.ref.source_id for s in all_scopes if s.ref.source_id not in self._blocked and self._states.get(s.ref.source_id)=="READY")
                        sources=tuple(s.ref for s in all_scopes if ids is None or s.ref.source_id in ids)
                        if ids is not None and set(ids)!={s.source_id for s in sources}:return None
                        result=self._viewer.get_hero_skins(ref,allowed_sources=ready,scan_sources=sources,ready_sources=ready,
                            expected_index_revision=revision,cancelled=cancelled)
                        return result.data if result.status in (ResultStatus.OK,ResultStatus.PARTIAL) and isinstance(result.data,SkinScanResult) else None
                    view=self._workspace_copy.execute_skin_plan(command.workspace,scan=scan,cancelled=cancelled)
                    return Result(ResultStatus.OK,view,verification=Verification.UNVERIFIED)
                if isinstance(command.workspace,(CopyIntent,ProjectIntent,StoreIntent)):
                    if self._workspace_copy is None:
                        return problem(ErrorCode.UNSUPPORTED,'session.unsupported')
                    scopes=tuple(s for s in self._source.used_scopes()
                        if self._states.get(s.ref.source_id)=="READY" and s.ref.source_id not in self._blocked)
                    view=self._workspace_copy.execute(command.workspace,scopes=scopes,
                        revalidate=self._source.revalidate,cancelled=cancelled)
                    return Result(ResultStatus.OK,view,verification=Verification.UNVERIFIED)
                if self._workspace is None:
                    return problem(ErrorCode.UNSUPPORTED,'session.unsupported')
                return Result(ResultStatus.OK,self._workspace.execute(command.workspace),verification=Verification.UNVERIFIED)
            if op is ReadOperation.LIST:
                self._look_for_missing()
                return self._update("source.list")
            if op is ReadOperation.PREVIEW:
                self._candidate=None
                paths=tuple(dict.fromkeys(picked_path(p) for p in command.paths or (command.path,)))
                if any(not path.is_absolute() or ".." in path.parts or path==path.parent or any(
                    path==p or path.is_relative_to(p) for p in self._protected_roots) for path in paths):
                    return problem(ErrorCode.INVALID_PATH,"source.protected_or_invalid_path")
                try:
                    return self._preview(paths,command.path if command.paths else str(paths[0]),command.source_type,cancelled)
                except InterruptedError:
                    return Result(ResultStatus.CANCELLED)
            if op is ReadOperation.DEFAULTS:
                self._look_for_missing()
                try:
                    return self._register_defaults(command.confirmed,cancelled)
                except InterruptedError:
                    return Result(ResultStatus.CANCELLED)
            if op is ReadOperation.USE_GAME:
                scope=self._scope(command)
                self._source.use_game(scope.ref.source_id,expected_revision=scope.ref.source_revision)
                return self._update("alpha.sourcepaths.game_used")
            if op is ReadOperation.RELOCATE:
                selected,self._candidate=self._candidate,None
                if selected is None or selected[0]!=command.token or selected[2]!=self._registry.snapshot().revision:
                    return problem(ErrorCode.STALE_REVISION,"source.preview_stale")
                scope=self._scope(command)
                if len(selected[1])>1 and OVERWRITE not in selected[1][0].reasons:
                    return problem(ErrorCode.CONFLICT,"alpha.sourcepaths.refused.changed")   # a folder of mods, not one source
                try:
                    moved=self._source.relocate(scope.ref.source_id,selected[1][0],expected_revision=scope.ref.source_revision,confirmed=True)
                except RegistrationRefused as error:
                    return problem(ErrorCode.CONFLICT,"alpha.sourcepaths.refused."+error.reason)
                return self._registered(self._moved(moved),"alpha.sourcepaths.relocated",added=len(moved))
            if op is ReadOperation.REGISTER:
                selected,self._candidate=self._candidate,None
                if selected is None or selected[0]!=command.token or selected[2]!=self._registry.snapshot().revision:
                    return problem(ErrorCode.STALE_REVISION,"source.preview_stale")
                # Registration is complete before the independent refresh is submitted.
                return self._register(selected[1],cancelled)
            if op is ReadOperation.REMOVE:
                scope=self._scope(command)
                self._source.unregister(scope.ref.source_id,expected_revision=scope.ref.source_revision,confirmed=True,busy=False)
                # Reconcile explicit tombstones, not an implicit A01 call.
                plan=self._index.plan_refresh(self._source.list_scopes())
                try:
                    self._index.reconcile_retired_sources(self._registry.snapshot().retired_source_ids,expected_index_revision=plan.index_revision)
                except Exception:
                    # Removal has already committed in the volatile registry; do not misreport it as rolled back.
                    return self._update("source.removed_index_pending",partial=True)
                return self._update("source.removed")
            if op is ReadOperation.REFRESH:
                scope=self._scope(command)
                sid=scope.ref.source_id
                observation,valid=self._source.revalidate(sid)
                self._observations[sid]=observation.status
                if not valid:
                    self._blocked.add(sid)
                    self._states[sid]="UNAVAILABLE"
                    return self._update("source.revalidate_failed",partial=True)
                plan=self._index.plan_refresh((scope,)).items[0]
                if plan.need not in (RefreshNeed.READY,RefreshNeed.NEEDS_REFRESH):
                    return problem(ErrorCode.CONFLICT,"source.refresh_conflict")
                generation=max(self._generation.get(sid,-1)+1,plan.next_generation or 0)
                self._generation[sid]=generation
                observed_cancel=False
                def check_cancel():
                    nonlocal observed_cancel
                    value=cancelled()
                    observed_cancel=observed_cancel or value
                    return value
                try:
                    report,published=self._index.refresh(scope,expected_revision=scope.ref.source_revision,
                        generation=generation,cancelled=check_cancel)
                except Exception as error:
                    if isinstance(error,sqlite3.DatabaseError) and not isinstance(error,sqlite3.OperationalError):
                        self._index.distrust()
                    # A thrown exception may be after publication; don't claim rollback.
                    self._states[sid]="UNKNOWN"
                    self._counts.pop(sid,None)
                    self._blocked.add(sid)
                    return self._update("source.refresh_outcome_unknown",partial=True)
                if all(s.ref!=scope.ref for s in self._source.list_scopes()):
                    # The registration was changed while this was read (another folder now): that one is read next.
                    self._blocked.add(sid)
                    return self._update("source.refresh_not_published",partial=True)
                if published:
                    self._counts[sid]=len(report.entries)
                    self._states[sid]="READY"
                    self._blocked.discard(sid)
                    partial=getattr(self._index,"partial_files",lambda _sid:())(sid)
                    if not partial:
                        return self._update("source.refresh_committed")
                    # Published, but some files were read only in part: say which (first 20).
                    data=SourceUpdate(self._rows(),None,"alpha.source.refresh_partial")
                    notes=tuple(ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,"source.file_partial",
                        safe_context={"path":p[:260],"reason":"; ".join(d)[:300]},source_ref=scope.ref) for p,d in partial[:20])
                    return Result(ResultStatus.PARTIAL,data,warnings=notes,verification=Verification.UNVERIFIED)
                self._states[sid]="STALE" if sid in self._counts else "NOT_READY"
                if observed_cancel or report.status.value=="CANCELLED":
                    # Return actual old-state snapshot, not a claimed rollback after commit.
                    return Result(ResultStatus.CANCELLED,SourceUpdate(self._rows(),message_key="source.refresh_cancelled"))
                result=self._update("source.refresh_not_published",partial=True)
                reasons=getattr(self._index,"refusals",lambda _sid:())(sid)[:20]
                if reasons:
                    blocked=tuple(ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,"source.file_blocked",
                        safe_context={"path":p[:260],"reason":r[:300]},source_ref=scope.ref) for p,r in reasons)
                    result=Result(result.status,result.data,warnings=(*result.warnings,*blocked),verification=result.verification)
                return result
            if op is ReadOperation.HERO_SKIN_IMAGE:
                if self._viewer is None:return problem(ErrorCode.UNSUPPORTED,"viewer.not_configured")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in SOURCE_TYPES
                    and s.ref.source_id not in self._blocked and self._states.get(s.ref.source_id)=="READY")
                ready=tuple(s.ref.source_id for s in scopes)
                scope=next((s for s in scopes if s.ref.source_id==command.skin_source_id
                    and s.ref.source_type in command.source_types),None)
                if scope is None:return problem(ErrorCode.ACCESS_DENIED,"skin.preview_source_unavailable")
                result=self._viewer.get_skin_preview(command.record_ref,scope=scope,ready_sources=ready,
                    candidate_id=command.skin_candidate_id,file=command.skin_image_file,
                    expected_index_revision=command.expected_index_revision,cancelled=cancelled)
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op is ReadOperation.HERO_SKINS:
                if self._viewer is None:return problem(ErrorCode.UNSUPPORTED,"viewer.not_configured")
                all_scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in SOURCE_TYPES)
                ready=tuple(s.ref.source_id for s in all_scopes if s.ref.source_id not in self._blocked and self._states.get(s.ref.source_id)=="READY")
                sources=tuple(s.ref for s in all_scopes if s.ref.source_type in command.source_types and
                    (command.skin_source_id is None or s.ref.source_id==command.skin_source_id))
                if command.skin_source_id is not None and not sources:
                    return problem(ErrorCode.NOT_FOUND,"skin.source_not_registered_in_scope")
                result=self._viewer.get_hero_skins(command.record_ref,allowed_sources=ready,scan_sources=sources,ready_sources=ready,
                    expected_index_revision=command.expected_index_revision,cancelled=cancelled)
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op in (ReadOperation.LOC_FILES,ReadOperation.LOC_DIAGNOSE):
                if self._localization is None:return problem(ErrorCode.UNSUPPORTED,"session.unsupported")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types)
                ids=tuple(s.ref.source_id for s in scopes if s.ref.source_id not in self._blocked and self._states.get(s.ref.source_id)=="READY")
                if command.source_id not in ids:return problem(ErrorCode.ACCESS_DENIED,"session.access_denied")
                try:
                    if op is ReadOperation.LOC_FILES:
                        data=self._localization.list_diagnostic_files(command.source_id,allowed_sources=ids,cancelled=cancelled)
                        partial=data.stale or data.truncated or not data.coverage_complete
                    else:
                        data=self._localization.diagnose_indexed(command.loc_file,allowed_sources=ids,
                            expected_index_revision=command.expected_index_revision,source_language=command.loc_source_language,
                            target_language=command.loc_target_language,cancelled=cancelled)
                        partial=data.status!="NO_ISSUES_IN_SUPPORTED_CHECKS" or not data.source_coverage_complete
                except InterruptedError:
                    return Result(ResultStatus.CANCELLED)
                if cancelled():return Result(ResultStatus.CANCELLED)
                warnings=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.LOC,Severity.WARNING,"localization.diagnostic_review"),) if partial else ()
                return Result(ResultStatus.PARTIAL if partial else ResultStatus.OK,data,warnings=warnings,
                    revision=RevisionContext(index_revision=data.index_revision),verification=Verification.UNVERIFIED)
            if op in (ReadOperation.DETAIL,ReadOperation.VIEW_LIST,ReadOperation.HERO_DETAIL,ReadOperation.HERO_FILE,ReadOperation.HERO_BUILD,ReadOperation.HERO_CODEX):
                if self._viewer is None:
                    return problem(ErrorCode.UNSUPPORTED,"viewer.not_configured")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types)
                ids=tuple(s.ref.source_id for s in scopes if s.ref.source_id not in self._blocked)
                # A mod that changes a game hero leaves out what it does not change: names and pictures
                # missing there are the base game's, also when the list shows mods only.
                base=tuple(s for s in self._source.list_scopes() if s.ref.source_type is SourceType.BASE_GAME
                    and s.ref.source_id not in self._blocked and self._states.get(s.ref.source_id)=='READY')
                if op is ReadOperation.HERO_CODEX:
                    result=self._viewer.get_hero_codex(command.record_ref,allowed_sources=ids,expected_index_revision=command.expected_index_revision,
                        language=command.hero_language,reference=command.hero_reference_language,cancelled=cancelled)
                elif op is ReadOperation.HERO_BUILD:
                    if command.build_compare is not None:
                        result=self._viewer.compare_hero_build(command.record_ref,allowed_sources=ids,expected_index_revision=command.expected_index_revision,
                            language=command.hero_language,reference=command.hero_reference_language,comparison=command.build_compare,cancelled=cancelled)
                    else:
                        method=self._viewer.check_hero_build if command.build_check else self._viewer.get_hero_build
                        result=method(command.record_ref,allowed_sources=ids,expected_index_revision=command.expected_index_revision,
                            language=command.hero_language,reference=command.hero_reference_language,selection=command.build_selection,cancelled=cancelled)
                elif op is ReadOperation.HERO_FILE:
                    result=self._viewer.get_hero_file(command.record_ref,command.hero_file,allowed_sources=ids,expected_index_revision=command.expected_index_revision)
                elif op is ReadOperation.HERO_DETAIL:
                    result=self._viewer.get_static_hero(command.record_ref,allowed_sources=ids,
                        expected_index_revision=command.expected_index_revision,language=command.hero_language,
                        reference=command.hero_reference_language,scopes=tuple(s for s in scopes if s.ref.source_id in ids and self._states.get(s.ref.source_id)=="READY"),base_scopes=base,cancelled=cancelled)
                    if command.build_handoff is not None and result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                        result=self._viewer.attach_build_handoff(result,command.build_handoff,allowed_sources=ids,language=command.hero_language,reference=command.hero_reference_language,cancelled=cancelled)
                elif op is ReadOperation.DETAIL:
                    result=self._viewer.get_data(command.record_ref,allowed_sources=ids,expected_index_revision=command.expected_index_revision)
                else:
                    result=self._viewer.get_data_list(command.query,allowed_sources=ids,base_sources=tuple(s.ref.source_id for s in base),cancelled=cancelled)
                    if command.query.scope=='hero_list' and result.data is not None:
                        result=self._viewer.attach_hero_images(result,scopes=tuple(s for s in scopes if s.ref.source_id in ids and self._states.get(s.ref.source_id)=='READY'),cancelled=cancelled,roster_mode='default' if command.roster_preview else 'metadata',
                            base_scopes=base,standing=command.standing_preview)
                    if len(ids)!=len(scopes) and result.data is not None:
                        warning=ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,"search.source_unavailable")
                        page=Page(result.data.items,result.data.index_revision,None,result.data.next_cursor)
                        result=Result(ResultStatus.PARTIAL,page,warnings=(*result.warnings,warning),
                            errors=result.errors,verification=result.verification,revision=result.revision)
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op is ReadOperation.MODULE_READ:
                head=command.query.scope.split(".",1)[0]
                service=self._module_services.get(head)
                if service is None:
                    return problem(ErrorCode.UNSUPPORTED,"session.unsupported")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types
                    and s.ref.source_id not in self._blocked)
                result=service.read(command.query,allowed_sources=tuple(s.ref.source_id for s in scopes),scopes=scopes,cancelled=cancelled)
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op is ReadOperation.TRANSLATION_TABLE:
                if self._translation is None:
                    return problem(ErrorCode.UNSUPPORTED,"session.unsupported")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types)
                wanted=set(command.query.source_filter) if command.query.source_filter is not None else None
                sources=tuple((s.ref.source_id,s.ref.source_type.value+" · "+str(s.ref.source_id)[:8]) for s in scopes
                    if s.ref.source_id not in self._blocked and (wanted is None or s.ref.source_id in wanted))
                result=self._translation.table(command.query,sources=sources,cancelled=cancelled)
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op is ReadOperation.MOD_FOLDER:
                return self._mod_folder(picked_path(command.path),command.confirmed,cancelled)
            if op is ReadOperation.ADD_MODS:
                try:
                    view=add_mods(self._source,picked_path(command.path),cancelled=cancelled)
                except InterruptedError:
                    return Result(ResultStatus.CANCELLED)
                return Result(ResultStatus.OK,view,verification=Verification.UNVERIFIED)
            if op in (ReadOperation.CATALOG_LIST,ReadOperation.CATALOG_DETAIL):
                if self._catalog is None:
                    return problem(ErrorCode.UNSUPPORTED,"session.unsupported")
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types)
                ids=tuple(s.ref.source_id for s in scopes if s.ref.source_id not in self._blocked)
                if op is ReadOperation.CATALOG_LIST:
                    if command.query.filters.get("id"):
                        # Address ?id= lookup: exact DataID, optional exact source.
                        category=command.query.scope[len("catalog."):]
                        refs=self._catalog.find(category,command.query.filters["id"],allowed_sources=ids,
                            source_id=command.query.filters.get("source"))
                        if not refs:
                            return problem(ErrorCode.NOT_FOUND,"alpha.catalog.record_missing")
                        result=self._catalog.detail(refs[0],allowed_sources=ids,language=command.query.language)
                    else:
                        result=self._catalog.list(command.query,allowed_sources=ids)
                else:
                    result=self._catalog.detail(command.record_ref,allowed_sources=ids,language=command.query.language,
                        expected_index_revision=command.expected_index_revision)
                if result.status is ResultStatus.OK and result.data is not None and hasattr(result.data,"sections"):
                    from dd_viewer.backend.resources.catalog_images import attach_icon
                    result=replace(result,data=attach_icon(result.data,store=self._catalog.store,
                        scopes=tuple(s for s in scopes if s.ref.source_id in ids)))
                return Result(ResultStatus.CANCELLED) if cancelled() else result
            if op is ReadOperation.SEARCH:
                scopes=tuple(s for s in self._source.used_scopes() if s.ref.source_type in command.source_types)
                ids=tuple(s.ref.source_id for s in scopes if s.ref.source_id not in self._blocked)
                query=replace(command.query,source_filter=ids)
                result=self._search.search(query,allowed_sources=ids)
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                if len(ids)!=len(scopes) and result.data is not None:
                    warning=ErrorInfo(ErrorCode.IO_ERROR,ErrorCategory.SOURCE,Severity.WARNING,"search.source_unavailable")
                    page=Page(result.data.items,result.data.index_revision,None,result.data.next_cursor)
                    return Result(ResultStatus.PARTIAL,page,warnings=(*result.warnings,warning),
                        errors=result.errors,verification=result.verification,revision=result.revision)
                return result
        except PermissionError:
            return problem(ErrorCode.ACCESS_DENIED,"session.access_denied")
        except OSError:
            return problem(ErrorCode.IO_ERROR,"session.io_error")
        except (ValueError,TypeError):
            return problem(ErrorCode.INVALID_INPUT,"session.invalid_or_stale")
        return problem(ErrorCode.UNSUPPORTED,"session.unsupported")

    def close(self):
        try:
            if self._workspace is not None:
                self._workspace.close()
        finally:
            try:
                if self._workspace_copy is not None:
                    self._workspace_copy.close()
            finally:
                self._close_index()
