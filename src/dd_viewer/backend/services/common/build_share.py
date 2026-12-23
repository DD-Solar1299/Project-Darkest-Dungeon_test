"""Finds the parts of a shared hero build in the data registered here (HB-U03).

A part is taken from the source the file names. When that source is not registered but another one
defines the same ID, that one is used and reported. Nothing is guessed: a part that is not found, or
found more than once in an equally good place, is left out and reported.
"""
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.localization import LocalizationService
from dd_viewer.backend.services.common.relations import RelationService
from dd_viewer.backend.services.common.viewer import ViewerService
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.build_library import BuildDraft
from dd_viewer.shared.models.build_share import MATCH_SCOPE, MissingPart, SharedBuild, SharedBuildMatch
from dd_viewer.shared.models.hero_build import BuildSelection
from dd_viewer.shared.models.identity import RevisionContext, SourceType


def _failure(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.IDENTITY, Severity.ERROR, key),))


def _pick(part, refs):
    """(ref, reason, from another source)."""
    same = [r for r in refs if r.source.value == part.source and r.source_mod_id == part.mod_id]
    copy = [r for r in refs if part.mod_id is not None and r.source_mod_id == part.mod_id]     # Steam and local copies of one mod
    base = [r for r in refs if r.source is SourceType.BASE_GAME]
    for group, elsewhere in ((same, False), (copy, False), (base, True), (refs, True)):
        if group:
            return (group[0], None, elsewhere) if len(group) == 1 else (None, "several", False)
    return None, "missing", False


class BuildShareService:
    def __init__(self, store):
        self._store = store
        self._viewer = ViewerService(IndexService(None, None, store), RelationService(store), LocalizationService(store))

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        build = query.filters.get("build")
        if query.scope != MATCH_SCOPE or not isinstance(build, SharedBuild):
            return _failure(ErrorCode.INVALID_INPUT, "session.unsupported")
        allowed, revision = tuple(allowed_sources), self._store.revision
        hero, reason, elsewhere = _pick(build.hero, self._refs(build.hero, allowed))
        if hero is None:
            return self._answer(SharedBuildMatch(build, None, (MissingPart(build.hero, reason),)), revision)
        shown = self._viewer.get_hero_build(hero, allowed_sources=allowed, expected_index_revision=revision,
            language=query.language, reference="english", cancelled=cancelled)
        if shown.status not in (ResultStatus.OK, ResultStatus.PARTIAL):
            return shown
        own = self._own_parts(shown.data)
        found, missing, other = {}, [], [build.hero] if elsewhere else []
        for part in build.parts:
            if part.slot == "modifier":
                ref, reason, elsewhere = _pick(part, self._refs(part, allowed))
            else:
                refs = own.get((part.kind, part.data_id, part.level), ())
                ref, elsewhere = (refs[0], False) if len(refs) == 1 else (None, False)
                reason = "several" if refs else "missing"
            if ref is None or ref in found.get(part.slot, ()):
                missing.append(MissingPart(part, reason or "several"))
                continue
            found.setdefault(part.slot, []).append(ref)
            if elsewhere:
                other.append(part)
        one = lambda slot: found[slot][0] if slot in found else None
        try:
            selection = BuildSelection(0, one("weapon"), one("armour"), one("skill"), tuple(found.get("extra_skill", ())),
                build.direct_mode, build.overrides, tuple(found.get("modifier", ())), build.resolve_level, one("mode"))
            draft = BuildDraft(build.name, hero, selection, revision)
        except ValueError:
            return _failure(ErrorCode.INVALID_INPUT, "alpha.build_share.error.broken")
        if cancelled():
            return Result(ResultStatus.CANCELLED)
        if self._store.revision != revision:
            return _failure(ErrorCode.STALE_REVISION, "alpha.catalog.revision_changed")
        return self._answer(SharedBuildMatch(build, draft, tuple(missing), tuple(other)), revision)

    @staticmethod
    def _answer(match, revision):
        return Result(ResultStatus.OK, match, revision=RevisionContext(index_revision=revision))

    def _refs(self, part, allowed):
        return [r for r in self._store.list_refs(data_type=part.kind) if r.data_id == part.data_id and r.source_id in allowed
            and not self._store.get(r).metadata["stale"]]

    @staticmethod
    def _own_parts(snapshot):
        """(kind, id, level) -> refs of this exact hero: weapons, armour, skill levels and modes."""
        out = {}
        for option in snapshot.equipment:
            out.setdefault((option.ref.entity_type, option.ref.data_id, option.name_suffix), []).append(option.ref)
        for skill in snapshot.skills:
            for level in skill.levels:
                if level.record_ref is not None:
                    out.setdefault((level.record_ref.entity_type, level.record_ref.data_id, level.level), []).append(level.record_ref)
        report = snapshot.mechanics
        if report is not None and report.mode_selection_supported:
            for option in report.mode_options:
                out.setdefault((option.ref.entity_type, option.ref.data_id, None), []).append(option.ref)
        return out
