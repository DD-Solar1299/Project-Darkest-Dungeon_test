"""A07 read adapter only; translation editing and compiler are not enabled."""
from dd_viewer.backend.localization.xml_entries import read_entry, resolve_localization, resolve_entry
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

    def search_indexed(self, source_id, *, language, text="", limit=100):
        if self._index is None:
            raise ValueError("index not configured")
        return self._index.search_localization(source_id, language=language, text=text, limit=limit)
