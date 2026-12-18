"""I06 internal exact-key evidence audit, not a game binding or display override.

The existing display resolver preserves dialogue occurrences and fallback.
This adapter instead inspects a single candidate name key for each requested
language independently. No LOC2 decoding, translation writes or key guessing.
"""
from dataclasses import dataclass

from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.localization import LocalizationEntry


@dataclass(frozen=True, slots=True)
class LanguageKeyObservation:
    language: str
    status: str
    occurrence_count: int | None
    empty_count: int | None
    file_count: int | None
    language_observed: bool | None
    entries: tuple[LocalizationEntry, ...] = ()
    truncated: bool = False


@dataclass(frozen=True, slots=True)
class RecordKeyAudit:
    origin: RecordRef
    index_revision: int
    key: str | None
    association: str
    coverage_complete: bool
    languages: tuple[LanguageKeyObservation, ...]


def requested_languages(languages):
    if not isinstance(languages, (tuple, list)) or not 1 <= len(languages) <= 16:
        raise ValueError("one to sixteen explicit language IDs required")
    if any(not isinstance(v, str) or not v.strip() or len(v) > 64 for v in languages):
        raise ValueError("invalid language ID")
    folded = tuple(v.casefold() for v in languages)
    if len(set(folded)) != len(folded):
        raise ValueError("duplicate language ID")
    return folded


def observed_status(*, count, files, empty, complete, language_observed):
    if files > 1:
        return "AMBIGUOUS_FILES"
    if count > 1:
        return "MULTIPLE_OCCURRENCES"
    if not complete:
        return "UNKNOWN"
    if not count:
        return "MISSING_KEY" if language_observed else "LANGUAGE_NOT_OBSERVED"
    return "EMPTY" if empty else "UNIQUE"


def key_candidate(record, *, hero=None, explicit_key=None):
    """Only two existing evidenced patterns; caller key remains unverified.

    A selected explicit key is not proof that a definition references that key.
    No concatenation rule is invented for other record kinds.
    """
    if explicit_key is not None:
        if not isinstance(explicit_key, str) or not explicit_key.strip() or len(explicit_key) > 1024:
            raise ValueError("invalid explicit key")
        if hero is not None:
            raise ValueError("choose explicit key or contextual pattern")
        return explicit_key, "CALLER_KEY_CANDIDATE"
    if record.ref.entity_type == "hero_class" and record.parsed_data.get("class_identity") == "DOCUMENTED_PATH_WITH_INDEX":
        key = record.parsed_data.get("localization_key_candidate")
        if isinstance(key, str) and key == "hero_class_name_" + record.ref.data_id:
            return key, "HERO_NAME_PATTERN_CANDIDATE"
    if (record.ref.entity_type == "combat_skill" and hero is not None
            and hero.ref.entity_type == "hero_class"
            and hero.parsed_data.get("class_identity") == "DOCUMENTED_PATH_WITH_INDEX"
            and hero.ref.source_id == record.ref.source_id
            and len(hero.related_files) == 1 and hero.related_files == record.related_files):
        return "combat_skill_name_" + hero.ref.data_id + "_" + record.ref.data_id, "COMBAT_SKILL_PATTERN_CANDIDATE"
    return None, "UNSUPPORTED_PATTERN"
