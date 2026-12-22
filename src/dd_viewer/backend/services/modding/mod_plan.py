"""Mod plan (MOD-003/004, profiles), two read-only imports (Save mod order, game log), order export.

Plans live in app data only. A Save folder and a log file are opened once per request through
the read-only boundary and are never written. A plan leaves the app only as files in a new folder
(``mod_order_export``); applying it to the game is left to the game or the official mod manager.
"""
from collections import Counter, defaultdict
from dataclasses import replace
from pathlib import Path
import re

from dd_viewer.backend.save.dson import DsonError, load
from dd_viewer.backend.save.reader import read_profile
from dd_viewer.backend.services.modding import mod_order_export
from dd_viewer.backend.settings.mod_plan_storage import FileModPlanStorage, SessionModPlanStorage
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.mod_manager import (DEFAULT_PROFILE, LogLine, ModLogReport, ModProfile, PlanEntry,
                                                 SaveModOrder)

SAVE_FILE = "persist.game.json"
STEAM = "Steam"                                      # source value of a Workshop mod in a Save
MAX_SAVE_BYTES = 32 * 1024 * 1024
MAX_LOG_BYTES = 64 * 1024 * 1024
MAX_SAMPLES = 50
OTHER_LINES = 15

# Game log message -> rule. Messages observed in the user's logs of 2026-12-21/22 or listed in
# the engine's own strings (DD1_engine_validation_rules_v1, EV ids in the rule table).
LOG_PATTERNS = tuple((rule, re.compile(pattern)) for rule, pattern in (
    ("E01", r"JSON: Member not found: (.+)"),
    ("R01", r"TownEvent: Invalid quest type event guarantee with event id:(.+)"),
    ("E04", r"ActorCombatSkill: Multi target skill: (.+?) has an non target type effect:"),
    ("E06", r"ActorCombatSkill: Guard skill: (.+?) should not have self_target_valid set to true"),
    ("R04", r"Quirk: (.+? incompatible quirk .+?) does not have .+? as an incompatible quirk"),
    ("R03", r"Quirk: (.+?) has an incompatible quirk that does not exist"),
    ("E02", r"Effect:(.+?) is stress effect but not queued"),
    ("E03", r"Effect:(.+?) does not have on_hit or on_miss defined"),
    ("R02", r"Trinket Set: could not find 2 or more Trinkets for the (.+?) Set"),
    ("E07", r"Buff: Missing (?:stat with actor|stat|rule) description: (.+)"),
    ("R07", r"Trinket (\S+ has invalid buff \S+) because"),
    ("E05", r"Effect:(.+?) is steal effect needs \.target set to target"),
    ("R08", r"(NumberOfQuestsPerTownVisitTable|GetQuestGenerationDataTable\(\)).*should be 8"),
))


def _error(code, key):
    return Result(ResultStatus.ERROR, errors=(ErrorInfo(code, ErrorCategory.VALIDATION, Severity.ERROR, key),))


def create():
    """Plan service for the running app: app data when there is a folder, memory only otherwise."""
    from dd_viewer.modules import app_context
    root = app_context().app_root
    return ModPlanService(FileModPlanStorage(root) if root is not None else None, app_context().protected_roots)


class ModPlanService:
    def __init__(self, storage=None, protected=()):
        self._storage = storage if storage is not None else SessionModPlanStorage()
        self._protected = tuple(protected)

    @property
    def persistent(self):
        return bool(getattr(self._storage, "persistent", False))

    def plans(self):
        return self._storage.load()

    @property
    def current(self):
        return self.plans().current

    def _save(self, plans):
        if plans == self.plans():
            return Result(ResultStatus.OK, plans)
        try:
            self._storage.save(plans)
        except (OSError, TypeError, ValueError):
            return _error(ErrorCode.CONFLICT, "alpha.mods.plan_not_saved")
        return Result(ResultStatus.OK, plans)

    def _change(self, make, key="alpha.mods.profile_invalid"):
        try:
            return self._save(make(self.plans()))
        except (TypeError, ValueError, KeyError, IndexError):
            return _error(ErrorCode.INVALID_INPUT, key)

    def _put(self, profile):
        return self._change(lambda p: replace(p, profiles=tuple(profile if x.name == p.active else x for x in p.profiles)))

    def view(self, mods):
        """The current profile with newly registered mods added at the bottom (not saved yet)."""
        return self.current.merged(mods)

    # Each edit starts from the merged view so that the stored list equals what was on screen.
    def set_enabled(self, mods, ids, enabled):
        return self._put(self.view(mods).switched(ids, enabled))

    def move(self, mods, source_id, position):
        profile = self.view(mods)
        if profile.index(source_id) is None:
            return _error(ErrorCode.NOT_FOUND, "alpha.mods.not_in_profile")
        return self._put(profile.moved(source_id, position))

    def drop_missing(self, mods):
        """Forget entries whose mod is no longer registered."""
        known = {m.source_id for m in mods}
        profile = self.view(mods)
        return self._put(replace(profile, entries=tuple(e for e in profile.entries if e.source_id in known)))

    def select(self, name):
        return self._change(lambda p: replace(p, active=name))

    def create(self, name, mods=(), *, copy=False):
        name = name.strip() if isinstance(name, str) else name
        entries = self.view(mods).entries if copy else ()
        return self._change(lambda p: replace(p, profiles=(*p.profiles, ModProfile(name, entries)), active=name))

    def rename(self, name):
        name = name.strip() if isinstance(name, str) else name
        return self._change(lambda p: replace(p, active=name,
            profiles=tuple(replace(x, name=name) if x.name == p.active else x for x in p.profiles)))

    def delete(self):
        def make(plans):
            rest = tuple(x for x in plans.profiles if x.name != plans.active) or (ModProfile(DEFAULT_PROFILE),)
            return replace(plans, profiles=rest, active=rest[0].name)
        return self._change(make)

    # -- Save mod order (read only) --------------------------------------
    def read_save(self, folder, mods):
        """Mods recorded in one Save profile, first entry as the top of the list.

        Entry 0 is the top: the game read the quirk files of a ten-mod Save from entry 9 up to entry 0,
        and the definition read last wins. Steam and non-Steam Saves have the same layout."""
        try:
            item = read_profile(folder, (SAVE_FILE,), max_bytes=MAX_SAVE_BYTES)[0]
        except ValueError:
            return _error(ErrorCode.INVALID_INPUT, "alpha.mods.save_folder_invalid")
        if item.state != "read":
            return _error(ErrorCode.NOT_FOUND, "alpha.mods.save_file_missing")
        try:
            document = load(item.data)
        except DsonError:
            return _error(ErrorCode.PARSE_ERROR, "alpha.mods.save_unreadable")
        base = document.get("base_root")
        applied = base.get("applied_ugcs_1_0") if isinstance(base, dict) else None
        if not isinstance(applied, dict):
            return _error(ErrorCode.NOT_FOUND, "alpha.mods.save_no_mods")
        rows = [(int(k), v) for k, v in applied.items() if k.isdigit() and isinstance(v, dict)]
        matched, missing = [], []
        for _, row in sorted(rows, key=lambda r: r[0]):
            name, source = row.get("name"), row.get("source")
            if not isinstance(name, str) or not name:
                continue
            found = self._match(name, source, [m for m in mods if m.source_id not in matched])
            if found is None:
                missing.append(f"{name} (Steam)" if source == STEAM else name.strip())
            else:
                matched.append(found)
        return Result(ResultStatus.OK, SaveModOrder(tuple(matched), tuple(missing)))

    @staticmethod
    def _match(name, source, mods):
        """A Steam entry holds the Workshop id, every other entry the Title of project.xml as written."""
        key, steam = name.strip().casefold(), source == STEAM
        ranked = sorted(mods, key=lambda m: (m.source_type is SourceType.STEAM_MOD) != steam)
        for test in ((lambda m: m.folder, lambda m: m.published_id) if steam else (lambda m: m.title, lambda m: m.folder)):
            hits = [m.source_id for m in ranked if (test(m) or "").casefold() == key]
            if hits:
                return hits[0]
        return None

    def apply_order(self, mods, order):
        """Turn on exactly the given mods in this order; the others stay below, off."""
        by_id = {m.source_id: m for m in mods}
        top = tuple(PlanEntry(i, by_id[i].name[:256], True) for i in order.matched if i in by_id)
        listed = {e.source_id for e in top}
        rest = tuple(replace(e, enabled=False) for e in self.view(mods).entries if e.source_id not in listed)
        return self._put(replace(self.current, entries=top + rest))

    # -- order export ------------------------------------------------------
    def order_rows(self, mods):
        """What an export would hold: (rows, skipped). Reads nothing and writes nothing."""
        return mod_order_export.plan(self.view(mods).entries, mods)

    def export_order(self, mods, folder, *, name, guide, roots=()):
        """approved_write: run only after the user picked the folder. ``guide(export)`` → README text."""
        rows, skipped = self.order_rows(mods)
        result, reason = mod_order_export.write(folder, name, rows, skipped, guide=guide,
            protected=(*self._protected, *roots))
        if reason:
            return _error(ErrorCode.INVALID_INPUT, "alpha.mods.export_refused." + reason)
        return Result(ResultStatus.OK, result)

    # -- game log (read only) --------------------------------------------
    def read_log(self, path):
        path = Path(path)
        try:
            item = read_profile(path.parent, (path.name,), max_bytes=MAX_LOG_BYTES)[0]
        except ValueError:
            return _error(ErrorCode.INVALID_INPUT, "alpha.mods.log_unreadable")
        if item.state != "read":
            return _error(ErrorCode.NOT_FOUND, "alpha.mods.log_unreadable")
        problems, linked, counts, samples, other = 0, 0, Counter(), defaultdict(dict), Counter()
        for line in item.data.decode("utf-8", "replace").splitlines():
            if not re.search(r"ERROR|WARN", line):
                continue
            problems += 1
            for rule, pattern in LOG_PATTERNS:
                match = pattern.search(line)
                if match:
                    linked += 1
                    counts[rule] += 1
                    samples[rule].setdefault(match.group(1).strip())
                    break
            else:
                other[re.sub(r"\d+", "#", line.split(":", 2)[-1].strip())[:160]] += 1
        lines = [LogLine(rule, n, tuple(samples[rule])[:MAX_SAMPLES]) for rule, n in counts.most_common()]
        lines += [LogLine(None, n, (text,)) for text, n in other.most_common(OTHER_LINES)]
        return Result(ResultStatus.OK, ModLogReport(path.name, problems, linked, tuple(lines)))
