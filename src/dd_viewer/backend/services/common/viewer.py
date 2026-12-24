"""A06 only calls approved A04/A08 read contracts; no direct storage or UI.
No record-to-localization key binding is established yet, so do not guess one.
"""
from dataclasses import replace
from dd_viewer.shared.contracts.query import Query,PageRequest,Page
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.viewer import ViewerDetail,RawPreview,DeclarationField,RecordDeclaration,BuffDescriptionLink,RawDescription
from dd_viewer.shared.models.hero_list import HeroCandidateItem
from dd_viewer.shared.models.localization import LocalizedValue,LocalizationStatus
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES
from dd_viewer.shared.errors import ErrorCode,ErrorCategory,Severity,ErrorInfo


def failure(code,key,revision=None):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.IDENTITY,Severity.ERROR,key),),revision=revision)


class ViewerService:
    def __init__(self,index,relations,localization=None,resources=None):
        self._index=index
        self._relations=relations
        self._localization=localization
        self._resources=resources

    def get_data_list(self,query,*,allowed_sources,base_sources=(),cancelled=lambda:False):
        if not isinstance(query,Query):
            return failure(ErrorCode.INVALID_INPUT,"viewer.list_query")
        allowed=tuple(allowed_sources)
        if query.source_filter is not None and not set(query.source_filter)<=set(allowed):
            return failure(ErrorCode.ACCESS_DENIED,"viewer.scope_denied")
        scoped=replace(query,source_filter=allowed if query.source_filter is None else query.source_filter)
        if scoped.scope=="hero_list":
            return self.get_hero_list(scoped,base_sources=base_sources,cancelled=cancelled)
        if scoped.scope=="hero_candidates":
            return self.get_hero_candidates(scoped,base_sources=base_sources)
        return self._index.query(scoped)

    def get_hero_list(self,query,*,base_sources=(),cancelled=lambda:False):
        """Complete bounded candidate set, then A04 final match/order/page.
        A10 preference snapshot supplied by P02; no A06→A10/A05 calls.
        """
        try:
            self._index.validate_hero_list_query(query)
        except (TypeError,ValueError):
            return failure(ErrorCode.INVALID_INPUT,"hero.list_query_invalid")
        rows=[]
        cache={}
        cursor=None
        revision=None
        complete=True
        while True:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            candidate_query=Query("hero_candidates",query.language,source_filter=query.source_filter,
                filters={"reference_language":query.filters["reference_language"]} if query.filters.get("reference_language") else {},
                page_request=PageRequest(100,cursor))
            result=self.get_hero_candidates(candidate_query,snapshot_cache=cache,include_search_names=True,base_sources=base_sources,cancelled=cancelled)
            if result.status in (ResultStatus.ERROR,ResultStatus.CANCELLED):
                return result
            if revision is not None and revision!=result.revision:
                return failure(ErrorCode.STALE_REVISION,"hero.list_revision_changed",revision)
            revision=result.revision
            complete=complete and result.data.total is not None
            rows.extend(result.data.items)
            cursor=result.data.next_cursor
            if len(rows)>1000 or (len(rows)==1000 and cursor is not None):
                return failure(ErrorCode.UNSUPPORTED,"hero.list_candidate_budget_exceeded",revision)
            if cursor is None:
                break
        result=self._index.finalize_hero_list(query,tuple(rows),expected_index_revision=revision.index_revision,complete=complete)
        if result.status is ResultStatus.ERROR:
            return result
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.IDENTITY,Severity.WARNING,"hero.game_semantics_unverified")
        warnings=(warning,)
        if result.data.total is None:
            warnings+=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.LOC,Severity.WARNING,"hero.list_coverage_unknown"),)
        return Result(ResultStatus.PARTIAL,result.data,warnings=warnings,revision=result.revision,
            verification=Verification.UNVERIFIED)

    def _hero_name(self,ref,languages,base_sources):
        """Name to show when the strict lookup has none, e.g. because one text table could not be read.

        Own texts (XML, then .loc2) in language order, then the base game's for a mod that changes a game
        hero. Several different texts for one key are not guessed between.
        """
        key="hero_class_name_"+ref.data_id
        for source_id in dict.fromkeys((ref.source_id,*base_sources)):
            for language in dict.fromkeys(x.casefold() for x in languages if x):
                texts=self._index.localization_texts(source_id,language,(key,)).get(key,())
                if len(texts)>1:return None
                if texts and texts[0].strip():return texts[0]
        return None

    def get_hero_candidates(self,query,*,snapshot_cache=None,include_search_names=False,base_sources=(),cancelled=lambda:False):
        """A06 consumes A04's exact inventory and existing parsed projection.
        Missing class identity and localization binding are not silently inferred.
        """
        result=self._index.hero_candidate_page(query)
        if result.status is ResultStatus.ERROR:
            return result
        rows=[]
        for candidate in result.data.items:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            projection=self._index.hero_projection(candidate.info_ref)
            if projection.revision!=result.revision:
                return failure(ErrorCode.STALE_REVISION,"hero.candidate_revision_changed",result.revision)
            item=HeroCandidateItem(candidate,
                projection.data.resistances if projection.data is not None else (),
                "STALE" if candidate.stale else "RAW_OBSERVED" if projection.data is not None else "UNAVAILABLE")
            bound=self._index.hero_class_for_file(candidate.info_ref)
            if bound.revision!=result.revision:
                return failure(ErrorCode.STALE_REVISION,"hero.candidate_revision_changed",result.revision)
            if bound.data is not None:
                record=bound.data
                localized=LocalizedValue(LocalizationStatus.UNKNOWN,display_id=record.ref.data_id)
                if self._localization is not None:
                    localized,loc_revision=self._localization.resolve_hero_name(record,selected=query.language,
                        reference=query.filters.get("reference_language"),snapshot_cache=snapshot_cache)
                    if loc_revision!=result.data.index_revision:
                        return failure(ErrorCode.STALE_REVISION,"hero.localization_revision_changed",result.revision)
                display=localized.entries[0].text if localized.status is LocalizationStatus.OK and len(localized.entries)==1 else None
                if display is None and localized.status is not LocalizationStatus.AMBIGUOUS:
                    display=self._hero_name(record.ref,(query.language,query.filters.get("reference_language"),"english"),base_sources)
                display=display or record.ref.data_id
                names=[]
                search_complete=include_search_names and self._localization is not None
                if include_search_names and self._localization is not None:
                    for language in dict.fromkeys((query.language,"english")):
                        name,loc_revision=self._localization.resolve_hero_name(record,selected=language,
                            snapshot_cache=snapshot_cache)
                        if loc_revision!=result.data.index_revision:
                            return failure(ErrorCode.STALE_REVISION,"hero.localization_revision_changed",result.revision)
                        if name.status not in (LocalizationStatus.OK,LocalizationStatus.FALLBACK_ID,LocalizationStatus.MISSING):
                            search_complete=False
                        if name.status is LocalizationStatus.OK and len(name.entries)==1 and name.language==language.casefold():
                            names.append(name.entries[0].text)
                if display!=record.ref.data_id:names.append(display)
                item=replace(item,search_complete=search_complete,search_names=tuple(dict.fromkeys(names)),identity_status="DOCUMENTED_PATH_WITH_INDEX",record_ref=record.ref,
                    id_index=record.parsed_data["id_index"],stat_fields=record.parsed_data["stat_fields"],
                    localized=localized,localization_status=localized.status.value,display_name=display,evidence=record.evidence)
            rows.append(item)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.IDENTITY,Severity.WARNING,"hero.game_semantics_unverified")
        page=Page(tuple(rows),result.data.index_revision,result.data.total,result.data.next_cursor)
        return Result(ResultStatus.PARTIAL,page,warnings=(*result.warnings,warning),
            revision=result.revision,verification=Verification.UNVERIFIED)

    def _with_standing(self,images,record,scope,inventory,base_scopes):
        """Fill in the standing picture and guild background from the hero's own files, then the base game's."""
        info=record.related_files[0]
        layers=[(scope,info.path.rsplit("/",1)[0],inventory)]
        header=images.guild_header
        for base in base_scopes:
            if base.ref.source_id==scope.ref.source_id:continue
            other=self._index.hero_info_file(base.ref.source_id,record.ref.data_id)
            bound=self._index.hero_class_for_file(other).data if other is not None else None
            if bound is None:continue
            files,complete,_=self._index.hero_image_inventory(other)
            layers.append((base,other.path.rsplit("/",1)[0],files))
            if header.status=="MISSING":
                header=self._resources.resolve_hero_images(base,bound,files,complete=complete,budget=[MAX_IMAGE_BYTES],roster_mode="metadata").guild_header
        standing=images.standing
        if standing.status!="PNG_READY":
            standing=self._resources.standing_picture(layers) or standing
        return replace(images,standing=standing,guild_header=header)

    def attach_hero_images(self,result,*,scopes,base_scopes=(),cancelled=lambda:False,roster_mode='metadata',standing=False):
        """Only final requested page receives bounded static preview bytes."""
        if self._resources is None or result.data is None or result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            return result
        from dd_viewer.shared.models.hero_images import HeroImages,HeroImage,MAX_LIST_BYTES,MAX_PAGE_BYTES
        by_id={scope.ref.source_id:scope for scope in scopes}
        rows=[]
        budget=[MAX_LIST_BYTES if standing else MAX_PAGE_BYTES]
        for row in result.data.items:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            scope=by_id.get(row.candidate.info_ref.source_id)
            if row.record_ref is None or row.candidate.stale or scope is None or scope.ref.source_revision!=row.candidate.source_revision:
                images=HeroImages(HeroImage("STANDING","UNKNOWN",reason="unbound or stale class"),
                    HeroImage("GUILD_HEADER","UNKNOWN",reason="unbound or stale class"))
            else:
                record=self._index.get_record(row.record_ref,allowed_sources=tuple(by_id),
                    expected_index_revision=result.data.index_revision)
                inventory,complete,revision=self._index.hero_image_inventory(row.candidate.info_ref)
                if revision!=result.data.index_revision:
                    return failure(ErrorCode.STALE_REVISION,"hero.image_revision_changed",result.revision)
                if record.status is not ResultStatus.OK or record.data.related_files!=(row.candidate.info_ref,):
                    images=HeroImages(HeroImage("STANDING","UNKNOWN",reason="record unavailable"),
                        HeroImage("GUILD_HEADER","UNKNOWN",reason="record unavailable"))
                else:
                    images=self._resources.resolve_hero_images(scope,record.data,inventory,complete=complete,budget=budget,roster_mode=roster_mode)
                    if standing:
                        images=self._with_standing(images,record.data,scope,inventory,base_scopes)
            rows.append(replace(row,images=images,image_status=images.standing.status))
        page=Page(tuple(rows),result.data.index_revision,result.data.total,result.data.next_cursor)
        return replace(result,data=page)

    def get_static_hero(self,ref,*,allowed_sources,expected_index_revision,language,reference,scopes,base_scopes=(),cancelled=lambda:False):
        from dd_viewer.shared.models.hero_viewer import StaticHeroViewer
        from dd_viewer.shared.models.inventory import FileKind
        from dd_viewer.shared.models.parsed import ParseStatus
        from dd_viewer.shared.models.hero_images import MAX_PAGE_BYTES
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        if ref.entity_type!="hero_class":
            return failure(ErrorCode.INVALID_INPUT,"hero.viewer_exact_class_required")
        base=self.get_data(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision)
        if base.status is ResultStatus.ERROR:
            return base
        detail=base.data
        record=detail.record
        revision=base.revision
        if record.metadata["stale"] or len(record.related_files)!=1:
            return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
        info=record.related_files[0]
        art,files,complete,index_rev=self._index.hero_definition_inventory(info)
        if index_rev!=revision.index_revision:
            return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
        art_ref=None
        art_raw=None
        status="MISSING_OR_UNKNOWN"
        if art is not None and art.kind is FileKind.HERO_ART:
            snapshot=self._index.file_snapshot(art.ref)
            if snapshot.revision!=revision:
                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
            if snapshot.status is ResultStatus.OK and snapshot.data.parsed is not None and snapshot.data.parsed.status is ParseStatus.OK:
                parsed=snapshot.data.parsed
                art_ref=art.ref
                status="EXACT_SIBLING"
                try:
                    import codecs
                    data=parsed.raw
                    text=codecs.getincrementaldecoder("utf-8-sig")("strict").decode(data[:131072],final=len(data)<=131072)
                except UnicodeError:
                    text=None
                art_raw=RawPreview(art_ref,parsed.status,parsed.parser_version,text,len(data),len(data)>131072)
            else:
                status="UNVERIFIED_ART"
        elif art is not None:
            status="UNVERIFIED_ART"
        projected=self._index.hero_projection(info,art_ref)
        if projected.revision!=revision:
            return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
        projection=projected.data if projected.status in (ResultStatus.OK,ResultStatus.PARTIAL) else None
        if projection is None and art_ref is not None:
            # Isolate ambiguous art/component grouping from the info-only view.
            fallback=self._index.hero_projection(info)
            if fallback.revision!=revision:
                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
            projection=fallback.data
            status="UNVERIFIED_COMPONENT_PAIR"
        if self._localization is not None:
            localized,loc_rev=self._localization.resolve_hero_name(record,selected=language,reference=reference)
            if loc_rev!=index_rev:
                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
            if localized.status not in (LocalizationStatus.OK,LocalizationStatus.AMBIGUOUS):
                localized=replace(localized,display_id=self._hero_name(ref,(language,reference,"english"),
                    tuple(s.ref.source_id for s in base_scopes)) or ref.data_id)
            detail=replace(detail,localization=localized)
        images=None
        scope=next((s for s in scopes if s.ref.source_id==ref.source_id),None)
        if scope is not None and self._resources is not None:
            inventory,coverage,img_rev=self._index.hero_image_inventory(info)
            if img_rev!=index_rev:
                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
            images=self._resources.resolve_hero_images(scope,record,inventory,complete=coverage,budget=[MAX_PAGE_BYTES],roster_mode='all')
            images=self._with_standing(images,record,scope,inventory,base_scopes)
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        from dd_viewer.shared.models.related import RelationDirection
        from dd_viewer.shared.models.hero_skill import EffectBuffObservation
        skills=[]
        cache={}
        # Per hero-detail request, not a new graph traversal or runtime service.
        # Bound extra effect reads and returned buff rows; retain each first-hop occurrence.
        remaining_effect_reads=128
        remaining_buff_rows=512
        for skill in self._index.hero_skill_projection(projection):
            levels=[]
            for level in skill.levels:
                if cancelled():return Result(ResultStatus.CANCELLED)
                if level.record_ref is not None:
                    rel=self._relations.get_relations(level.record_ref,allowed_sources=allowed_sources,
                        direction=RelationDirection.OUTGOING,target_type="effect",page_request=PageRequest(100),
                        expected_index_revision=index_rev)
                    if rel.revision!=revision:
                        return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
                    if rel.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                        declared=tuple(f.values for f in level.node.fields if f.name=="effect")
                        invalid=any(not values or any(not t.value.strip() for t in values) for values in declared)
                        complete=(not invalid and rel.data.total is not None and rel.data.next_cursor is None
                            and len(rel.data.items)==sum(len(values) for values in declared))
                        paths=[]
                        for effect in rel.data.items:
                            if cancelled():return Result(ResultStatus.CANCELLED)
                            target=effect.other_ref
                            if target is None:
                                paths.append(EffectBuffObservation(effect,coverage="UNRESOLVED_EFFECT"))
                                continue
                            if target.source_id!=level.record_ref.source_id or target.entity_type!="effect":
                                paths.append(EffectBuffObservation(effect,coverage="UNAVAILABLE"))
                                continue
                            if remaining_effect_reads<=0 or remaining_buff_rows<=0:
                                paths.append(EffectBuffObservation(effect,coverage="LIMITED"))
                                continue
                            remaining_effect_reads-=1
                            observed=self._index.get_record(target,allowed_sources=allowed_sources,
                                expected_index_revision=index_rev)
                            if observed.revision!=revision:
                                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
                            if observed.status is not ResultStatus.OK or observed.data.ref!=target:
                                paths.append(EffectBuffObservation(effect,coverage="UNAVAILABLE"))
                                continue
                            if cancelled():return Result(ResultStatus.CANCELLED)
                            buffs=self._relations.get_relations(target,allowed_sources=allowed_sources,
                                direction=RelationDirection.OUTGOING,target_type="buff",
                                page_request=PageRequest(min(100,remaining_buff_rows)),
                                expected_index_revision=index_rev)
                            if buffs.revision!=revision:
                                return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
                            if buffs.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
                                paths.append(EffectBuffObservation(effect,coverage="UNAVAILABLE"))
                                continue
                            rows=buffs.data.items
                            remaining_buff_rows-=len(rows)
                            fields=tuple(values for name,values in observed.data.parsed_data.get("fields",()) if name=="buff_ids")
                            invalid_buffs=any(not values or any(not v.strip() for v in values) for values in fields)
                            if buffs.data.next_cursor is not None:
                                coverage="LIMITED"
                            elif invalid_buffs:
                                coverage="EMPTY_OR_INVALID_DECLARATION"
                            elif buffs.data.total is None or len(rows)!=sum(len(values) for values in fields):
                                coverage="PARTIAL_OR_UNKNOWN"
                            elif not fields:
                                coverage="NOT_DECLARED"
                            else:
                                coverage="DIRECT_CLAIMS_COMPLETE"
                            paths.append(EffectBuffObservation(effect,rows,coverage))
                        level=replace(level,effects=rel.data.items,effects_complete=complete,effect_buffs=tuple(paths))
                levels.append(level)
            skill=replace(skill,levels=tuple(levels))
            if self._localization is not None:
                localized,loc_rev,key=self._localization.resolve_hero_skill_name(record,skill,selected=language,
                    reference=reference,snapshot_cache=cache)
                if loc_rev is not None and loc_rev!=index_rev:
                    return failure(ErrorCode.STALE_REVISION,"hero.viewer_stale",revision)
                skill=replace(skill,localized_name=localized,localization_key=key)
            skills.append(skill)
        from dd_viewer.backend.services.common.hero_mechanics import inspect_mechanics
        try:mechanics=inspect_mechanics(self._index,ref,index_rev,projection,tuple(skills),cancelled)
        except InterruptedError:return Result(ResultStatus.CANCELLED)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"hero.viewer_static_only")
        return Result(ResultStatus.PARTIAL,StaticHeroViewer(detail,projection,status,art_raw,files,complete,images,skills=tuple(skills),mechanics=mechanics),
            warnings=(*base.warnings,warning),revision=revision,verification=Verification.UNVERIFIED)

    def get_hero_skins(self,ref,*,allowed_sources,scan_sources,ready_sources,expected_index_revision,cancelled=lambda:False):
        """Read-only HS-01 inventory foundation. No runtime, effective files or merge approval."""
        from dd_viewer.backend.services.common.skin_discovery import inspect_skin_candidates
        if cancelled():return Result(ResultStatus.CANCELLED)
        if ref.entity_type!="hero_class" or ref.source_id not in ready_sources:
            return failure(ErrorCode.STALE_REVISION,"skin.hero_source_not_current")
        base=self._index.get_record(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision)
        if base.status is ResultStatus.ERROR:return base
        if base.status is not ResultStatus.OK or base.data.ref!=ref or base.data.metadata["stale"] or len(base.data.related_files)!=1:
            return failure(ErrorCode.STALE_REVISION,"skin.hero_stale",base.revision)
        try:
            report=inspect_skin_candidates(self._index,base.data,scan_sources,ready_sources,base.revision.index_revision,cancelled)
        except InterruptedError:return Result(ResultStatus.CANCELLED)
        except ValueError:return failure(ErrorCode.STALE_REVISION,"skin.inventory_stale",base.revision)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"skin.effective_scope_and_compatibility_unverified")
        return Result(ResultStatus.PARTIAL,report,warnings=(warning,),revision=base.revision,verification=Verification.UNVERIFIED)

    def get_skin_preview(self,ref,*,scope,ready_sources,candidate_id,file,expected_index_revision,cancelled=lambda:False):
        """Reconstruct candidate from trusted current A04 inventory; never trust caller file membership."""
        from dd_viewer.shared.models.hero_skins import SkinPreview
        if self._resources is None:return failure(ErrorCode.UNSUPPORTED,"skin.preview_unconfigured")
        scan=self.get_hero_skins(ref,allowed_sources=ready_sources,scan_sources=(scope.ref,),
            ready_sources=ready_sources,expected_index_revision=expected_index_revision,cancelled=cancelled)
        if scan.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return scan
        candidate=next((c for c in scan.data.candidates if c.candidate_id==candidate_id),None)
        if candidate is None or candidate.source!=scope.ref or not any(r.ref==file and r.role in ("PNG","FX_PNG","ATLAS","FX_ATLAS","SKEL","FX_SKEL") for r in candidate.files):
            return failure(ErrorCode.ACCESS_DENIED,"skin.preview_file_not_in_candidate",scan.revision)
        if cancelled():return Result(ResultStatus.CANCELLED)
        if file.path.casefold().endswith(".skel"):
            try:spine=self._resources.inspect_skin_spine(scope,candidate,file,cancelled=cancelled)
            except InterruptedError:return Result(ResultStatus.CANCELLED)
            if cancelled():return Result(ResultStatus.CANCELLED)
            report=SkinPreview(ref,scan.revision.index_revision,candidate_id,scope.ref,file,
                spine.status,reason="Static skeleton/atlas/texture inspection; no playback",spine=spine)
            warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"skin.spine_runtime_blocked")
            return Result(ResultStatus.PARTIAL,report,warnings=(warning,),revision=scan.revision,verification=Verification.UNVERIFIED)
        observation=self._index.resource_observation(file)
        if observation.revision!=scan.revision:return failure(ErrorCode.STALE_REVISION,"skin.preview_revision_changed",scan.revision)
        observed=observation.data if observation.status is ResultStatus.OK else None
        asset,pages,status,reason=self._resources.preview_skin_asset(scope,candidate,file,observed)
        if cancelled():return Result(ResultStatus.CANCELLED)
        report=SkinPreview(ref,scan.revision.index_revision,candidate_id,scope.ref,file,status,asset,pages,reason)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"skin.preview_static_only")
        return Result(ResultStatus.PARTIAL,report,warnings=(warning,),revision=scan.revision,verification=Verification.UNVERIFIED)

    def get_hero_codex(self,ref,*,allowed_sources,expected_index_revision,language,reference,cancelled=lambda:False):
        from dd_viewer.shared.models.hero_codex import HeroCodex,CodexKeyClaim
        base=self.get_static_hero(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision,
            language=language,reference=reference,scopes=(),cancelled=cancelled)
        if base.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return base
        view=base.data
        rows,status,truncated=(),"ANALYSIS_UNAVAILABLE",False
        claims=[]
        if view.mechanics is not None:
            for evidence in view.mechanics.evidence:
                if cancelled():return Result(ResultStatus.CANCELLED)
                if evidence.kind!="MODE_DECLARATION" or evidence.ref is None:continue
                fields=tuple(f for f in evidence.node.fields if f.name=="bark_override_id")
                if len(fields)!=1 or len(fields[0].values)!=1:continue
                field=fields[0]
                token=field.values[0]
                if token.value:
                    claims.append(CodexKeyClaim(token.value,evidence.ref,evidence.file_ref,field.line,field.name,token.raw))
        if self._localization is not None:
            try:rows,status,truncated,revision=self._localization.hero_text_candidates(view.detail.record,selected=language,reference=reference,claims=tuple(claims),cancelled=cancelled)
            except InterruptedError:return Result(ResultStatus.CANCELLED)
            if revision!=base.revision.index_revision:return failure(ErrorCode.STALE_REVISION,"hero.codex_stale",base.revision)
        if cancelled():return Result(ResultStatus.CANCELLED)
        journal_status="KEY_TOKEN_CANDIDATES_ONLY" if any(row.category=="JOURNAL_KEY_CANDIDATE" for row in rows) else "UNVERIFIED_MAPPING"
        from dd_viewer.backend.services.common.codex_content import read_content
        from dd_viewer.backend.services.common.codex_related import inspect_related_content
        from dd_viewer.backend.services.common.codex_special_events import inspect_special_events
        from dd_viewer.backend.services.common.build_upgrade import inspect_buildings
        try:
            parties,party_status=read_content(self._index,self._relations,self._localization,ref,"party_definition",allowed_sources,base.revision,language,reference,cancelled)
            events,event_status=read_content(self._index,self._relations,self._localization,ref,"town_event",allowed_sources,base.revision,language,reference,cancelled)
            buildings=inspect_buildings(self._index,ref,language,base.revision,cancelled)
            related=inspect_related_content(self._index,self._relations,view,allowed_sources,base.revision,language,cancelled)
            special=inspect_special_events(self._index,self._relations,ref,allowed_sources,base.revision,cancelled)
        except InterruptedError:return Result(ResultStatus.CANCELLED)
        except ValueError:return failure(ErrorCode.STALE_REVISION,"hero.codex_content_stale",base.revision)
        report=HeroCodex(ref,base.revision.index_revision,view.detail,self._index.registered_hero_names(ref),rows,status,truncated,view.mechanics,journal_status=journal_status,
            party_status=party_status,town_event_status=event_status,parties=parties,town_events=events,buildings=buildings,
            related_content_status=related.coverage,related_content=related,special_event_status=special.coverage,special_events=special)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"hero.codex_mapping_unverified")
        return Result(ResultStatus.PARTIAL,report,warnings=(*base.warnings,warning),revision=base.revision,verification=Verification.UNVERIFIED)

    def compare_hero_build(self,ref,*,allowed_sources,expected_index_revision,language,reference,comparison,cancelled=lambda:False):
        from dd_viewer.backend.services.common.build_comparison import compare_builds
        from dd_viewer.shared.models.build_comparison import BuildComparisonRequest
        if not isinstance(comparison,BuildComparisonRequest):return failure(ErrorCode.INVALID_INPUT,"build.compare_request")
        results=[]
        for selection in (comparison.left,comparison.right):
            result=self.get_hero_build(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision,
                language=language,reference=reference,selection=selection,cancelled=cancelled)
            if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return result
            results.append(result)
        if cancelled():return Result(ResultStatus.CANCELLED)
        if results[0].revision!=results[1].revision:return failure(ErrorCode.STALE_REVISION,"build.compare_index_changed")
        try:compared=compare_builds(results[0].data,results[1].data,comparison)
        except ValueError:return failure(ErrorCode.INVALID_INPUT,"build.compare_context",results[0].revision)
        return Result(ResultStatus.PARTIAL,compared,warnings=(*results[0].warnings,*results[1].warnings),
            revision=results[0].revision,verification=Verification.UNVERIFIED)

    def attach_build_handoff(self,result,expected,*,allowed_sources,language,reference,cancelled=lambda:False):
        # Rebuild authoritative A06 projection. Never trust caller-supplied stats,
        # execution flags, relations or final values, even if refs match.
        if result.data.detail.record.ref!=expected.hero_ref or result.revision.index_revision!=expected.index_revision:
            return failure(ErrorCode.STALE_REVISION,"build.handoff_context",result.revision)
        selection=None if expected.mode=="BASE" else expected.selection
        rebuilt=self.get_hero_build(expected.hero_ref,allowed_sources=allowed_sources,expected_index_revision=expected.index_revision,
            language=language,reference=reference,selection=selection,cancelled=cancelled)
        if rebuilt.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return rebuilt
        if rebuilt.revision!=result.revision or rebuilt.data!=expected:
            return failure(ErrorCode.STALE_REVISION,"build.handoff_changed",result.revision)
        return replace(result,data=replace(result.data,build_snapshot=rebuilt.data),warnings=(*result.warnings,*rebuilt.warnings))

    def check_hero_build(self,ref,*,allowed_sources,expected_index_revision,language,reference,selection,cancelled=lambda:False):
        from dd_viewer.shared.models.build_library import BuildReferenceCheck,ReferenceIssue
        from dd_viewer.shared.models.identity import RevisionContext
        refs=tuple(x for x in (ref,selection.weapon,selection.armour,*selection.skill_refs,*selection.modifiers,selection.mechanic_mode) if x is not None)
        issues=[]
        revision=RevisionContext(index_revision=expected_index_revision)
        for target in refs:
            if cancelled():return Result(ResultStatus.CANCELLED)
            observed=self._index.get_record(target,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision)
            if observed.revision!=revision:
                return failure(ErrorCode.STALE_REVISION,"build.restore_index_changed",observed.revision)
            if observed.status is not ResultStatus.OK:
                reason=observed.errors[0].message_key if observed.errors else "STALE_OR_UNKNOWN"
                if not any(x.ref==target for x in issues):issues.append(ReferenceIssue(target,reason))
        snapshot=None
        if not issues:
            checked=self.get_hero_build(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision,
                language=language,reference=reference,selection=selection,cancelled=cancelled)
            if checked.status is ResultStatus.CANCELLED:return checked
            if checked.revision!=revision:return failure(ErrorCode.STALE_REVISION,"build.restore_index_changed",checked.revision)
            if checked.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                snapshot=checked.data
            else:issues.append(ReferenceIssue(ref,"BUILD_CONTEXT_UNVERIFIED"))
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"build.restore_requires_validation")
        return Result(ResultStatus.PARTIAL,BuildReferenceCheck(ref,selection,expected_index_revision,tuple(issues),snapshot),
            warnings=(warning,),revision=revision,verification=Verification.UNVERIFIED)

    def get_hero_build(self,ref,*,allowed_sources,expected_index_revision,language,reference,selection=None,cancelled=lambda:False):
        from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot
        from dd_viewer.backend.services.common.hero_build_projection import stat_slots,effect_evidence
        from dd_viewer.backend.services.common.build_modifiers import inspect_modifiers
        from dd_viewer.backend.services.common.build_upgrade import inspect_upgrades
        from dd_viewer.backend.services.common.hero_recommendations import recommendation
        from dd_viewer.backend.services.common.hero_mechanics import with_virtual_mode
        # No resource payload or second parser. Consume the same committed A06
        # class/skill/relationship projection; no A11/A13 or game computation.
        result=self.get_static_hero(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision,
            language=language,reference=reference,scopes=(),cancelled=cancelled)
        if result.status not in (ResultStatus.OK,ResultStatus.PARTIAL):return result
        view=result.data
        equipment=self._index.hero_equipment_projection(view.projection,ref)
        mode="BASE" if selection is None else "USER_PREVIEW"
        if selection is None:
            def base(kind):
                refs=[o.ref for o in equipment if o.ref.entity_type==kind and o.base_candidate]
                return refs[0] if len(refs)==1 else None
            selection=BuildSelection(0,base("weapon"),base("armour"))
        elif not isinstance(selection,BuildSelection):
            return failure(ErrorCode.INVALID_INPUT,"build.invalid_selection",result.revision)
        available={o.ref for o in equipment}
        skills={l.record_ref for s in view.skills for l in s.levels if l.record_ref is not None}
        if any(x is not None and x not in available for x in (selection.weapon,selection.armour)) or (
                any(skill not in skills for skill in selection.skill_refs)):
            return failure(ErrorCode.ACCESS_DENIED,"build.component_outside_exact_class",result.revision)
        if cancelled():return Result(ResultStatus.CANCELLED)
        base_rows=tuple(view.detail.record.parsed_data.get("stat_fields",()))
        effects,coverage=effect_evidence(view.skills,selection)
        try:
            modifiers,sets=inspect_modifiers(self._index,self._relations,ref,selection,allowed_sources,result.revision,cancelled)
            upgrades,buildings=inspect_upgrades(self._index,ref,selection,equipment,view.skills,language,result.revision,cancelled)
            mechanics=with_virtual_mode(view.mechanics,selection.mechanic_mode)
        except InterruptedError:return Result(ResultStatus.CANCELLED)
        except ValueError:return failure(ErrorCode.ACCESS_DENIED,'build.modifier_unavailable',result.revision)
        snapshot=BuildSnapshot(ref,result.revision.index_revision,view.detail.localization,mode,selection,
            base_rows,equipment,view.skills,stats=stat_slots(base_rows,equipment,selection),potential_effects=effects,effect_coverage=coverage,modifier_observations=modifiers,set_observations=sets,upgrade_observations=upgrades,buildings=buildings,initial_recommendation=recommendation(ref),mechanics=mechanics)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RESOURCE,Severity.WARNING,"build.calculation_unverified")
        return Result(ResultStatus.PARTIAL,snapshot,warnings=(*result.warnings,warning),revision=result.revision,
            verification=Verification.UNVERIFIED)

    def get_hero_file(self,hero_ref,file_ref,*,allowed_sources,expected_index_revision):
        """Read committed parse only. Never open arbitrary paths or binary data."""
        base=self._index.get_record(hero_ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision)
        if base.status is not ResultStatus.OK:return failure(ErrorCode.STALE_REVISION,"hero.file_record_unavailable",base.revision)
        record=base.data
        rev=base.revision
        if hero_ref.entity_type!="hero_class" or len(record.related_files)!=1:
            return failure(ErrorCode.INVALID_INPUT,"hero.file_record_invalid",rev)
        _,files,_,current=self._index.hero_definition_inventory(record.related_files[0])
        if current!=rev.index_revision or file_ref not in files or file_ref.fingerprint is None:
            return failure(ErrorCode.ACCESS_DENIED,"hero.file_outside_context",rev)
        snapshot=self._index.file_snapshot(file_ref)
        if snapshot.revision!=rev or snapshot.status is not ResultStatus.OK or snapshot.data.entry.ref!=file_ref:
            return failure(ErrorCode.STALE_REVISION,"hero.file_snapshot_unavailable",rev)
        parsed=snapshot.data.parsed
        if parsed is None:
            raw=RawPreview(file_ref,None,None,None,snapshot.data.entry.size_bytes,False)
        else:
            import codecs
            data=parsed.raw
            try:text=codecs.getincrementaldecoder("utf-8-sig")("strict").decode(data[:131072],final=len(data)<=131072)
            except UnicodeError:text=None
            raw=RawPreview(file_ref,parsed.status,parsed.parser_version,text,len(data),len(data)>131072)
        warning=ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.IO,Severity.WARNING,"hero.file_committed_preview_only")
        return Result(ResultStatus.PARTIAL,raw,warnings=(warning,),revision=rev,verification=Verification.UNVERIFIED)

    @staticmethod
    def _declaration(record):
        """A06 neutral record projection; no tooltip binding, units or activation."""
        from collections.abc import Mapping
        import json
        ref=record.ref
        dark=ref.entity_type=="effect"
        form="DARKEST_RAW_TOKENS" if dark else "JSON_PARSED_VALUES"
        if record.metadata["stale"]:
            return RecordDeclaration(ref,record.evidence,(),"STALE",form)
        raw=record.raw_data.get("fields")
        pairs=raw if dark else raw.get("object_pairs") if isinstance(raw,Mapping) else None
        if not isinstance(pairs,tuple):
            return RecordDeclaration(ref,record.evidence,(),"UNAVAILABLE",form)
        # Bounded, JSON-like representation of parsed values. Preserve duplicate
        # object keys as ordered pairs, never collapse to a dict of game fields.
        remaining_nodes=256
        def display(value,depth=0):
            nonlocal remaining_nodes
            if depth>=4 or remaining_nodes<=0:return "<LIMITED>",True
            remaining_nodes-=1
            if isinstance(value,Mapping):
                children=value.get("object_pairs")
                if not isinstance(children,tuple):return "<UNAVAILABLE>",True
                parts=[]
                limited=len(children)>16
                for name,child in children[:16]:
                    name,short=display(name,depth+1)
                    text,cut=display(child,depth+1)
                    parts.append(name+": "+text)
                    limited|=short or cut
                    if remaining_nodes<=0:
                        limited=True
                        break
                text="{"+", ".join(parts)+"}"
            elif isinstance(value,tuple):
                parts=[]
                limited=len(value)>16
                for child in value[:16]:
                    text,cut=display(child,depth+1)
                    parts.append(text)
                    limited|=cut
                    if remaining_nodes<=0:
                        limited=True
                        break
                text="["+ ", ".join(parts)+"]"
            elif type(value) in (str,int,float,bool) or value is None:
                if isinstance(value,str) and len(value)>512:
                    return json.dumps(value[:512],ensure_ascii=False)+" <LIMITED>",True
                text=json.dumps(value,ensure_ascii=False,allow_nan=False)
                limited=False
            else:return "<UNAVAILABLE>",True
            return (text[:1024]+" <LIMITED>",True) if len(text)>1024 else (text,limited)
        # Limit presentation, not the stored raw record. Include missing known
        # fields explicitly; do not substitute zero, false or an empty value.
        expected={"effect":("chance","duration","buff_ids"),"buff":("stat_type","stat_sub_type","amount","rule_type","rule_data","has_description"),"trinket":("buffs","hero_class_requirements","set_id","description_tooltip_id")}[ref.entity_type]
        names={}
        limited=len(pairs)>128
        for name,value in pairs[:128]:
            if name in names:names[name].append(value)
            elif len(names)<40:names[name]=[value]
            else:limited=True
        # An omitted suffix can contain duplicate fields; don't certify a
        # partially inspected prefix as a unique field.
        fields=[]
        for name,values in names.items():
            if len(name)>256:
                limited=True
                continue
            if len(values)>1:
                fields.append(DeclarationField(name,"AMBIGUOUS_DUPLICATE"))
                continue
            if len(pairs)>128:
                fields.append(DeclarationField(name,"UNVERIFIED_LIMIT"))
                continue
            value=values[0]
            if value is None:fields.append(DeclarationField(name,"NULL"))
            elif (dark and not value) or value=="" or value==():fields.append(DeclarationField(name,"EMPTY"))
            else:
                text,cut=display(value)
                fields.append(DeclarationField(name,"LIMITED" if cut else "DECLARED",(text,)))
                limited|=cut
        for name in expected:
            if name not in names:
                fields.append(DeclarationField(name,"UNKNOWN_LIMIT" if limited else "NOT_DECLARED"))
        coverage="LIMITED" if limited else "PARTIAL" if any(f.status=="AMBIGUOUS_DUPLICATE" for f in fields) else "OBSERVED"
        return RecordDeclaration(ref,record.evidence,tuple(fields),coverage,form)

    def _raw_description(self,record,allowed_sources,revision):
        from dd_viewer.shared.models.related import RelationDirection
        ref=record.ref
        root=self._declaration(record)
        if root.coverage=="STALE":return RawDescription(root,buff_coverage="STALE")
        if ref.entity_type=="buff":return RawDescription(root)
        # Only explicit outgoing Buff edges, not a recursive graph or an
        # inferred cross-source lookup. Per selection, at most 16 target reads.
        outgoing=self._relations.get_relations(ref,allowed_sources=allowed_sources,
            direction=RelationDirection.OUTGOING,target_type="buff",page_request=PageRequest(16),
            expected_index_revision=revision.index_revision)
        if outgoing.revision!=revision:
            return failure(ErrorCode.STALE_REVISION,"viewer.index_stale",revision)
        if outgoing.status not in (ResultStatus.OK,ResultStatus.PARTIAL):
            return RawDescription(root,buff_coverage="UNAVAILABLE")
        links=[]
        for item in outgoing.data.items:
            target=item.other_ref
            declaration=None
            if target is not None and target.source_id==ref.source_id and target.entity_type=="buff":
                got=self._index.get_record(target,allowed_sources=allowed_sources,
                    expected_index_revision=revision.index_revision)
                if got.revision!=revision:return failure(ErrorCode.STALE_REVISION,"viewer.index_stale",revision)
                if got.status is ResultStatus.OK and got.data.ref==target:
                    declaration=self._declaration(got.data)
            links.append(BuffDescriptionLink(item,declaration))
        declaration_name="buff_ids" if ref.entity_type=="effect" else "buffs"
        declared=next((f for f in root.fields if f.name==declaration_name),None)
        if outgoing.data.next_cursor is not None:coverage="LIMITED"
        elif (declared is None or declared.status not in ("DECLARED","NOT_DECLARED","EMPTY")
            or (ref.entity_type=="effect" and declared.status=="EMPTY")
            or (ref.entity_type=="trinket" and record.parsed_data.get("buff_ids") is None and declared.status!="NOT_DECLARED")
            or outgoing.data.total is None or any(x.declaration is None for x in links)):
            coverage="PARTIAL_OR_UNKNOWN"
        elif declared.status=="NOT_DECLARED":coverage="NOT_DECLARED"
        elif declared.status=="EMPTY":coverage="EMPTY_DECLARATION"
        else:coverage="DIRECT_CLAIMS_ONLY"
        return RawDescription(root,tuple(links),coverage)

    def get_data(self,ref,*,allowed_sources,expected_index_revision=None):
        result=self._index.get_record(ref,allowed_sources=allowed_sources,expected_index_revision=expected_index_revision)
        if result.status is ResultStatus.ERROR:
            return result
        record=result.data
        revision=result.revision
        warnings=list(result.warnings)
        previews=[]
        for file_ref in record.related_files:
            if file_ref.source_id!=ref.source_id or file_ref.source_id not in allowed_sources:
                return failure(ErrorCode.ACCESS_DENIED,"viewer.scope_denied",revision)
            raw=self._index.file_snapshot(file_ref)
            if raw.revision!=revision:
                return failure(ErrorCode.STALE_REVISION,"viewer.index_stale",revision)
            if raw.status is ResultStatus.ERROR or raw.data.parsed is None:
                previews.append(RawPreview(file_ref,None,None,None,None,False))
                warnings.append(ErrorInfo(ErrorCode.NOT_FOUND,ErrorCategory.IO,Severity.WARNING,"viewer.raw_unavailable",file_ref=file_ref))
                continue
            parsed=raw.data.parsed
            data=parsed.raw
            # Decode a bounded text prefix without silently replacing invalid bytes.
            prefix=data[:131072]
            text=None
            try:
                import codecs
                decoder=codecs.getincrementaldecoder("utf-8-sig")("strict")
                text=decoder.decode(prefix,final=len(prefix)==len(data))
            except UnicodeError:
                warnings.append(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.IO,Severity.WARNING,"viewer.raw_encoding",file_ref=file_ref))
            previews.append(RawPreview(file_ref,parsed.status,parsed.parser_version,text,len(data),len(prefix)<len(data)))
            warnings.extend(raw.warnings)
            if len(prefix)<len(data):
                warnings.append(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.IO,Severity.WARNING,"viewer.raw_preview_limited",file_ref=file_ref))
        related=self._relations.get_relations(ref,allowed_sources=allowed_sources,page_request=PageRequest(100),
            expected_index_revision=revision.index_revision)
        if related.status is ResultStatus.ERROR:
            return related
        if related.revision!=revision:
            return failure(ErrorCode.STALE_REVISION,"viewer.index_stale",revision)
        warnings.extend(related.warnings)
        if related.data.next_cursor is not None:
            warnings.append(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RELATION,Severity.WARNING,"viewer.relation_preview_limited",record_ref=ref))
        localization=LocalizedValue(LocalizationStatus.UNKNOWN,display_id=ref.data_id)
        warnings.append(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.LOC,Severity.WARNING,"viewer.localization_binding_unknown",record_ref=ref))
        description=None
        if ref.entity_type in ("effect","buff","trinket"):
            description=self._raw_description(record,allowed_sources,revision)
            if isinstance(description,Result):return description
        return Result(ResultStatus.PARTIAL,ViewerDetail(record,tuple(previews),localization,related.data,description),
            warnings=tuple(warnings),evidence=record.evidence,revision=revision,verification=Verification.UNVERIFIED)
