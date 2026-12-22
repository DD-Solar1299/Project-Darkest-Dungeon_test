"""Balance analysis service (SDD-V3-BA-001, P0 scope: BA-001~005, 007, 014, 015, 021; profiles are BA-020).

Consumes the combat simulation's numbers; it adds no formula of its own except the average of one
action. Every metric stays in its own unit and no overall score is made. Nothing is written.

``read(query, ...)`` dispatches on Query.scope; common filters: before, [after] = conditions, [target].
  analysis_balance.skills     heroes: (hero id, ...)          one row per hero skill
  analysis_balance.stats      heroes: (hero id, ...)          one row per hero and growth step
  analysis_balance.trinkets   hero, skill, trinkets: (id, ...) one row per trinket: without -> with
     conditions = {[torch], [place], [first_round], [hp], [weapon], [armour], [skill_level], [items], [source]}
     source = use that source's definitions first and the original game's where it has none
     target = {type: "monster"|"dummy", id, [source]}; the same one is used on both sides
An empty selection is an error, never "everything".
"""
from dd_viewer.backend.services.analysis.combat_simulation import (CombatSimulationService, _amount, _clamp, _Maths, _ranks, index_for)
from dd_viewer.backend.services.analysis.relation_explorer import _Cancelled, _failure, graph_for
from dd_viewer.backend.services.analysis.system_explorer import _state
from dd_viewer.backend.services.common.catalog import _pairs
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.analysis_balance import (CASE_KEYS, MAX_SUBJECTS, METRICS, SCOPE_SKILLS, SCOPE_STATS, SCOPE_TRINKETS, SKILL_METRICS,
    STAT_METRICS, TRINKET_METRICS, Area, BalanceReport, BalanceRow, Cell, CellState, Excluded)
from dd_viewer.shared.models.analysis_combat import DUMMY, RANKS, Estimate, NoteKind, UnitNote
from dd_viewer.shared.models.analysis_systems import CheckState, Verdict
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "analysis_balance.skills": {"access": "read", "summary": "Skill metrics of chosen heroes under one or two sets of conditions"},
    "analysis_balance.stats": {"access": "read", "summary": "Hero stats per growth step under one or two sets of conditions"},
    "analysis_balance.trinkets": {"access": "read", "summary": "What each chosen trinket changes for one hero and skill"},
}
SLOTS = 2                            # trinkets one hero wears
NONE, UNKNOWN = Cell(CellState.NONE), Cell(CellState.UNKNOWN)
CONTROL = {"stun": ("stun",), "move": ("push", "pull", "shuffletarget"), "bleed": ("dotBleed",), "poison": ("dotPoison",)}


def _cell(value):
    if value is None:
        return UNKNOWN
    return Cell(CellState.VALUE, value if isinstance(value, Estimate) else Estimate(float(value), float(value), float(value)))


def _times(first, second):
    return Estimate(first.low * second.low, first.high * second.high, first.point * second.point)


class _Case:
    """One side of a comparison: conditions of the hero and its surroundings."""

    def __init__(self, written, allowed):
        written = dict(written or {})
        if set(written) - set(CASE_KEYS):
            raise ValueError("conditions")
        self.written = written
        self.environment = _state({k: written[k] for k in ("torch", "place", "first_round") if k in written})
        self.spec = {k: written[k] for k in ("hp", "weapon", "armour", "skill_level", "items") if k in written}
        self.source = None
        if written.get("source") is not None:
            self.source = next((s for s in allowed if str(s) == written["source"]), None)
            if self.source is None:
                raise LookupError("source_missing")


class BalanceAnalysisService:
    def __init__(self, store):
        self._store = store
        self._combat = CombatSimulationService(store)
        self._relations = self._combat._relations

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        handler = {SCOPE_SKILLS: self._skills, SCOPE_STATS: self._stats, SCOPE_TRINKETS: self._trinkets}.get(getattr(query, "scope", None))
        if handler is None:
            return _failure(ErrorCode.UNSUPPORTED, "alpha.analysis_balance.error.scope")
        allowed = tuple(dict.fromkeys(allowed_sources))
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in set(query.source_filter))
        try:
            graph = graph_for(self._store, allowed, cancelled)
            run = _Run(self, index_for(self._store, graph, cancelled), query, allowed, cancelled)
            handler(run)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except LookupError as exc:
            return _failure(ErrorCode.NOT_FOUND, "alpha.analysis_balance.error." + str(exc.args[0]))
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis_balance.error.query")
        if self._store.revision != graph.revision:
            return _failure(ErrorCode.STALE_REVISION, "alpha.analysis_balance.error.changed")
        return Result(ResultStatus.OK, run.report(), verification=Verification.UNVERIFIED)

    # -- skills (BA-004, 005) ----------------------------------------------
    @staticmethod
    def _skills(run):
        for hero_id in run.chosen("heroes"):
            sides = run.sides(hero_id)
            if sides is None:
                continue
            ids = dict.fromkeys(s for side in sides if side is not None and side[1] is not None for s in side[1].skills)
            for skill_id in ids:
                results = [None if side is None else run.skill(*side, skill_id) for side in sides]
                if all(r is None for r in results):
                    run.excluded.append(Excluded(f"{hero_id} · {skill_id}", "level"))
                    continue
                run.add(hero_id, sides, results, skill_id, SKILL_METRICS)

    # -- stats and growth (BA-003, 004) ------------------------------------
    @staticmethod
    def _stats(run):
        for hero_id in run.chosen("heroes"):
            sides = run.sides(hero_id)
            if sides is None:
                continue
            table = run.index.heroes
            steps = sorted({s for side in sides if side and side[1] for part in ("weapon", "armour") for s, _ in table[side[1].key][0][part]})
            for step in steps:
                results = [None if side is None else run.stats(side[0], hero_id, step) for side in sides]
                run.add(hero_id, sides, results, str(step), STAT_METRICS)

    # -- trinkets (BA-007) ---------------------------------------------------
    @staticmethod
    def _trinkets(run):
        if run.after is not None:
            raise ValueError("trinkets are compared with and without")
        hero_id, skill_id = run.filters.get("hero"), run.filters.get("skill")
        chosen = run.chosen("trinkets")
        case, hero = run.before, run.hero(run.before, hero_id)
        if hero is None:
            raise LookupError("hero_missing")
        if skill_id not in hero.skills:
            raise LookupError("skill_missing")
        without = run.combined(case, hero_id, skill_id, ())
        if without is None:
            raise LookupError("level_missing")
        sets, found = {}, {}
        for trinket_id in chosen:
            run.pause()
            key = run.find("trinket", trinket_id, case.source)
            if key is None:
                run.excluded.append(Excluded(trinket_id, "definition" if run.index.graph.by_name.get(("trinket", trinket_id)) else "missing"))
                continue
            parsed = run.store.get(run.index.graph.nodes[key][0]).parsed_data
            limits = parsed.get("class_ids") or ()
            if limits and hero_id not in limits:
                run.excluded.append(Excluded(trinket_id, "class"))
                continue
            price = _pairs(parsed.get("definition")).get("price")
            found[trinket_id] = _cell(price if type(price) in (int, float) else None)
            if parsed.get("set_id"):
                sets.setdefault((key[0], parsed["set_id"]), []).append(trinket_id)
            run.trinket(key, "", without, run.combined(case, hero_id, skill_id, (("trinket", trinket_id),)), found[trinket_id])
        for (source, set_id), members in sets.items():
            key = run.find("trinket_set", set_id, case.source or source)
            if len(members) < SLOTS or key is None:
                run.excluded.append(Excluded(set_id, "set"))
                continue
            buffs = run.store.get(run.index.graph.nodes[key][0]).parsed_data.get("buff_ids") or ()
            buffs = tuple(("buff", b) for b in buffs)
            both = len(members) == SLOTS
            # Two chosen members are worn together; of a larger set any two could be, so only the set's own effect is shown.
            items = (*(("trinket", m) for m in members), *buffs) if both else buffs
            prices = [found[m].value for m in members]
            total = NONE if not both else _cell(None if None in prices else sum(p.point for p in prices))
            run.trinket(run.find("trinket", members[0], case.source), set_id, without, run.combined(case, hero_id, skill_id, items), total, both)


class _Run:
    def __init__(self, service, index, query, allowed, cancelled):
        self.service, self.combat, self.store = service, service._combat, service._store
        self.index, self.query, self.cancelled, self.filters = index, query, cancelled, query.filters
        unknown = set(self.filters) - {"heroes", "hero", "skill", "trinkets", "before", "after", "target"}
        if unknown:
            raise ValueError("filter")
        self.before = _Case(self.filters.get("before"), allowed)
        self.after = _Case(self.filters["after"], allowed) if self.filters.get("after") is not None else None
        self.steps, self.rows, self.excluded, self.count = [], [], [], 0
        self.target_spec = dict(self.filters.get("target") or {"type": "dummy", "id": DUMMY})
        if set(self.target_spec) - {"type", "id", "source"}:
            raise ValueError("target")
        wanted = [*(("hero_class", h) for h in (*(self.filters.get("heroes") or ()), self.filters.get("hero"))),
            *(("trinket", t) for t in self.filters.get("trinkets") or ()), (self.target_spec.get("type"), self.target_spec.get("id"))]
        self.names = service._relations._names([k for w in wanted for k in index.graph.by_name.get(w, ())], query.language, allowed)
        try:
            target, _ = self.combat._unit(index, "monsters", 0, self.target_spec, self.names)
        except LookupError:
            raise LookupError("target_missing") from None
        self.target_name, self.target_size = target.name, target.size

    def chosen(self, name):
        values = tuple(dict.fromkeys(self.filters.get(name) or ()))
        if not values:
            raise LookupError("empty")
        if len(values) > MAX_SUBJECTS or not all(isinstance(v, str) and v for v in values):
            raise ValueError(name)
        return values

    def pause(self):
        self.count += 1
        if self.count % 8 == 0 and self.cancelled():
            raise _Cancelled

    def find(self, kind, data_id, source):
        return self.combat._find(self.index.graph, kind, data_id, source)

    def hero(self, case, hero_id, step=None, extra=(), attack=None):
        """A fresh virtual hero, or None when this side has no such hero."""
        keys = [k for k in self.index.graph.by_name.get(("hero_class", hero_id), ()) if k in self.index.heroes]
        base = [k for k in keys if self.index.graph.nodes[k][0].source is SourceType.BASE_GAME]
        key = next(iter([k for k in keys if k[0] == case.source] or base or keys), None)
        if key is None or (case.source is not None and key[0] != case.source and not base):
            return None
        spec = {"type": "hero_class", "id": hero_id, "source": str(key[0]), **case.spec, "items": (*case.spec.get("items", ()), *extra)}
        if step is not None:
            spec.update(weapon=step, armour=step)
        unit, items = self.combat._unit(self.index, "heroes", 0, spec, self.names)
        unit.prefer = case.source
        self.combat._apply(self.index, unit, items, case.environment, attack)
        return unit

    def sides(self, hero_id):
        """[(case, hero)] for before and, when asked, after; None (and a reason) when no side has the hero."""
        self.pause()
        out = [None if case is None else (case, self.hero(case, hero_id)) for case in (self.before, self.after)]
        if not any(side and side[1] for side in out):
            self.excluded.append(Excluded(hero_id, "missing"))
            return None
        return out

    # -- one side of one row: (cells by key, roles, notes) -------------------
    def stats(self, case, hero_id, step=None, extra=(), unit=None):
        unit = unit or self.hero(case, hero_id, step, extra)
        if unit is None:
            return None
        cells = {m.key: _cell(None if unit.values.get(m.key) is None else Estimate(*unit.values[m.key])) for m in STAT_METRICS}
        return cells, (), list(unit.notes)

    def skill(self, case, unit, skill_id, extra=()):
        self.pause()
        if unit is None or skill_id not in unit.skills or unit.skill_level >= len(unit.skills[skill_id].levels):
            return None
        fields = unit.skills[skill_id].levels[unit.skill_level]
        user = self.hero(case, unit.key[2], extra=extra, attack=" ".join(fields.get("type", ())))
        cells, roles = self.measure(case, user, fields)
        notes = [*user.notes, *(UnitNote(NoteKind.LIMIT, f"{k} {' '.join(fields[k])}") for k in ("per_turn_limit", "valid_modes") if k in fields)]
        return cells, roles, notes

    def combined(self, case, hero_id, skill_id, extra):
        result = self.skill(case, self.hero(case, hero_id), skill_id, extra)
        if result is None:
            return None
        stats = self.stats(case, hero_id, extra=extra)
        notes = {(n.kind, n.text): n for n in (*stats[2], *result[2])}      # the skill's own judgement (melee, ranged) wins
        return {**stats[0], **result[0]}, result[1], list(notes.values())

    def measure(self, case, user, fields):
        written = "".join(fields.get("target", ()))
        launch, aim = _ranks(" ".join(fields.get("launch", ()))), _ranks(written) if written else ((), "")
        ally = not written or (aim is not None and "@" in aim[1])
        if ally:
            target, size = user, 1
        else:
            target, items = self.combat._unit(self.index, "monsters", 0, self.target_spec, self.names)
            self.combat._apply(self.index, target, items, case.environment, None)
            size = target.size
        maths = _Maths(self.combat, self.index, user, fields, ally, self.steps)
        forecast, dice = maths.forecast(target)
        # Every rank is filled with the same target, so a group skill counts as many as it can reach.
        spots = [set(range(r, r + size)) for r in range(1, RANKS + 2 - size, size)]
        reach = None if aim is None else 1 if not written or "~" not in aim[1] else sum(bool(s & set(aim[0])) for s in spots)
        cells = {m.key: NONE for m in SKILL_METRICS}
        roles = []
        if maths.attack is not None:
            cells["hit"], cells["crit"] = _cell(forecast.hit), _cell(forecast.crit)
            one = None
            if None not in (forecast.hit, forecast.crit) and "damage_mean" in dice:
                one = self.average(forecast, dice)
            cells["damage_one"] = _cell(one)
            cells["damage"] = _cell(None if one is None or reach is None else _times(one, Estimate(reach, reach, reach)))
            if forecast.damage is None or forecast.damage.high > 0:
                roles.append(Area.ATTACK)
        elif not ally:
            cells["hit"] = cells["damage"] = cells["damage_one"] = cells["crit"] = UNKNOWN    # hostile but no attack value is written
        if "heal" in fields and ally:
            low, high = dice.get("heal_mean", (None, None))
            whole = None if low is None or reach is None else Estimate(low * reach, high * reach, _clamp(forecast.heal.point, low, high) * reach)
            cells["heal"] = _cell(whole)
            roles.append(Area.HEAL)
        effects = [(e, "target") for e in forecast.effects] + [(e, "other") for e in maths.other_effects()]
        lost = any(not e.file for e, _ in effects)
        for name, actions in CONTROL.items():
            cells[name] = self.control(forecast, [e for e, where in effects if where == "target" and {k for k, _ in e.actions} & set(actions)], lost) \
                if not ally else UNKNOWN if lost else NONE
        if any(cells[k].state is CellState.VALUE for k in ("stun", "move")):
            roles.append(Area.CONTROL)
        helpful = [e for e, where in effects if e.file and (ally or where == "other")]
        if helpful or lost:
            cells["ally_effects"] = UNKNOWN if lost else _cell(len(helpful))
        if helpful:
            roles.append(Area.SUPPORT)
        cells["targets"] = _cell(reach)
        cells["launch_ranks"] = _cell(None if launch is None else len(launch[0]))
        cells["target_ranks"] = _cell(None if aim is None else len(aim[0]) if written else 1)
        if "per_battle_limit" in fields:
            cells["uses"] = _cell(_amount(" ".join(fields["per_battle_limit"])))
        return cells, tuple(roles)

    @staticmethod
    def average(forecast, dice):
        """Average damage of one use on one target: hit × ((1 - crit) × normal + crit × critical)."""
        def value(hit, crit, normal, critical):
            return hit * ((1 - crit) * normal + crit * critical)
        hit, crit = forecast.hit, forecast.crit
        low = value(hit.low, crit.low, dice["damage_mean"][0], dice["crit_mean"][0])
        high = value(hit.high, crit.high, dice["damage_mean"][1], dice["crit_mean"][1])
        return Estimate(low, high, _clamp(value(hit.point, crit.point, sum(dice["damage"]) / 2, sum(dice["crit_damage"]) / 2), low, high))

    @staticmethod
    def control(forecast, effects, lost):
        """Best chance that one use lands such an effect on one target, the attack roll included."""
        if not effects:
            return UNKNOWN if lost else NONE
        best = None
        for effect in effects:
            verdicts = {c.verdict for c in effect.checks}
            if Verdict.FALSE in verdicts:
                value = Estimate(0.0, 0.0, 0.0)
            elif effect.chance is None or Verdict.UNKNOWN in verdicts:
                return UNKNOWN
            else:
                value = effect.chance if forecast.hit is None else _times(forecast.hit, effect.chance)
            best = value if best is None or value.point > best.point else best
        return _cell(best)

    # -- rows ----------------------------------------------------------------
    def node(self, key):
        return self.service._relations._node(self.index.graph, key, self.names)

    def add(self, hero_id, sides, results, label, metrics):
        keys = [side[1].key if side and side[1] else None for side in sides]
        row = [None if side is None else tuple(UNKNOWN if r is None else r[0][m.key] for m in metrics) for side, r in zip(sides, results)]
        place = lambda key: "" if key is None else self.service._relations._label(self.index.graph.nodes[key][0])
        notes = {(n.kind, n.text): n for r in results if r for n in r[2]}
        roles = tuple(dict.fromkeys(a for r in results if r for a in r[1]))
        self.rows.append(BalanceRow(f"{hero_id}/{label}", self.node(keys[0] or keys[1]), label, roles, row[0], row[1], place(keys[0]), place(keys[1]),
            tuple(notes.values())))

    def trinket(self, key, set_id, without, given, price, combination=False):
        cells = [tuple(r[0][m.key] if m.key != "price" else p for m in TRINKET_METRICS) for r, p in ((without, NONE), (given, price))]
        node = self.node(key)
        known = {(n.kind, n.text) for n in without[2]}
        self.rows.append(BalanceRow(f"{set_id or key[2]}/{'set' if set_id else 'trinket'}", node, set_id, given[1], *cells, "", node.source_label,
            tuple(n for n in given[2] if (n.kind, n.text) not in known), combination))

    def report(self):
        graph = self.index.graph
        factors = () if self.after is None else tuple(k for k in CASE_KEYS if self.before.written.get(k) != self.after.written.get(k))
        measured = any(c.value is not None for r in self.rows for side in (r.before, r.after or ()) for c in side)
        return BalanceReport(self.query.scope, METRICS[self.query.scope], tuple(self.rows), tuple(self.excluded), self.target_name, factors,
            tuple(dict.fromkeys(s.rule for s in self.steps if s.rule)), CheckState.PASS if self.rows else CheckState.NOT_RUN,
            CheckState.PARTIAL if measured else CheckState.NOT_RUN, CheckState.NOT_RUN, **self.combat._limits(graph))
