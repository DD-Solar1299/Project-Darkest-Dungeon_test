"""SCN-RESUME: read a Save profile folder once, on request, and summarize it. Read-only.

Only the three known file names are opened, through the read-only boundary (no links, identity
re-checked around the read, size-capped). Nothing is cached between reads and nothing is ever
written to the Save folder; user notes live in app data through the notes storage.

Field locations follow the public save editor's data model (robojumper/DarkestDungeonSaveEditor,
MIT): roster ``heroes.<id>.hero_file_data`` -> hero ``base_root``; estate ``wallet``; campaign log
``total_weeks``/``chapters``. Values that are not found keep ``None`` and show as unknown.
"""
from dataclasses import replace
from math import isfinite

from dd_viewer.backend.save.dson import DsonError, load, string_hash
from dd_viewer.backend.save.reader import read_profile
from dd_viewer.backend.settings.resume_notes_storage import SessionResumeNotesStorage
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.resume import (ResumeHero, ResumeMission, ResumeQuirk, ResumeSummary,
                                            SaveFileInfo, SAVE_FILES)

MAX_SAVE_BYTES = 32 * 1024 * 1024
# Real rosters store heroClass as text (mod classes included); a hashed value is resolved by exact
# match only and otherwise shown as unknown. Dungeon types in the campaign log are hashed.
BASE_HERO_CLASSES = ("crusader", "hellion", "highwayman", "plague_doctor", "vestal", "houndmaster", "jester",
                     "leper", "man_at_arms", "occultist", "grave_robber", "bounty_hunter", "abomination",
                     "antiquarian", "arbalest", "musketeer", "flagellant", "shieldbreaker")
BASE_DUNGEONS = ("crypts", "weald", "warrens", "cove", "darkestdungeon", "courtyard", "farmstead", "town")
HERO_STATUS = {0: "available", 1: "squad", 2: "staffed", 3: "dead", 4: "underway"}
MISSION_EVENT_RTTI = 2006063882  # campaign log mission entry (save editor CampaignLog model)


def _error(code, key, category=ErrorCategory.IDENTITY):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, category, Severity.ERROR, key),))


def _int(value):
    return value if type(value) is int else None


def _float(value):
    if type(value) is int:
        value = float(value)
    return value if type(value) is float and isfinite(value) else None


def _text(value):
    return value if isinstance(value, str) and value else None


def _dict(value):
    return value if isinstance(value, dict) else {}


def _base(document):
    return _dict(_dict(document).get("base_root"))


def _hash_lookup(names):
    return {string_hash(n): n for n in names}


def decode_profile(reads):
    """({file name: decoded document}, [SaveFileInfo]) of ``read_profile`` results."""
    documents, files = {}, []
    for item in reads:
        if item.state != "read":
            files.append(SaveFileInfo(item.name, item.state, reason=item.reason))
            continue
        try:
            documents[item.name] = load(item.data)
            files.append(SaveFileInfo(item.name, "read", item.modified))
        except DsonError as error:
            files.append(SaveFileInfo(item.name, "unreadable", item.modified, error.reason))
    return documents, files


class ResumeService:
    def __init__(self, notes_storage=None, *, hero_classes=BASE_HERO_CLASSES, dungeons=BASE_DUNGEONS):
        self._notes = notes_storage if notes_storage is not None else SessionResumeNotesStorage()
        self._classes = _hash_lookup(hero_classes)
        self._dungeons = _hash_lookup(dungeons)

    # -- notes (app data) --------------------------------------------
    @property
    def persistent(self):
        return bool(getattr(self._notes, "persistent", False))

    def notes(self):
        return Result(ResultStatus.OK, self._notes.load())

    def update_notes(self, **changes):
        prior = self._notes.load()
        try:
            updated = replace(prior, **changes)
        except (TypeError, ValueError):
            return _error(ErrorCode.INVALID_INPUT, "resume.notes_invalid")
        if updated == prior:
            return Result(ResultStatus.OK, prior)
        try:
            self._notes.save(updated)
        except (OSError, TypeError, ValueError):
            return _error(ErrorCode.CONFLICT, "resume.notes_not_saved")
        return Result(ResultStatus.OK, updated)

    # -- Save reading ------------------------------------------------
    def read(self, folder):
        """One manual read of a Save profile folder. Partial when some files are missing."""
        try:
            reads = read_profile(folder, SAVE_FILES, max_bytes=MAX_SAVE_BYTES)
        except ValueError:
            return _error(ErrorCode.INVALID_INPUT, "resume.folder_invalid")
        documents, files = decode_profile(reads)
        if not documents:
            return _error(ErrorCode.NOT_FOUND, "resume.no_save_files")
        summary = ResumeSummary(tuple(files), self._heroes(documents.get("persist.roster.json")),
                                self._resources(documents.get("persist.estate.json")),
                                *self._campaign(documents.get("persist.campaign_log.json")))
        warnings = tuple(ErrorInfo(ErrorCode.RESOURCE_MISSING if f.state == "missing" else ErrorCode.PARSE_ERROR,
                                   ErrorCategory.IDENTITY, Severity.WARNING, "resume.file_" + f.state,
                                   safe_context={"file": f.name}) for f in files if f.state != "read")
        return Result(ResultStatus.PARTIAL if warnings else ResultStatus.OK, summary, warnings=warnings)

    def _heroes(self, document):
        if document is None:
            return None
        base = _base(document)
        party = _dict(base.get("last_party")).get("last_party_guids")
        party = set(party) if isinstance(party, list) else set()
        heroes = []
        for key, entry in _dict(base.get("heroes")).items():
            if not key.lstrip("-").isdigit():
                continue
            hero_file = _dict(_dict(entry).get("hero_file_data"))
            hero = _base(_dict(hero_file.get("raw_data")) or hero_file)
            actor = _dict(hero.get("actor"))
            class_hash = _int(hero.get("heroClass"))
            quirks = hero.get("quirks")
            heroes.append(ResumeHero(
                int(key), _text(actor.get("name")),
                self._classes.get(class_hash) if class_hash is not None else _text(hero.get("heroClass")),
                class_hash, HERO_STATUS.get(_int(hero.get("roster.status"))),
                _float(actor.get("current_hp")), _float(hero.get("m_Stress")), _int(hero.get("resolveXp")),
                tuple(ResumeQuirk(q, v.get("is_locked") if isinstance(v.get("is_locked"), bool) else None)
                      for q, v in quirks.items() if isinstance(v, dict)) if isinstance(quirks, dict) else None,
                int(key) in party))
        return tuple(sorted(heroes, key=lambda h: (not h.in_last_party, h.roster_id)))

    def _resources(self, document):
        if document is None:
            return None
        base = _base(document)
        out = []
        for entry in _dict(base.get("wallet")).values():
            entry = _dict(entry)
            if _text(entry.get("type")) and _int(entry.get("amount")) is not None:
                out.append((entry["type"], entry["amount"]))
        for entry in _dict(_dict(base.get("estate_items")).get("items")).values():
            entry = _dict(entry)
            if _text(entry.get("id")) and _int(entry.get("amount")) is not None:
                out.append((entry["id"], entry["amount"]))
        return tuple(out)

    def _campaign(self, document):
        if document is None:
            return None, None
        base = _base(document)
        missions = self._missions(document)
        return _int(base.get("total_weeks")), missions[-1] if missions else None

    def _missions(self, document):
        """Every finished expedition the log still holds, in the log's order."""
        return [self._mission(event) for chapter in _dict(_base(document).get("chapters")).values()
            for event in map(_dict, _dict(chapter).values())
            if event.get("rtti") == MISSION_EVENT_RTTI and event.get("start") is not True]

    def _mission(self, last):
        dungeon_hash = _int(last.get("dungeon_type"))
        heroes = tuple((h.get("name"), h.get("died") is True) for h in map(_dict, _dict(last.get("heroes")).values())
                       if _text(h.get("name")))
        success = last.get("success")
        return ResumeMission(
            self._dungeons.get(dungeon_hash) if dungeon_hash is not None else _text(last.get("dungeon_type")),
            dungeon_hash, _int(last.get("difficulty")), _int(last.get("length")),
            success if isinstance(success, bool) else None, heroes)
