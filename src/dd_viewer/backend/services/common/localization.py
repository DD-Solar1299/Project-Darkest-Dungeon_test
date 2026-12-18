"""A07 read adapter only; translation editing and compiler are not enabled."""
from dd_viewer.backend.localization.xml_entries import read_entry, resolve_localization, resolve_entry, diagnose_localization
from dd_viewer.shared.models.localization import LocalizedValue,LocalizationStatus


class LocalizationService:
    def __init__(self, index=None):
        self._index = index

    def read(self, scope, entry):
        return read_entry(scope, entry)

    def resolve(self, reports, **scope):
        return resolve_localization(reports, **scope)

    def get_entry(self, report, **selection):
        return resolve_entry(report, **selection)


    def resolve_indexed(self, source_id, *, key, selected, reference=None, data_id=None):
        if self._index is None:
            raise ValueError("index not configured")
        snapshot = self._index.localization_snapshot(source_id)
        value = resolve_localization(snapshot.reports, source_id=source_id, key=key, selected=selected,
            reference=reference, data_id=data_id, coverage_complete=snapshot.coverage_complete)
        return value, snapshot.index_revision

    def resolve_hero_name(self,record,*,selected,reference=None,snapshot_cache=None):
        if record.ref.entity_type!="hero_class" or record.parsed_data.get("class_identity")!="DOCUMENTED_PATH_WITH_INDEX":
            raise ValueError("exact hero class binding required")
        if self._index is None:
            raise ValueError("index not configured")
        sid=record.ref.source_id
        snapshot=snapshot_cache.get(sid) if snapshot_cache is not None else None
        if snapshot is None:
            snapshot=self._index.localization_snapshot(sid)
            if snapshot_cache is not None:
                snapshot_cache[sid]=snapshot
        revision=snapshot.index_revision
        value=resolve_localization(snapshot.reports,source_id=sid,key=record.parsed_data["localization_key_candidate"],
            selected=selected,reference=reference,data_id=record.ref.data_id,coverage_complete=snapshot.coverage_complete)
        if len(value.entries)>1:
            value=LocalizedValue(LocalizationStatus.AMBIGUOUS,value.entries,value.language,value.fallback_step,record.ref.data_id)
        elif value.status is LocalizationStatus.OK and (len(value.entries)!=1 or not value.entries[0].text.strip()):
            value=LocalizedValue(LocalizationStatus.UNKNOWN,display_id=record.ref.data_id)
        return value,revision

    def resolve_hero_skill_name(self,hero,skill,*,selected,reference=None,snapshot_cache=None):
        """Community-observed XML key convention; exact source entry required."""
        if hero.ref.entity_type!="hero_class" or skill.kind!="combat_skill" or not any(
                l.record_ref is not None and l.record_ref.source_id==hero.ref.source_id
                and l.info_ref in hero.related_files for l in skill.levels):
            return LocalizedValue(LocalizationStatus.UNKNOWN,display_id=skill.data_id),None,None
        sid=hero.ref.source_id
        snapshot=snapshot_cache.get(sid) if snapshot_cache is not None else None
        if snapshot is None:
            snapshot=self._index.localization_snapshot(sid)
            if snapshot_cache is not None:snapshot_cache[sid]=snapshot
        key="combat_skill_name_"+hero.ref.data_id+"_"+skill.data_id
        value=resolve_localization(snapshot.reports,source_id=sid,key=key,selected=selected,reference=reference,
            data_id=skill.data_id,coverage_complete=snapshot.coverage_complete)
        if len(value.entries)>1:
            value=LocalizedValue(LocalizationStatus.AMBIGUOUS,value.entries,value.language,value.fallback_step,skill.data_id)
        elif value.status is LocalizationStatus.OK and (len(value.entries)!=1 or not value.entries[0].text.strip()):
            value=LocalizedValue(LocalizationStatus.UNKNOWN,display_id=skill.data_id)
        return value,snapshot.index_revision,key

    def hero_text_candidates(self,record,*,selected,reference=None,claims=(),cancelled=lambda:False):
        """Bounded class token/prefix candidates and exact declared mode bark IDs.
        Preserve duplicates and source; category hints are not runtime bindings.
        """
        import re
        from dd_viewer.shared.models.hero_codex import CodexTextCandidate,CodexKeyClaim
        if record.ref.entity_type!="hero_class" or record.parsed_data.get("class_identity")!="DOCUMENTED_PATH_WITH_INDEX":
            raise ValueError("exact hero binding required")
        snapshot=self._index.localization_snapshot(record.ref.source_id)
        if snapshot.stale:return (), "ANALYSIS_UNAVAILABLE",False,snapshot.index_revision
        pattern=re.compile(r"(?:^|[_.-])"+re.escape(record.ref.data_id)+r"(?:$|[_.-])")
        if any(not isinstance(c,CodexKeyClaim) or c.origin_ref.source_id!=record.ref.source_id
               or c.file_ref not in record.related_files or c.field!="bark_override_id" for c in claims):
            raise ValueError("exact hero-local key claim required")
        by_key={}
        for claim in claims:
            by_key.setdefault(claim.key,[]).append(claim)
        prefix=record.ref.data_id+"+"
        keys=set(by_key)
        truncated=len(keys)>200
        for report in snapshot.reports:
            for entry in report.entries:
                if cancelled():raise InterruptedError()
                if (pattern.search(entry.key) or entry.key.startswith(prefix)) and entry.key!=record.parsed_data["localization_key_candidate"]:
                    keys.add(entry.key)
                    if len(keys)>200:
                        truncated=True
                        break
            if truncated:break
        # Resolve each candidate with the existing language fallback and coverage policy.
        rows=[]
        budget=262144
        remaining_entries=500
        ordered=sorted(keys,key=lambda key:(key not in by_key,key))
        for key in ordered[:200]:
            if cancelled():raise InterruptedError()
            value=resolve_localization(snapshot.reports,source_id=record.ref.source_id,key=key,selected=selected,
                reference=reference,coverage_complete=snapshot.coverage_complete)
            size=sum(len(e.text.encode("utf-8")) for e in value.entries)
            if size>budget or len(value.entries)>remaining_entries:
                truncated=True
                break
            budget-=size
            remaining_entries-=len(value.entries)
            direct=tuple(by_key.get(key,()))
            association="UNVERIFIED_KEY_TOKEN_CANDIDATE"
            category="UNCLASSIFIED"
            if direct:
                association="DECLARED_BARK_ID_EXACT_KEY_LOOKUP"
                category="MODE_BARK_ID"
            elif key.startswith(prefix):
                association="CLASS_PREFIX_KEY_CANDIDATE"
                suffix=key[len(prefix):]
                # Community-observed class+str_combat_knockback and
                # class+str_bark_encourage. Family labels are candidates,
                # not a verified trigger or an exhaustive native grammar.
                if suffix.startswith("str_combat_"):
                    category="COMBAT_KEY_CANDIDATE"
                elif suffix=="str_bark_encourage":
                    category="CAMPING_KEY_CANDIDATE"
                elif suffix.startswith("str_bark_"):
                    category="BARK_UNCLASSIFIED"
            # Journal source path is corroborated by the public depot manifest.
            # Exact text evidence is not proof of authorship or story ownership.
            if not direct and value.entries and all(e.file_ref.path.rsplit("/",1)[-1]=="journal.string_table.xml" for e in value.entries):
                category="JOURNAL_KEY_CANDIDATE"
            rows.append(CodexTextCandidate(key,value,association,category,direct))
        status="ANALYSIS_PARTIAL" if not snapshot.coverage_complete or truncated else "CANDIDATES_OBSERVED" if rows else "NOT_OBSERVED_IN_SUPPORTED_FIELDS"
        return tuple(rows),status,truncated,snapshot.index_revision

    def search_indexed(self, source_id, *, language, text="", limit=100):
        if self._index is None:
            raise ValueError("index not configured")
        return self._index.search_localization(source_id, language=language, text=text, limit=limit)


    def diagnose_indexed(self, file_ref, *, allowed_sources, expected_index_revision,
                         source_language, target_language, cancelled=lambda:False):
        """Read-only A07 diagnostic on a caller-authorized exact committed file.

        File-local coverage is independent of source-wide LOC2 availability.
        No fallback or implicit refresh; caller must discard outdated results.
        """
        from dataclasses import replace
        from dd_viewer.shared.models.file_ref import FileRef
        from dd_viewer.shared.models.identity import require_revision
        from dd_viewer.shared.models.localization import LocalizationIntegrity
        if self._index is None:raise ValueError("index not configured")
        if not isinstance(file_ref,FileRef) or file_ref.absolute_path is not None or file_ref.fingerprint is None:
            raise ValueError("exact relative fingerprinted file required")
        file_ref.require_exact()
        require_revision(expected_index_revision,"expected index revision")
        if any(not isinstance(v,str) or not v.strip() or len(v)>64 for v in (source_language,target_language)):
            raise ValueError("explicit language pair required")
        source_language,target_language=source_language.casefold(),target_language.casefold()
        if source_language==target_language:raise ValueError("distinct languages required")
        if file_ref.source_id not in allowed_sources:raise PermissionError("localization scope denied")
        if cancelled():raise InterruptedError()
        snapshot=self._index.localization_snapshot(file_ref.source_id)
        def unavailable(status):
            return LocalizationIntegrity(file_ref,source_language,target_language,status,
                index_revision=snapshot.index_revision,source_coverage_complete=snapshot.coverage_complete)
        if snapshot.stale or snapshot.index_revision!=expected_index_revision:return unavailable("STALE")
        reports=tuple(r for r in snapshot.reports if r.file_ref.path==file_ref.path)
        if len(reports)!=1:return unavailable("UNAVAILABLE")
        if reports[0].file_ref!=file_ref:return unavailable("STALE")
        report=diagnose_localization(reports[0],source_language=source_language,target_language=target_language,
            expected_fingerprint=file_ref.fingerprint,cancelled=cancelled)
        if cancelled():raise InterruptedError()
        if self._index.revision!=snapshot.index_revision:return unavailable("STALE")
        return replace(report,index_revision=snapshot.index_revision,source_coverage_complete=snapshot.coverage_complete)


    def list_diagnostic_files(self, source_id, *, allowed_sources, cancelled=lambda:False):
        """Bounded selection of committed localization files, no paths from UI."""
        from dd_viewer.shared.models.localization import LocalizationFileList,LocalizationFileChoice
        from dd_viewer.shared.models.identity import require_uuid
        require_uuid(source_id,"source id")
        if source_id not in allowed_sources:raise PermissionError("localization scope denied")
        if self._index is None:raise ValueError("index not configured")
        if cancelled():raise InterruptedError()
        snapshot=self._index.localization_snapshot(source_id)
        rows=[]
        if not snapshot.stale:
            for report in snapshot.reports[:500]:
                if cancelled():raise InterruptedError()
                languages=tuple(dict.fromkeys(e.language for e in report.entries))
                rows.append(LocalizationFileChoice(report.file_ref,report.status,languages[:128]))
        stale=snapshot.stale or self._index.revision!=snapshot.index_revision
        return LocalizationFileList(source_id,snapshot.index_revision,() if stale else tuple(rows),
            snapshot.coverage_complete and not stale,len(snapshot.reports)>500,stale)
