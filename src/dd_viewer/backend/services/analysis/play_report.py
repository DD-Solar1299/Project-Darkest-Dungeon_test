"""Play analysis and challenge reports from save folders (V3-PH-001~018 in part). Saves are only read.

A save is read when the user asks, never in the background and never copied. Two saves are compared
as two states: a difference says nothing about how it came about, and it is left out when the saves
name different game modes.
"""
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from dd_viewer.backend.save.reader import read_profile
from dd_viewer.backend.services.common.resume import MAX_SAVE_BYTES, ResumeService, _base, _dict, _text, decode_profile
from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic
from dd_viewer.shared.models.analysis_reports import MAX_ROWS, Change, Name, Report, ReportKind, ReportRow, ReportSection, Word
from dd_viewer.shared.models.catalog import search_address
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.play_report import MAX_SAVES, MAX_SETS, RULES, ChallengeRule, SaveMission, SaveState, hero_class, judge
from dd_viewer.shared.models.resume import SAVE_FILES

GAME_FILE = "persist.game.json"
FILES = (GAME_FILE, *SAVE_FILES)
FOLDER, SETS_FILE = "analysis", "challenges.json"
UNKNOWN = Word("save.unknown")


class SaveFolderError(ValueError):
    """The folder named in the message holds no readable save."""


def _section(name, columns, rows, bar=None):
    rows = tuple(rows)
    return ReportSection(name, columns, rows[:MAX_ROWS], len(rows), bar)


def _or_unknown(value):
    return UNKNOWN if value is None else value


class PlayReportService:
    def __init__(self, app_root=None):
        self._resume = ResumeService()
        self._root = _check_root(app_root) if app_root is not None else None
        self._sets = self._load_sets()

    # -- reading -------------------------------------------------------------
    def load(self, folder):
        try:
            documents, files = decode_profile(read_profile(folder, FILES, max_bytes=MAX_SAVE_BYTES))
        except ValueError as error:
            raise SaveFolderError(str(folder)) from error
        if not documents:
            raise SaveFolderError(str(folder))
        game = _base(documents[GAME_FILE]) if GAME_FILE in documents else {}
        log, roster = documents.get(SAVE_FILES[2]), documents.get(SAVE_FILES[0])
        weeks = self._resume._campaign(log)[0]
        applied = _dict(game.get("applied_ugcs_1_0"))
        mods = tuple(v["name"] for _, v in sorted(((int(k), _dict(v)) for k, v in applied.items() if k.isdigit()), key=lambda x: x[0])
            if _text(v.get("name")))
        missions = None if log is None else tuple(SaveMission(m.dungeon or (f"#{m.dungeon_hash}" if m.dungeon_hash is not None else None),
            m.difficulty, m.length, m.success, m.heroes) for m in self._resume._missions(log))
        return SaveState(Path(folder).name, _text(game.get("estatename")), _text(game.get("game_mode")), weeks,
            self._resume._heroes(roster), self._resume._resources(documents.get(SAVE_FILES[1])), missions,
            mods if GAME_FILE in documents else None, tuple(files))

    def make(self, kind, folders, rules=()):
        """Report over one to MAX_SAVES folders; the first one is the base of the comparison."""
        if not 1 <= len(folders) <= MAX_SAVES or len(set(folders)) != len(folders):
            raise ValueError("different save folders required")
        saves = self._distinct([self.load(f) for f in folders], folders)
        if kind is ReportKind.PLAY:
            sections = self._play(saves)
        elif kind is ReportKind.CHALLENGE and rules:
            sections = self._challenge(saves, rules)
        else:
            raise ValueError("a save report with rules required")
        return Report(kind, (*sections, self._files(saves)), tuple(s.label for s in saves), None,
            datetime.now(timezone.utc).isoformat(timespec="seconds"))

    @staticmethod
    def _distinct(saves, folders):
        """profile_0 of two places gets the folder above it in front."""
        from dataclasses import replace
        names = Counter(s.label for s in saves)
        out = []
        for i, (s, folder) in enumerate(zip(saves, folders), 1):
            label = s.label if names[s.label] == 1 else f"{Path(folder).parent.name}/{s.label}"
            if any(o.label == label for o in out):
                label += f" ({i})"
            out.append(replace(s, label=label))
        return out

    # -- play ----------------------------------------------------------------
    def _play(self, saves):
        modes = {s.game_mode for s in saves if s.game_mode is not None}
        compare = len(modes) < 2
        names = tuple(Name(s.label) for s in saves)

        def line(first, values):
            """A row of one value per save; whole numbers after the first also show the difference."""
            base, cells = values[0], [_or_unknown(values[0])]
            for v in values[1:]:
                cells.append(Change(v, v - base) if compare and type(v) is int and type(base) is int else _or_unknown(v))
            return ReportRow((first, *cells))
        overview = [line(Word("save." + key), [read(s) for s in saves]) for key, read in (
            ("estate", lambda s: s.estate), ("game_mode", lambda s: s.game_mode), ("weeks", lambda s: s.weeks),
            ("living", lambda s: None if s.living is None else len(s.living)), ("deaths", lambda s: s.deaths),
            ("expeditions", lambda s: None if s.missions is None else len(s.missions)),
            ("successes", lambda s: s.outcomes(True)), ("failures", lambda s: s.outcomes(False)),
            ("mods", lambda s: None if s.mods is None else len(s.mods)))]
        kinds = dict.fromkeys(k for s in saves for k, _ in s.resources or ())
        amounts = [Counter() for _ in saves]
        for count, s in zip(amounts, saves):
            for k, n in s.resources or ():
                count[k] += n
        resources = [line(k, [None if s.resources is None else count[k] for s, count in zip(saves, amounts)]) for k in kinds]
        places, missions, heroes, party = [], [], [], []
        for s in saves:
            by_place = {}
            for m in s.missions or ():
                held = by_place.setdefault(m.dungeon, [0, 0, 0, 0, 0])
                held[0] += 1
                held[1 if m.success else 3 if m.success is None else 2] += 1
                held[4] += sum(died for _, died in m.heroes)
            for place, n in sorted(by_place.items(), key=lambda x: (-x[1][0], str(x[0]))):
                places.append(ReportRow((s.label, _or_unknown(place), *n), self._dungeon(place)))
            for i, m in reversed(tuple(enumerate(s.missions or (), 1))):
                result = Word("save." + ("unknown" if m.success is None else "success" if m.success else "failure"))
                missions.append(ReportRow((s.label, i, _or_unknown(m.dungeon), _or_unknown(m.difficulty), _or_unknown(m.length), result,
                    ", ".join(n + (" †" if died else "") for n, died in m.heroes) or UNKNOWN), self._dungeon(m.dungeon)))
            for h in s.heroes or ():
                kind = hero_class(h)
                heroes.append(ReportRow((s.label, h.name or UNKNOWN, _or_unknown(kind), Word("hero_status." + h.status) if h.status else UNKNOWN,
                    _or_unknown(h.resolve_xp), UNKNOWN if h.stress is None else round(h.stress), UNKNOWN if h.quirks is None else len(h.quirks)),
                    Address("hero.list", (("q", kind),)).format() if kind and not kind.startswith("#") else None))
            went, died = Counter(), Counter()
            for m in s.missions or ():
                for name, dead in m.heroes:
                    went[name] += 1
                    died[name] += dead
            party += [ReportRow((s.label, name, n, died[name])) for name, n in went.most_common()]
        mods = [ReportRow((name, *(UNKNOWN if s.mods is None else Word("save.used" if name in s.mods else "save.not_used") for s in saves)))
            for name in dict.fromkeys(n for s in saves for n in s.mods or ())]
        return (_section("save_overview" if compare else "save_overview_modes", ("item", *names), overview),
            _section("save_places", ("save", "dungeon", "expeditions", "successes", "failures", "unclear", "deaths"), places, 2),
            _section("save_missions", ("save", "number", "dungeon", "difficulty", "length", "result", "party"), missions),
            _section("save_heroes", ("save", "name", "hero_class", "status", "resolve_xp", "stress", "quirks"), heroes),
            _section("save_party", ("save", "name", "expeditions", "deaths"), party, 2),
            _section("save_resources", ("resource", *names), resources),
            _section("save_mods", ("mod", *names), mods))

    @staticmethod
    def _dungeon(place):
        return search_address("dungeon", place) if place and not place.startswith("#") else None

    # -- challenge -------------------------------------------------------------
    @staticmethod
    def _challenge(saves, rules):
        rows, broken = [], []
        for s in saves:
            results = Counter()
            for rule in rules:
                verdict, found = judge(s, rule)
                results[verdict] += 1
                limit = ", ".join(rule.value) if isinstance(rule.value, tuple) else rule.value
                rows.append(ReportRow((s.label, Word("rule." + rule.rule_id), limit, "-" if found is None else found,
                    Word("verdict." + verdict), Word("scope." + RULES[rule.rule_id][1]))))
            broken.append(ReportRow((s.label, *(results[v] for v in ("met", "broken", "unknown")),
                0 if s.missions is None else len(s.missions), _or_unknown(s.weeks))))
        return (_section("challenge_rules", ("save", "rule", "limit", "found", "verdict", "scope"), rows),
            _section("challenge_total", ("save", "met", "broken", "unclear", "expeditions", "weeks"), broken))

    @staticmethod
    def _files(saves):
        return _section("save_files", ("save", "file", "read", "modified"), (ReportRow((s.label, f.name, Word("file_state." + f.state),
            f.modified.replace("T", " ")[:16] + " UTC" if f.modified else "-")) for s in saves for f in s.files))

    # -- rule sets kept in the app data folder -------------------------------------
    def _load_sets(self):
        if self._root is None:
            return {}
        try:
            data = read_json(self._root / FOLDER / SETS_FILE)
            if not isinstance(data, dict) or data.get("schema_version") != 1:
                return {}
            return {name: tuple(ChallengeRule(k, tuple(v) if isinstance(v, list) else v)
                    for k, v in sorted(rules.items(), key=lambda r: tuple(RULES).index(r[0])))
                for name, rules in data["sets"].items()}
        except (OSError, ValueError, TypeError, KeyError, AttributeError):
            return {}

    def rule_sets(self):
        return dict(self._sets)

    def keep_rules(self, name, rules):
        """Saves under ``name`` (replacing the same name), or deletes it when ``rules`` is empty. False: not written."""
        name = name.strip()
        if not name or len(name) > 80:
            return False
        sets = {k: v for k, v in self._sets.items() if k != name}
        if rules:
            sets[name] = tuple(rules)
        if len(sets) > MAX_SETS:
            return False
        if self._root is not None:
            try:
                folder = self._root / FOLDER
                write_json_atomic(folder, folder / SETS_FILE, {"schema_version": 1,
                    "sets": {n: {r.rule_id: r.value for r in rs} for n, rs in sets.items()}})
            except (OSError, ValueError, TypeError):
                return False
        self._sets = sets
        return True
