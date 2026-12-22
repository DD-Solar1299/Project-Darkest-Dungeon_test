"""Combat simulation service (SDD-V3-CS-001, P0 scope: CS-001~009, 016, 017 single action, 019, 021).

Works on a virtual party given in the query; nothing is stored and no source is changed.
A number that depends on an unconfirmed game rule is returned as a range over the candidate
readings (recorded rules CF-01.. in system_table), and every step names the rule it rests on.

``read(query, ...)`` dispatches on Query.scope:
  analysis_combat.roster   heroes, monsters and modifiers to choose from
  analysis_combat.action   filters heroes, monsters, actor, skill, [target], [environment], [seed]
     unit = {type: "hero_class"|"monster"|"dummy", id, [source], [hp], [weapon], [armour], [skill_level], [items: ((type, id), ...)]}
     actor = (side, index); target = index on the skill's target side; environment = torch, place, first_round
"""
import random
import re
from dataclasses import dataclass, field
from math import ceil as _ceil, floor as _floor
from dd_viewer.backend.services.analysis.relation_explorer import RelationExplorerService, _Cancelled, _failure, _place, graph_for
from dd_viewer.backend.services.analysis.system_explorer import _buff_condition, _effect_conditions, _state, _Systems
from dd_viewer.backend.services.analysis.system_table import EFFECT_SYSTEMS
from dd_viewer.backend.services.common.catalog import _pairs, _text
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.analysis_combat import (DUMMY, MAX_ITEMS, MODIFIER_TYPES, RANKS, RESISTS, SCOPE_ACTION, SCOPE_ROSTER, SIDES, STATS,
    ActionStatus, CombatAction, CombatRoster, CombatUnit, EffectForecast, Estimate, NoteKind, Roll, SkillOption, StatLine, Step,
    TargetForecast, TargetKind, UnitNote, UnitOption)
from dd_viewer.shared.models.analysis_systems import CheckState, Verdict
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "analysis_combat.roster": {"access": "read", "summary": "Heroes, monsters and modifiers for a virtual fight"},
    "analysis_combat.action": {"access": "read", "summary": "Forecast (and optionally roll) one skill use in a virtual fight"},
}
ALWAYS_HIT = 0.95                    # shared/rules.json cutoffAlwaysHit
CRIT_DAMAGE = 1.5                    # shared/rules.json crit multiplier tables
EFFECT_CRIT = 0.2                    # shared/rules.json effect_crit_roll_mod -0.2
# shared/rules.json darkness.range_table: (upper bound, hero dodge, hero crit, monster attack, monster damage, monster crit) in percent.
TORCH_TABLE = ((0, 0, 3, 12.5, 25, 5), (25, 0, 2, 10, 15, 3), (50, 0, 1, 5, 10, 2), (75, 2.5, 0, 0, 0, 1), (100, 4, 0, 0, 0, 0))
# Effect field -> resistance subtracted from its chance; None = applied without one.
EFFECT_RESIST = {"stun": "stun", "dotBleed": "bleed", "dotPoison": "poison", "push": "move", "pull": "move", "shuffletarget": "move",
    "disease": "disease"}
HERO_RESIST = {"Stun": "stun", "Bleed": "bleed", "Blight": "poison", "Move": "move", "Debuff": "debuff", "Disease": "disease"}
RESIST_FIELDS = {"stun": "stun_resist", "bleed": "bleed_resist", "poison": "poison_resist", "move": "move_resist", "debuff": "debuff_resist"}
SKILL_LIMITS = ("per_battle_limit", "per_turn_limit", "valid_modes", "requires_burning", "required_performer_hp_range", "extra_targets_count")
EXTRA_STATS = ("damage_received_percent", "crit_received_chance", "hp_heal_percent", "hp_heal_received_percent",
    *(f"{r}_chance" for r in RESISTS))
UNIT_KEYS = {"type", "id", "source", "hp", "weapon", "armour", "skill_level", "items"}


def _amount(text):
    """'85%' -> 0.85, '0.25' -> 0.25; None when it is not one number."""
    match = re.fullmatch(r"\s*([+-]?\d+(?:\.\d+)?)(%?)\s*", text or "")
    return None if match is None else float(match[1]) / (100 if match[2] else 1)


def _pair(text):
    values = tuple(_amount(v) for v in (text or "").split())
    return values if len(values) == 2 and None not in values and values[0] <= values[1] else None


def _ranks(text):
    """Written launch/target value -> (ranks, prefixes); None when the spelling is unknown."""
    match = re.fullmatch(r"([@~?]*)([1-4]{1,4})", text)
    if match is None or len(set(match[2])) != len(match[2]) or len(set(match[1])) != len(match[1]):
        return None
    return tuple(sorted(map(int, match[2]))), match[1]


def floor(value):
    """floor/ceil that ignore binary noise: 10 × 1.1 is 11, not 11.000000000000002."""
    return _floor(value + 1e-9)


def ceil(value):
    return _ceil(value - 1e-9)


def _clamp(value, low=0.0, high=1.0):
    return max(low, min(high, value))


@dataclass(slots=True)
class _Skill:
    skill_id: str
    levels: list                    # [{field: (values, ...)}, ...] in level order


@dataclass(slots=True)
class _Unit:
    side: str
    index: int
    key: tuple | None
    name: str
    size: int = 1
    ranks: tuple = ()
    base: dict = field(default_factory=dict)
    values: dict = field(default_factory=dict)      # name -> (low, high, point)
    sources: dict = field(default_factory=dict)
    skills: dict = field(default_factory=dict)
    skill_level: int = 0
    notes: list = field(default_factory=list)
    hp: float | None = None
    prefer: object = None           # source whose definitions are used first (source comparison)

    @property
    def source(self):
        return self.prefer or (self.key[0] if self.key else None)

    @property
    def down(self):
        return self.hp is not None and self.hp <= 0


def _stack(base, adds, multiplies):
    """(low, high, point). One multiplier is confirmed (CF-04); several may add up or chain."""
    start = base + sum(adds)
    summed = start * (1 + sum(multiplies))
    chained = start
    for m in multiplies:
        chained *= 1 + m
    return min(summed, chained), max(summed, chained), summed


def _mean(ends):
    """Average roll between two ends, as (rounded down, rounded up); ends = ((low, high) of the least, of the most)."""
    return (floor(ends[0][0]) + floor(ends[1][0])) / 2, (ceil(ends[0][1]) + ceil(ends[1][1])) / 2


class _Index:
    """Heroes and monsters of one graph with their skills."""

    def __init__(self, store, graph, cancelled):
        self.graph = graph
        self.systems = _Systems(graph, cancelled)
        self.heroes, self.monsters = {}, {}
        files, parts, count = {}, [], 0
        for key, refs in graph.nodes.items():
            if key[1] not in ("hero_class", "monster", "combat_skill", "weapon", "armour"):
                continue
            for ref in refs:
                count += 1
                if count % 256 == 0 and cancelled():
                    raise _Cancelled
                snapshot = store.get(ref)
                if snapshot is None:
                    continue
                path = snapshot.related_files[0].path if snapshot.related_files else ""
                if key[1] == "monster":
                    self.monsters.setdefault(key, []).append(snapshot.parsed_data)
                elif key[1] == "hero_class":
                    entry = {"parsed": snapshot.parsed_data, "weapon": [], "armour": [], "skills": {}}
                    self.heroes.setdefault(key, []).append(entry)
                    files[(key[0], path)] = entry
                else:
                    place = _place(path, snapshot.evidence[0].span if snapshot.evidence else "")
                    parts.append((place, key, path, dict(snapshot.parsed_data.get("fields") or ())))
        parts.sort(key=lambda p: p[0])              # skills in the order the hero file lists them
        for _, key, path, fields in parts:
            hero = files.get((key[0], path))        # a skill belongs to the hero whose file defines it
            if hero is None:
                continue
            if key[1] == "combat_skill":
                hero["skills"].setdefault(key[2], _Skill(key[2], [])).levels.append(fields)
            else:
                step = re.search(r"_(\d+)$", key[2])
                if step:
                    hero[key[1]].append((int(step[1]), fields))
        for entries in self.heroes.values():
            for hero in entries:
                hero["weapon"].sort(key=lambda s: s[0])
                hero["armour"].sort(key=lambda s: s[0])
                for skill in hero["skills"].values():
                    skill.levels.sort(key=lambda f: int(f["level"][0]) if f.get("level") and f["level"][0].isdigit() else 0)

    @staticmethod
    def monster_skills(parsed):
        out = {}
        for name, fields in parsed.get("nodes") or ():
            values = dict(fields)
            if name == "skill" and len(values.get("id", ())) == 1:
                out.setdefault(values["id"][0], _Skill(values["id"][0], [values]))
        return out


def index_for(store, graph, cancelled):
    """One index per graph, shared by the combat and balance screens and freed with the graph."""
    held = getattr(graph, "combat_index", None)
    if held is None:
        held = graph.combat_index = _Index(store, graph, cancelled)
    return held


class CombatSimulationService:
    def __init__(self, store):
        self._store = store
        self._relations = RelationExplorerService(store)

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        handler = {SCOPE_ROSTER: self._roster, SCOPE_ACTION: self._action}.get(getattr(query, "scope", None))
        if handler is None:
            return _failure(ErrorCode.UNSUPPORTED, "alpha.analysis_combat.error.scope")
        allowed = tuple(dict.fromkeys(allowed_sources))
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in set(query.source_filter))
        try:
            graph = graph_for(self._store, allowed, cancelled)
            result = handler(index_for(self._store, graph, cancelled), query, allowed)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except LookupError as exc:
            return _failure(ErrorCode.NOT_FOUND, "alpha.analysis_combat.error." + str(exc.args[0]))
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis_combat.error.query")
        if self._store.revision != graph.revision:
            return _failure(ErrorCode.STALE_REVISION, "alpha.analysis_combat.error.changed")
        return result

    def _limits(self, graph):
        return dict(incomplete_sources=self._relations._incomplete(graph), base_missing=not graph.has_base, index_revision=graph.revision)

    # -- roster ----------------------------------------------------------
    def _roster(self, index, query, allowed):
        graph = index.graph
        items = [k for k in graph.nodes if k[1] in MODIFIER_TYPES]
        names = self._relations._names([*index.heroes, *index.monsters, *items], query.language, allowed)
        order = lambda k: (names.get(k, k[2]).casefold(), k[1], k[2], str(k[0]))

        def skills(table):
            return tuple(SkillOption(s.skill_id, len(s.levels)) for s in table.values())

        heroes = tuple(UnitOption(self._relations._node(graph, k, names), 1, len(index.heroes[k][0]["weapon"]), len(index.heroes[k][0]["armour"]),
            skills(index.heroes[k][0]["skills"])) for k in sorted(index.heroes, key=order))
        monsters = tuple(UnitOption(self._relations._node(graph, k, names), self._size(index.monsters[k][0]), 0, 0,
            skills(index.monster_skills(index.monsters[k][0]))) for k in sorted(index.monsters, key=order))
        return Result(ResultStatus.OK, CombatRoster(heroes, monsters, tuple(self._relations._node(graph, k, names) for k in sorted(items, key=order)),
            **self._limits(graph)), verification=Verification.UNVERIFIED)

    @staticmethod
    def _size(parsed):
        size = parsed.get("size")
        return int(size) if isinstance(size, str) and re.fullmatch(r"[1-4]", size) else 1

    # -- virtual units (CS-002, 003, 005, 009) ----------------------------
    @staticmethod
    def _find(graph, entity_type, data_id, source):
        """Key of the one definition to use: the unit's own source first, then the original game."""
        keys = graph.by_name.get((entity_type, data_id), ())
        own = [k for k in keys if k[0] == source]
        base = [k for k in keys if graph.nodes[k][0].source is SourceType.BASE_GAME]
        chosen = own or base or keys
        return chosen[0] if len(chosen) == 1 and len(graph.nodes[chosen[0]]) == 1 else None

    def _unit(self, index, side, number, spec, names):
        spec = dict(spec)
        if set(spec) - UNIT_KEYS:
            raise ValueError("unit field")
        kind, data_id = spec.get("type"), spec.get("id")
        if (side == "heroes") != (kind == "hero_class") or kind not in ("hero_class", "monster", "dummy"):
            raise ValueError("unit type")
        steps = {}
        for name in ("weapon", "armour", "skill_level"):
            steps[name] = spec.get(name, 0)
            if type(steps[name]) is not int or not 0 <= steps[name] <= 20:
                raise ValueError("unit level")
        if kind == "dummy":
            unit = _Unit(side, number, None, DUMMY)
            unit.base = {"max_hp": 100.0, **{s: 0.0 for s in STATS[1:]}, **{"resist." + r: 0.0 for r in RESISTS}}
        else:
            keys = [k for k in index.graph.by_name.get((kind, data_id), ()) if spec.get("source") in (None, str(k[0]))]
            table = index.heroes if kind == "hero_class" else index.monsters
            keys = sorted((k for k in keys if k in table), key=lambda k: (index.graph.nodes[k][0].source is not SourceType.BASE_GAME, str(k[0])))
            if not keys:
                raise LookupError("unit_missing")
            unit = _Unit(side, number, keys[0], names.get(keys[0], data_id))
            if len(table[keys[0]]) > 1:
                unit.notes.append(UnitNote(NoteKind.MISSING, data_id))
            (self._hero_base if kind == "hero_class" else self._monster_base)(unit, table[keys[0]][0], steps)
        unit.skill_level = steps["skill_level"]
        hp = spec.get("hp")
        if hp is not None and (type(hp) not in (int, float) or not 0 <= hp <= 100000):
            raise ValueError("unit hp")
        unit.hp = hp
        items = tuple(spec.get("items") or ())
        if len(items) > MAX_ITEMS or any(len(i) != 2 or i[0] not in MODIFIER_TYPES for i in items):
            raise ValueError("unit items")
        return unit, items

    @staticmethod
    def _hero_base(unit, hero, steps):
        chosen = {}
        for part in ("weapon", "armour"):
            chosen[part] = dict(hero[part]).get(steps[part], {}) if hero[part] else {}
            if not chosen[part]:
                unit.notes.append(UnitNote(NoteKind.MISSING, f"{part} {steps[part]}"))
        read = lambda part, name: _amount(" ".join(chosen[part].get(name, ())))
        damage = _pair(" ".join(chosen["weapon"].get("dmg", ()))) or (None, None)
        speed = [read("weapon", "spd"), read("armour", "spd")]
        unit.base = {"max_hp": read("armour", "hp"), "attack_rating": read("weapon", "atk"), "crit_chance": read("weapon", "crit"),
            "defense_rating": read("armour", "def"), "protection_rating": read("armour", "prot"),
            "speed_rating": None if None in speed else sum(speed), "damage_low": damage[0], "damage_high": damage[1]}
        rows = {label: (values, status) for label, _, values, _, status in hero["parsed"].get("stat_fields") or ()}
        for label, name in HERO_RESIST.items():
            values, status = rows.get(label, ((), "MISSING"))
            unit.base["resist." + name] = _amount(values[0]) if status == "RAW_OBSERVED" else None
        unit.skills = hero["skills"]

    def _monster_base(self, unit, parsed, steps):
        stats = parsed.get("stats") or {}
        read = lambda name: _amount(stats.get(name))
        unit.size = self._size(parsed)
        unit.base = {"max_hp": read("hp"), "attack_rating": 0.0, "crit_chance": 0.0, "defense_rating": read("def"),
            "protection_rating": read("prot"), "speed_rating": read("spd"), "damage_low": 0.0, "damage_high": 0.0,
            **{"resist." + r: read(RESIST_FIELDS[r]) if r in RESIST_FIELDS else None for r in RESISTS}}
        unit.skills = _Index.monster_skills(parsed)

    def _apply(self, index, unit, items, environment, attack):
        """Current values from written modifiers. Only a modifier whose condition is met is applied."""
        adds, multiplies = {}, {}

        def change(name, amount, source, multiply=False):
            (multiplies if multiply else adds).setdefault(name, []).append(amount)
            unit.sources.setdefault(name, []).append(source)

        state = dict(environment)
        if attack in ("melee", "ranged"):
            state["attack"] = attack
        full = unit.base.get("max_hp")
        if full:
            state["hp"] = 100 if unit.hp is None else _clamp(unit.hp / full * 100, 0, 100)
        graph, source = index.graph, unit.source
        for kind, data_id in items:
            if kind == "buff":
                buffs = ((data_id, source),)
            else:
                key = self._find(graph, kind, data_id, source)
                snapshot = self._store.get(graph.nodes[key][0]) if key else None
                if snapshot is None:
                    unit.notes.append(UnitNote(NoteKind.MISSING, data_id))
                    continue
                buffs = tuple((b, unit.prefer or key[0]) for b in snapshot.parsed_data.get("buff_ids") or ())
            for buff_id, origin in buffs:
                key = self._find(graph, "buff", buff_id, origin)
                label = buff_id if kind == "buff" else f"{data_id}: {buff_id}"
                if key is None:
                    unit.notes.append(UnitNote(NoteKind.MISSING, label))
                    continue
                definition = index.systems.by_key[key][0]
                buff = _pairs(graph.definitions[definition.ref].parsed_data.get("buff"))
                check = _buff_condition(definition, buff, state)
                if check.verdict is not Verdict.TRUE:
                    unit.notes.append(UnitNote(NoteKind.NOT_MET if check.verdict is Verdict.FALSE else NoteKind.NOT_JUDGED, label, check))
                    continue
                stat, sub, amount = buff.get("stat_type"), buff.get("stat_sub_type"), buff.get("amount")
                text = f"{label} ({_text(stat)} {_text(sub)} {_text(amount)})".replace("  ", " ")
                if type(amount) not in (int, float):
                    unit.notes.append(UnitNote(NoteKind.UNSUPPORTED, text))
                elif stat in ("combat_stat_add", "combat_stat_multiply") and sub in STATS:
                    change(sub, amount, text, stat.endswith("multiply"))
                elif stat == "resistance" and sub in RESISTS:
                    change("resist." + sub, amount, text)
                elif stat in EXTRA_STATS:
                    change(stat, amount, text)
                else:
                    unit.notes.append(UnitNote(NoteKind.UNSUPPORTED, text))
        torch = environment.get("torch")
        if torch is not None and unit.key is not None:
            row = next(r for r in TORCH_TABLE if torch <= r[0])
            values = (("defense_rating", row[1]), ("crit_chance", row[2])) if unit.side == "heroes" else (("attack_rating", row[3]), ("crit_chance", row[5]))
            for name, percent in values:
                if percent:
                    change(name, percent / 100, f"torch {torch:g} ({percent:+g}%)")
            if unit.side == "monsters" and row[4]:
                for name in ("damage_low", "damage_high"):
                    change(name, row[4] / 100, f"torch {torch:g} ({row[4]:+g}%)", True)
        # Kept apart: these multiply together with the skill's own damage value.
        unit.values["_damage_multiplies"] = {n: tuple(multiplies.get(n, ())) for n in ("damage_low", "damage_high")}
        unit.values["_damage_adds"] = {n: sum(adds.get(n, ())) for n in ("damage_low", "damage_high")}
        for name, base in unit.base.items():
            unit.values[name] = None if base is None else _stack(base, adds.get(name, ()), multiplies.get(name, ()))
        for name in EXTRA_STATS:
            unit.values[name] = sum(adds.get(name, ()))
        if unit.hp is None and unit.values["max_hp"] is not None:
            unit.hp = unit.values["max_hp"][2]

    # -- one action (CS-004, 006~008, 016, 017, 019) ----------------------
    def _action(self, index, query, allowed):
        f = query.filters
        environment = _state(f.get("environment"))
        if set(environment) - {"torch", "place", "first_round"}:
            raise ValueError("environment")
        seed = f.get("seed")
        if seed is not None and (type(seed) is not int or not 0 <= seed < 2 ** 31):
            raise ValueError("seed")
        parties = {side: tuple(f.get(side) or ()) for side in SIDES}
        side, number = f.get("actor")
        if side not in SIDES or type(number) is not int or not 0 <= number < len(parties[side]):
            raise ValueError("actor")
        wanted = {(s.get("type"), s.get("id")) for party in parties.values() for s in party}
        names = self._relations._names([k for w in wanted for k in index.graph.by_name.get(w, ())], query.language, allowed)
        units, items = [], []
        for name, party in parties.items():
            rank = 1
            for i, spec in enumerate(party):
                unit, own = self._unit(index, name, i, spec, names)
                unit.ranks = tuple(range(rank, rank + unit.size))
                rank += unit.size
                units.append(unit)
                items.append(own)
            if rank - 1 > RANKS:
                raise ValueError("party size")
        actor = next(i for i, u in enumerate(units) if (u.side, u.index) == (side, number))
        user = units[actor]
        skill = user.skills.get(f.get("skill"))
        if skill is None:
            raise LookupError("skill_missing")
        if user.skill_level >= len(skill.levels):
            raise LookupError("level_missing")
        fields = skill.levels[user.skill_level]
        attack = " ".join(fields.get("type", ()))
        for i, unit in enumerate(units):
            self._apply(index, unit, items[i], environment, attack if i == actor else None)

        launch = _ranks(" ".join(fields.get("launch", ())))
        written = "".join(fields.get("target", ()))
        aim = _ranks(written) if written else ((), "")
        kind = (TargetKind.UNKNOWN if aim is None else TargetKind.SELF if not written else TargetKind.MULTIPLE if "~" in aim[1]
            else TargetKind.RANDOM if "?" in aim[1] else TargetKind.SINGLE)
        ally = kind is TargetKind.SELF or (aim is not None and "@" in aim[1])
        target_side = side if ally else SIDES[side == "heroes"]
        valid = ()
        if kind is TargetKind.SELF:
            valid = (actor,)
        elif aim is not None:
            valid = tuple(i for i, u in enumerate(units) if u.side == target_side and not u.down and set(u.ranks) & set(aim[0])
                and not (i == actor and " ".join(fields.get("self_target_valid", ())).casefold() == "false"))
        chosen = f.get("target")
        if chosen is not None and type(chosen) is not int:
            raise ValueError("target")
        picked = next((i for i, u in enumerate(units) if (u.side, u.index) == (target_side, chosen)), None)
        if launch is None or aim is None:
            status = ActionStatus.UNKNOWN
        elif user.down:
            status = ActionStatus.DOWN
        elif not set(user.ranks) & set(launch[0]):
            status = ActionStatus.WRONG_RANK
        elif not valid:
            status = ActionStatus.NO_TARGET
        elif kind is TargetKind.SINGLE and chosen is not None and picked not in valid:
            status = ActionStatus.BAD_TARGET
        else:
            status = ActionStatus.READY
        notes = [UnitNote(NoteKind.LIMIT, f"{k} {' '.join(fields[k])}") for k in SKILL_LIMITS if k in fields]
        steps, rolls, forecasts, others, rules = [], [], (), (), []
        if status is ActionStatus.READY:
            hit = (picked if picked in valid else valid[0],) if kind is TargetKind.SINGLE else valid
            maths = _Maths(self, index, user, fields, ally, steps)
            results = [maths.forecast(units[i]) for i in hit]
            forecasts = tuple(r[0] for r in results)
            others = maths.other_effects()
            rules = list(dict.fromkeys(s.rule for s in steps if s.rule))
            if seed is not None:
                rng = random.Random(seed)
                rolled = [rng.choice(range(len(results)))] if kind is TargetKind.RANDOM else range(len(results))
                for i in rolled:
                    rolls.extend(_roll(rng, *results[i]))
        view = tuple(self._view(index, u) for u in units)
        return Result(ResultStatus.OK, CombatAction(status, view, actor, skill.skill_id, launch[0] if launch else (), aim[0] if aim else (), kind,
            target_side, valid, forecasts, others, tuple(notes), tuple(steps), seed, tuple(rolls), tuple(rules), CheckState.PASS,
            CheckState.PARTIAL if forecasts else CheckState.NOT_RUN, CheckState.NOT_RUN, **self._limits(index.graph)),
            verification=Verification.UNVERIFIED)

    def _view(self, index, unit):
        lines = tuple(StatLine(n, unit.base.get(n), None if unit.values.get(n) is None else Estimate(*unit.values[n]),
            tuple(unit.sources.get(n, ()))) for n in (*STATS, *("resist." + r for r in RESISTS)))
        label = self._relations._label(index.graph.nodes[unit.key][0]) if unit.key else ""
        return CombatUnit(unit.side, unit.index, unit.key[2] if unit.key else DUMMY, unit.name, label, unit.ranks, unit.hp, lines, tuple(unit.notes))


class _Maths:
    """Forecast of one skill level used by one unit."""

    def __init__(self, service, index, user, fields, ally, steps):
        self.service, self.index, self.user, self.fields, self.ally, self.steps = service, index, user, fields, ally, steps
        self.attack = _amount(" ".join(fields.get("atk", ()))) if "atk" in fields and not ally else None
        self.effects = []
        source = user.source
        for effect_id in fields.get("effect", ()):
            if effect_id.strip():
                key = service._find(index.graph, "effect", effect_id, source)
                self.effects.append((effect_id, index.systems.by_key[key][0] if key else None))

    def step(self, key, text, rule=None):
        item = Step(key, text, rule)
        if item not in self.steps:
            self.steps.append(item)

    def forecast(self, target):
        """(TargetForecast, private numbers for a dice run)"""
        user, dice = self.user, {}
        hit = crit = damage = crit_damage = heal = after = None
        if self.attack is not None:
            hit = self._hit(target)
            crit = self._crit(target)
            ranges = self._damage(target)
            if ranges is not None:
                (low, high, dice["damage"], dice["damage_mean"], dice["crit_mean"]) = ranges
                damage = Estimate(floor(low), ceil(high), sum(dice["damage"]) / 2)
                dice["crit_damage"] = tuple(round(v * CRIT_DAMAGE) for v in dice["damage"])
                crit_damage = Estimate(floor(low * CRIT_DAMAGE), ceil(high * CRIT_DAMAGE), sum(dice["crit_damage"]) / 2)
                self.step("crit_damage", f"{low:g}~{high:g} × {CRIT_DAMAGE:g}", "CF-02")
        amounts = _pair(" ".join(self.fields.get("heal", ())))
        if amounts is not None and self.ally:
            bonus = (user.values["hp_heal_percent"], target.values["hp_heal_received_percent"])
            spans = [_stack(v, (), tuple(b for b in bonus if b)) for v in amounts]
            heal = Estimate(max(0, floor(spans[0][0])), max(0, ceil(spans[1][1])), max(0, (spans[0][2] + spans[1][2]) / 2))
            dice["heal_mean"] = tuple(max(0, x) for x in _mean(((spans[0][0], spans[0][1]), (spans[1][0], spans[1][1]))))
            dice["heal"] = tuple(max(0, round(s[2])) for s in spans)
            self.step("heal", f"{amounts[0]:g}~{amounts[1]:g} × (1 {bonus[0]:+g}, {bonus[1]:+g})", "CF-05")
        if target.hp is not None and (damage or heal):
            top = target.values["max_hp"][2] if target.values["max_hp"] else target.hp
            cap = max(top, target.hp)
            if damage:
                after = Estimate(max(0, target.hp - damage.high), max(0, target.hp - damage.low), max(0, target.hp - damage.point))
            else:
                after = Estimate(*(min(cap, target.hp + v) for v in (heal.low, heal.high, heal.point)))
        effects = tuple(self._effect(i, d, target) for i, d in self.effects if self._recipient(d) == "target")
        return TargetForecast(target.side, target.index, hit, crit, damage, crit_damage, heal, after, effects), dice

    def _hit(self, target):
        accuracy, dodge = self.user.values["attack_rating"], target.values["defense_rating"]
        if accuracy is None or dodge is None:
            return None
        raw = tuple(self.attack + a - d for a, d in ((accuracy[0], dodge[1]), (accuracy[1], dodge[0]), (accuracy[2], dodge[2])))
        self.step("hit", f"{self.attack:.1%} + {accuracy[2]:.1%} - {dodge[2]:.1%} = {raw[2]:.1%}", "CF-01")
        # At the written cut-off the game may cap the chance or always hit; the lower limit is unknown.
        low = _clamp(min(raw[0], ALWAYS_HIT))
        high = 1.0 if raw[1] >= ALWAYS_HIT else _clamp(raw[1])
        if raw[0] < 0.05:
            high = max(high, 0.05)
            self.step("hit_floor", f"{raw[0]:.1%}", "CF-01")
        if raw[1] >= ALWAYS_HIT:
            self.step("hit_cutoff", f"{ALWAYS_HIT:.0%}", "CF-01")
        return Estimate(low, high, _clamp(raw[2], 0, ALWAYS_HIT))

    def _crit(self, target):
        if " ".join(self.fields.get("is_crit_valid", ())).casefold() == "false":
            return Estimate(0.0, 0.0, 0.0)
        base, own = self.user.values["crit_chance"], _amount(" ".join(self.fields.get("crit", ())) or "0")
        if base is None or own is None:
            return None
        received = target.values["crit_received_chance"]
        self.step("crit", f"{base[2]:.1%} + {own:.1%} {received:+.1%}", "CF-02")
        return Estimate(*(_clamp(b + own + received) for b in base))

    def _damage(self, target):
        """(low, high) over the candidate orders, before rounding, and the rounded pair used for dice."""
        prot = target.values["protection_rating"]
        written = " ".join(self.fields.get("dmg", ()))
        user = self.user
        if user.side == "heroes":
            own = _amount(written)
            weapon = (user.base["damage_low"], user.base["damage_high"])
            extra = (own,)
        else:
            weapon, extra = _pair(written) or (None, None), ()
        if None in weapon or None in extra or prot is None:
            return None
        spans = [_stack(v, (user.values["_damage_adds"][n],), (*user.values["_damage_multiplies"][n], *extra))
            for v, n in zip(weapon, ("damage_low", "damage_high"))]
        taken = max(0.0, 1 + target.values["damage_received_percent"])
        keep = tuple(1 - _clamp(prot[i]) for i in (1, 0, 2))
        low, high = max(0.0, spans[0][0] * keep[0] * taken), max(0.0, spans[1][1] * keep[1] * taken)
        self.step("damage_base", f"{weapon[0]:g}~{weapon[1]:g}" + (f" × (1 {extra[0]:+.0%})" if extra else ""), "CF-04" if len(
            user.values["_damage_multiplies"]["damage_low"]) + len(extra) > 1 else None)
        self.step("damage_prot", f"× (1 - {_clamp(prot[2]):.0%}) × {taken:g} = {low:.2f}~{high:.2f}")
        self.step("rounding", f"{low:.2f}~{high:.2f}", "CF-05")
        ends = tuple(tuple(max(0.0, s[i] * keep[i] * taken) for i in (0, 1)) for s in spans)
        return (low, high, tuple(max(0, round(s[2] * keep[2] * taken)) for s in spans), _mean(ends),
            _mean(tuple(tuple(v * CRIT_DAMAGE for v in e) for e in ends)))

    @staticmethod
    def _recipient(definition):
        return " ".join(dict(definition.fields).get("target", ())) if definition is not None else ""

    def other_effects(self):
        return tuple(self._effect(i, d, self.user if self._recipient(d) == "performer" else None)
            for i, d in self.effects if self._recipient(d) != "target")

    def _effect(self, effect_id, definition, target):
        """Chance after a hit. Condition, chance and resistance stay separate answers (CS-AC08)."""
        if definition is None:
            return EffectForecast(effect_id, "", (), (), None, None, None, "")
        fields = dict(definition.fields)
        checks = tuple(_effect_conditions(definition, {"outcome": "hit"}))
        actions = tuple((k, " ".join(v)) for k, v in definition.fields if k in EFFECT_SYSTEMS)
        written = _amount(" ".join(fields.get("chance", ())))
        resists = {EFFECT_RESIST[k] for k, _ in actions if k in EFFECT_RESIST}
        hostile = target is not None and target.side != self.user.side
        resist = next(iter(resists)) if len(resists) == 1 and hostile else None
        chance = None
        if written is not None and target is not None and (resist or not hostile):
            if resist is None:
                chance = Estimate(*(_clamp(written),) * 3)
            elif target.values.get("resist." + resist) is not None:
                bonus, against = self.user.values[resist + "_chance"], target.values["resist." + resist]
                chance = Estimate(*(_clamp(written + bonus - against[i]) for i in (1, 0, 2)))
                self.step("effect", f"{effect_id}: {written:.0%} {bonus:+.0%} - {against[2]:.0%} = {chance.point:.0%}", "CF-03")
        return EffectForecast(effect_id, self._recipient(definition), checks, actions, written, resist, chance, definition.file)


def _roll(rng, forecast, dice):
    """One reproducible dice run with the ``point`` readings. Not the game's random numbers."""
    place, out = (forecast.side, forecast.index), []
    landed, critical = True, False
    if forecast.hit is not None:
        value = rng.random()
        landed = value < forecast.hit.point
        out.append(Roll(*place, "hit", "", forecast.hit.point, value, landed))
        if landed and forecast.crit is not None:
            value = rng.random()
            critical = value < forecast.crit.point
            out.append(Roll(*place, "crit", "", forecast.crit.point, value, critical))
        if landed and "damage" in dice:
            low, high = dice["crit_damage" if critical else "damage"]
            out.append(Roll(*place, "damage", "", None, None, True, float(rng.randint(low, high))))
    elif "heal" in dice:
        out.append(Roll(*place, "heal", "", None, None, True, float(rng.randint(*dice["heal"]))))
    for effect in forecast.effects:
        # Whether a missed skill still applies it depends on on_miss; any condition not judged leaves it open.
        if not landed or effect.chance is None or any(c.verdict is Verdict.UNKNOWN for c in effect.checks):
            out.append(Roll(*place, "effect", effect.effect_id, None, None, None))
        elif any(c.verdict is Verdict.FALSE for c in effect.checks):
            out.append(Roll(*place, "effect", effect.effect_id, effect.chance.point, None, False))
        else:
            needed = _clamp(effect.chance.point + (EFFECT_CRIT if critical else 0))
            value = rng.random()
            out.append(Roll(*place, "effect", effect.effect_id, needed, value, value < needed))
    return out
