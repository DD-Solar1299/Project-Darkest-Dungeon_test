"""A04 coordinates approved adapters via explicit injection.
No direct source discovery, no implicit refresh or write/export.
"""
from concurrent.futures import ThreadPoolExecutor

from dd_viewer.backend.normalization.normalize import normalize
import hashlib
from dd_viewer.backend.localization.xml_entries import read_entry as read_localization_entry
from dd_viewer.backend.resources.metadata import observe_bytes, observe_entry
from dd_viewer.backend.normalization.hero_projection import project_hero_files, project_skills
from dd_viewer.shared.models.resource_metadata import MetadataStatus
from dd_viewer.backend.index.store import SUPPORTED, PARSABLE, StaleCursor
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.identity import RevisionContext, RecordRef
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.errors import ErrorInfo, ErrorCode, ErrorCategory, Severity
from dd_viewer.shared.models.inventory import ScanMode, ScanStatus, FileKind, HashStatus
from dd_viewer.shared.models.parsed import ParseStatus


class IndexService:
    def __init__(self, scanner, parser, store):
        self._scanner = scanner
        self._parser = parser
        self._store = store
        from uuid import uuid4
        self._hero_list_instance=uuid4()
        self._refusals={}

    def refresh(self, scope, *, expected_revision, generation, cancelled=lambda: False):
        if expected_revision != scope.ref.source_revision:
            raise ValueError("stale source revision")
        self._store.prepare(scope, generation)
        try:
            previous = self._store.list_inventory(scope.ref.source_id)
            previous_by_path = {e.ref.path:e for e in previous}
            observed = {}

            def observe(entry, raw):
                observed[entry.ref.path] = observe_bytes(entry.ref, raw)
            report = self._scanner.scan(scope, expected_revision=expected_revision, generation=generation,
                previous=previous,
                mode=ScanMode.VERIFY, cancelled=cancelled, observe=observe)
            if report.status is not ScanStatus.SUCCEEDED or cancelled():
                return report, False
            normalized, parsed_files, localization_files, resource_files = {}, {}, {}, {}
            for entry in report.entries:
                if cancelled():
                    return report, False
                if entry.kind in PARSABLE:
                    parsed = self._reusable_parse(scope, entry, previous_by_path.get(entry.ref.path))
                    if parsed is None:
                        parsed = self._parser.parse(scope, entry)
                    parsed_files[entry.ref.path] = parsed
                    if entry.kind in SUPPORTED:
                        normalized[entry.ref.path] = normalize(parsed)
                elif entry.kind is FileKind.LOCALIZATION:
                    localization_files[entry.ref.path] = read_localization_entry(scope, entry)
                elif entry.kind is FileKind.RESOURCE:
                    resource_files[entry.ref.path] = observed.get(entry.ref.path) or observe_entry(scope, entry)
            published = self._store.publish(scope, report, normalized, parsed_by_path=parsed_files,
                localization_by_path=localization_files, resources_by_path=resource_files, cancelled=cancelled)
            # Say which files kept the source from publishing (the store keeps one complete snapshot).
            self._refusals[scope.ref.source_id] = () if published else tuple(
                [(p, "; ".join(r.diagnostics[:3]) or "incomplete") for p, r in sorted(normalized.items()) if not r.complete]
                + [(p, "localization " + r.status.value) for p, r in sorted(localization_files.items())
                   if r.status.value not in ("OK", "UNSUPPORTED")])
            return report, published
        finally:
            self._store.abort(scope, generation)

    def partial_files(self, source_id):
        """Files of the published source read only in part: ((path, diagnostics), ...)."""
        return self._store.partial_files(source_id)

    def refusals(self, source_id):
        """Files that stopped the last refresh of this source from publishing: ((path, reason), ...)."""
        return self._refusals.get(source_id, ())

    def _reusable_parse(self, scope, entry, previous):
        """Reuse exact successful parse bytes after full verified scan.
        Never use metadata-only hash, old parser/classifier version or another source revision.
        Normalization, localization, resource observation and atomic publication still run.
        """
        version = getattr(self._parser, "cache_version", None)
        if not isinstance(version, str) or not version or previous is None:
            return None
        if (entry.hash_status is not HashStatus.VERIFIED or previous.hash_status is not HashStatus.VERIFIED
            or entry.ref != previous.ref or entry.kind != previous.kind or entry.context != previous.context
            or entry.classifier_version != previous.classifier_version):
            return None
        snapshot = self._store.file_snapshot(entry.ref)
        if snapshot is None or snapshot.source_revision != scope.ref.source_revision:
            return None
        parsed = snapshot.parsed
        if (parsed is None or parsed.status is not ParseStatus.OK or parsed.parser_version != version
            or parsed.kind != entry.kind or parsed.ref != entry.ref or parsed.fingerprint != entry.ref.fingerprint
            or parsed.fingerprint is None or hashlib.sha256(parsed.raw).hexdigest() != parsed.fingerprint.digest):
            return None
        return parsed

    def query(self, query):
        """Internal A04 query. Trusted capability adapter is a separate implementation gate."""
        revision = RevisionContext(index_revision=self._store.revision)
        try:
            page, complete = self._store.page(query)
        except StaleCursor:
            error = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.ERROR, "index.cursor_stale")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        except (ValueError, TypeError):
            error = ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.IDENTITY, Severity.ERROR, "index.query_unsupported")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if not complete:
            warning = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.WARNING, "index.coverage_unknown")
            return Result(ResultStatus.PARTIAL, page, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED, revision=revision)


    def file_snapshot(self, ref):
        snapshot = self._store.file_snapshot(ref)
        revision = RevisionContext(index_revision=self._store.revision)
        if snapshot is None:
            error = ErrorInfo(ErrorCode.NOT_FOUND, ErrorCategory.IDENTITY, Severity.ERROR, "index.file_not_found")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if snapshot.stale:
            warning = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.WARNING, "index.file_stale")
            return Result(ResultStatus.PARTIAL, snapshot, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, snapshot, verification=Verification.UNVERIFIED, revision=revision)


    def hero_definition_inventory(self,info_ref):
        return (*self._store.hero_definition_inventory(info_ref),self._store.revision)

    def hero_skin_inventory(self,source,hero_id,limit):
        return (*self._store.hero_skin_inventory(source,hero_id,limit),self._store.revision)

    def hero_info_file(self,source_id,hero_id):
        return self._store.hero_info_file(source_id,hero_id)

    def localization_texts(self,source_id,language,keys):
        return self._store.localization_texts(source_id,language,keys)

    def hero_image_inventory(self,info_ref):
        return (*self._store.hero_image_inventory(info_ref),self._store.revision)

    def resource_observation(self, ref):
        result = self._store.resource_observation(ref)
        revision = RevisionContext(index_revision=self._store.revision)
        if result is None:
            error = ErrorInfo(ErrorCode.NOT_FOUND, ErrorCategory.RESOURCE, Severity.ERROR, "index.resource_not_found")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        observation, _, stale = result
        if stale or observation.status is not MetadataStatus.READY:
            warning = ErrorInfo(ErrorCode.STALE_REVISION if stale else ErrorCode.UNSUPPORTED,
                ErrorCategory.RESOURCE, Severity.WARNING, "index.resource_incomplete")
            return Result(ResultStatus.PARTIAL, observation, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, observation, verification=Verification.UNVERIFIED, revision=revision)

    def validate_hero_list_query(self,query):
        from dd_viewer.backend.index.hero_list import validate_query
        return validate_query(query)

    def finalize_hero_list(self,query,rows,*,expected_index_revision,complete):
        from dd_viewer.backend.index.hero_list import finalize
        revision=RevisionContext(index_revision=self._store.revision)
        if expected_index_revision!=revision.index_revision:
            error=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.ERROR,"hero.list_stale")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        try:
            page=finalize(query,rows,index_revision=revision.index_revision,complete=complete,instance_id=self._hero_list_instance)
        except StaleCursor:
            error=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.ERROR,"hero.list_cursor_stale")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        except (TypeError,ValueError):
            error=ErrorInfo(ErrorCode.INVALID_INPUT,ErrorCategory.IDENTITY,Severity.ERROR,"hero.list_query_invalid")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        return Result(ResultStatus.OK,page,revision=revision,verification=Verification.UNVERIFIED)

    def hero_class_for_file(self,ref):
        revision=RevisionContext(index_revision=self._store.revision)
        record=self._store.hero_class_for_file(ref)
        if record is None:
            error=ErrorInfo(ErrorCode.NOT_FOUND,ErrorCategory.IDENTITY,Severity.ERROR,"hero.class_binding_unavailable")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        return Result(ResultStatus.OK,record,revision=revision,verification=Verification.UNVERIFIED)

    def hero_candidate_page(self,query):
        revision=RevisionContext(index_revision=self._store.revision)
        try:
            page,complete=self._store.hero_candidate_page(query)
        except StaleCursor:
            error=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.ERROR,"hero.candidate_cursor_stale")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        except (ValueError,TypeError):
            error=ErrorInfo(ErrorCode.INVALID_INPUT,ErrorCategory.IDENTITY,Severity.ERROR,"hero.candidate_query_invalid")
            return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
        if not complete:
            warning=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.WARNING,"hero.candidate_coverage_unknown")
            return Result(ResultStatus.PARTIAL,page,warnings=(warning,),revision=revision,verification=Verification.UNVERIFIED)
        return Result(ResultStatus.OK,page,revision=revision,verification=Verification.UNVERIFIED)

    def tree_requirement_page(self,tree,code=None):
        return (*self._store.tree_requirement_page(tree,code),self._store.revision)

    def hero_equipment_projection(self,projection,hero_ref):
        from dd_viewer.shared.models.hero_build import EquipmentOption
        if projection is None:return ()
        options=[]
        for c in projection.components:
            if c.kind not in ("weapon","armour") or len(c.info_nodes)!=1:continue
            node=c.info_nodes[0]
            raw=tuple((f.name,tuple(t.raw for t in f.values)) for f in node.fields)
            ref=self._store.hero_component_record(projection.info_ref,c.kind,c.data_id,projection.info_ref.path,raw)
            if ref is not None:
                base=(c.data_id==hero_ref.data_id+"_"+c.kind+"_0"
                      and not any(f.name=="upgradeRequirementCode" for f in node.fields))
                import re
                match=re.fullmatch(re.escape(hero_ref.data_id+"_"+c.kind+"_")+r"([0-9]{1,6})",c.data_id)
                suffix=int(match.group(1)) if match else None
                options.append(EquipmentOption(ref,projection.info_ref,node.line,c.info_values,base,suffix))
        return tuple(options)

    def registered_hero_names(self,ref):
        from dd_viewer.backend.index.hero_list import REGISTERED_BASE_NAMES
        from dd_viewer.shared.models.identity import SourceType
        return REGISTERED_BASE_NAMES.get(ref.data_id,()) if ref.source is SourceType.BASE_GAME else ()

    def hero_mode_ref(self,file_ref,node,mode_id):
        raw=tuple((f.name,tuple(t.raw for t in f.values)) for f in node.fields)
        return self._store.hero_component_record(file_ref,"hero_mode",mode_id,file_ref.path,raw)

    def hero_skill_projection(self,projection):
        from dataclasses import replace
        skills=[]
        for skill in project_skills(projection):
            levels=[]
            for level in skill.levels:
                ref=None
                if level.level_status=="RAW_OBSERVED":
                    token=next(f.values[0] for f in level.node.fields if f.name=="level")
                    context=level.info_ref.path+"#level:"+token.value
                    raw=tuple((f.name,tuple(t.raw for t in f.values)) for f in level.node.fields)
                    ref=self._store.hero_component_record(level.info_ref,skill.kind,skill.data_id,context,raw)
                elif skill.kind=="combat_move_skill" and len(skill.levels)==1 and level.level_status=="MISSING":
                    raw=tuple((f.name,tuple(t.raw for t in f.values)) for f in level.node.fields)
                    ref=self._store.hero_component_record(level.info_ref,skill.kind,skill.data_id,level.info_ref.path+"#no_level",raw)
                levels.append(replace(level,record_ref=ref,binding_status="EXACT" if ref else "UNBOUND"))
            skills.append(replace(skill,levels=tuple(levels)))
        return tuple(skills)

    def hero_projection(self, info_ref, art_ref=None):
        """Explicit selected file pair, not a hero DataID or inferred art mapping."""
        revision = RevisionContext(index_revision=self._store.revision)
        info = self._store.file_snapshot(info_ref)
        art = self._store.file_snapshot(art_ref) if art_ref is not None else None
        if info is None or info.parsed is None or (art_ref is not None and (art is None or art.parsed is None)):
            error = ErrorInfo(ErrorCode.NOT_FOUND, ErrorCategory.IDENTITY, Severity.ERROR, "hero.file_not_found")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        try:
            projection = project_hero_files(info.parsed, art.parsed if art else None)
        except ValueError:
            error = ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.IDENTITY, Severity.ERROR, "hero.file_pair_invalid")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if info.stale or (art is not None and art.stale) or not projection.complete:
            warning = ErrorInfo(ErrorCode.STALE_REVISION if info.stale or (art is not None and art.stale) else ErrorCode.NOT_FOUND,
                ErrorCategory.IDENTITY, Severity.WARNING, "hero.projection_incomplete")
            return Result(ResultStatus.PARTIAL, projection, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, projection, verification=Verification.UNVERIFIED, revision=revision)


    def retire_source(self, scope, *, expected_index_revision, expected_generation):
        """Internal explicit derived-cache retirement after registry change; no filesystem effect."""
        return self._store.retire(scope, expected_index_revision=expected_index_revision,
            expected_generation=expected_generation)


    def reconcile_retired_sources(self, retired_source_ids, *, expected_index_revision):
        return self._store.reconcile_retired(retired_source_ids, expected_index_revision=expected_index_revision)

    def search(self, query, *, allowed_sources):
        """A05 uses only this A04 contract. No direct settings/localization service dependency."""
        revision = RevisionContext(index_revision=self._store.revision)
        try:
            page, complete = self._store.search_page(query, allowed_sources=allowed_sources)
        except StaleCursor:
            error = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.ERROR, "search.cursor_stale")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        except (ValueError, TypeError):
            error = ErrorInfo(ErrorCode.INVALID_INPUT, ErrorCategory.IDENTITY, Severity.ERROR, "search.query_unsupported")
            return Result(ResultStatus.ERROR, errors=(error,), revision=revision)
        if not complete:
            warning = ErrorInfo(ErrorCode.STALE_REVISION, ErrorCategory.IDENTITY, Severity.WARNING, "search.coverage_unknown")
            return Result(ResultStatus.PARTIAL, page, warnings=(warning,), verification=Verification.UNVERIFIED, revision=revision)
        return Result(ResultStatus.OK, page, verification=Verification.UNVERIFIED, revision=revision)


    def saved_sources(self):
        """Sources whose content is already in the index, also from an earlier run: {source id: (revision, generation, stale, files)}."""
        return self._store.saved_sources()

    def unchanged(self, scopes, cancelled=lambda: False):
        """Ids of the sources whose folder still has the files that were read, by name, size and date.
        Nothing is opened. Only the listings run in other threads; the store belongs to this one."""
        with ThreadPoolExecutor(4, thread_name_prefix="look") as readers:
            jobs = {s.ref.source_id: readers.submit(self._scanner.unchanged, s, self._store.list_inventory(s.ref.source_id),
                cancelled=cancelled) for s in scopes}
            return {sid for sid, job in jobs.items() if job.result()}

    def distrust(self):
        self._store.distrust()

    def plan_refresh(self, scopes):
        """Explicit caller-supplied registration snapshot; I12 submission is separate."""
        return self._store.refresh_plan(scopes)


    def get_record(self, ref, *, allowed_sources, expected_index_revision=None):
        revision=RevisionContext(index_revision=self._store.revision)
        if not isinstance(ref,RecordRef) or ref.record_revision is None:
            error=ErrorInfo(ErrorCode.INVALID_INPUT,ErrorCategory.IDENTITY,Severity.ERROR,"viewer.exact_ref_required")
        elif ref.source_id not in allowed_sources:
            error=ErrorInfo(ErrorCode.ACCESS_DENIED,ErrorCategory.AUTH,Severity.ERROR,"viewer.scope_denied")
        elif expected_index_revision is not None and expected_index_revision!=self._store.revision:
            error=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.ERROR,"viewer.index_stale")
        else:
            state,snapshot=self._store.exact_record_state(ref)
            if state=="EXACT":
                if snapshot.metadata["stale"]:
                    warning=ErrorInfo(ErrorCode.STALE_REVISION,ErrorCategory.IDENTITY,Severity.WARNING,"viewer.snapshot_stale",record_ref=ref)
                    return Result(ResultStatus.PARTIAL,snapshot,warnings=(warning,),revision=revision,verification=Verification.UNVERIFIED)
                return Result(ResultStatus.OK,snapshot,revision=revision,verification=Verification.UNVERIFIED)
            code={"MISMATCH":ErrorCode.INVALID_INPUT,"STALE_REVISION":ErrorCode.STALE_REVISION,
                "MISSING":ErrorCode.NOT_FOUND,"UNKNOWN":ErrorCode.IO_ERROR}[state]
            error=ErrorInfo(code,ErrorCategory.IDENTITY,Severity.ERROR,"viewer.record_"+state.lower())
        return Result(ResultStatus.ERROR,errors=(error,),revision=revision)
