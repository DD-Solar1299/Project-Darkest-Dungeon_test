"""Game system explorer service (SDD-V3-GSE-001, P0 scope: GSE-001, 002, 003, 006, 009, 015).

Reads committed index records only. Systems come from the declaration keys of effects and buffs
(system_table), links from the relation explorer. Nothing here is an execution order, a proof of
engine support or a game result.

``read(query, ...)`` dispatches on Query.scope:
  analysis_systems.overview   text, filters group
  analysis_systems.system     filters system
  analysis_systems.record     filters type ("effect" | "buff"), id, [source], [state]
  analysis_systems.rules      -
"""
from collections import Counter
from dataclasses import dataclass, replace
from dd_viewer.backend.services.analysis.relation_explorer import (SKILLS, RelationExplorerService, _Cancelled, _failure, graph_for)
from dd_viewer.backend.services.analysis.system_table import (EFFECT_SYSTEMS, INLINE_STAT, KEY_STATUS, ROLE_OF, RULE_SYSTEMS, RULES,
    STAT_SYSTEMS, SYSTEMS)
from dd_viewer.backend.services.common.catalog import _pairs, _text
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCode
from dd_viewer.shared.models.analysis_relations import LinkStatus
from dd_viewer.shared.models.analysis_systems import (MAX_KEYS, MAX_MEMBERS, MAX_TEXT, MAX_USERS, SCOPE_OVERVIEW, SCOPE_RECORD, SCOPE_RULES,
    SCOPE_SYSTEM, STATE_FIELDS, CheckState, ConditionCheck, InteractionKind, PartRole, Reason, RecordPart, RuleList, ScopeRow, SystemDetail,
    SystemGroup, SystemInteraction, SystemMember, SystemOverview, SystemRecord, SystemSummary, UnclassifiedKey, Verdict)
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification

COMMANDS = {
    "analysis_systems.overview": {"access": "read", "summary": "Game systems found in the definitions, and unclassified keys"},
    "analysis_systems.system": {"access": "read", "summary": "Members, scope and interactions of one system"},
    "analysis_systems.record": {"access": "read", "summary": "Parts of one effect or buff, with a virtual condition check"},
    "analysis_systems.rules": {"access": "read", "summary": "Recorded calculation rules and their three test states"},
}
LIMIT_FIELDS = ("per_battle_limit", "per_turn_limit", "valid_modes", "requires_burning")
BUFF_ROLES = {"id": PartRole.DEFINITION, "rule_type": PartRole.CONDITION, "rule_data": PartRole.CONDITION, "is_false_rule": PartRole.CONDITION,
    "stat_type": PartRole.ACTION, "stat_sub_type": PartRole.ACTION, "amount": PartRole.RESULT, "duration": PartRole.RESULT,
    "duration_type": PartRole.RESULT}


@dataclass(slots=True)
class _Definition:
    """One effect or buff definition with its systems."""
    key: tuple                      # graph key
    ref: object
    fields: tuple                   # ((name, values), ...) as written
    file: str
    span: str
    systems: dict                   # system id -> declared keys that place it there
    condition: str | None = None    # system whose state is written as a condition
    unknown: tuple = ()             # (channel, key) not in the table


def _definition(key, ref, snapshot):
    parsed = snapshot.parsed_data
    file = snapshot.related_files[0].path if snapshot.related_files else ""
    span = snapshot.evidence[0].span if snapshot.evidence else "file"
    systems, unknown, condition = {}, [], None
    if ref.entity_type == "effect":
        fields = tuple(parsed.get("fields") or ())
        for name, values in fields:
            if name in EFFECT_SYSTEMS:
                systems.setdefault(EFFECT_SYSTEMS[name], []).append(name)
            elif name == INLINE_STAT:
                for value in values:
                    if value in STAT_SYSTEMS:
                        systems.setdefault(STAT_SYSTEMS[value], []).append(f"{name}={value}")
                    else:
                        unknown.append(("stat", value))
            elif name == "keyStatus":
                condition = next((KEY_STATUS[v.casefold()] for v in values if v.casefold() in KEY_STATUS), None)
            elif name not in ROLE_OF:
                unknown.append(("effect", name))
    else:
        buff = _pairs(parsed.get("buff"))
        fields = tuple((k, (_text(v),)) for k, v in buff.items())
        stat, rule = buff.get("stat_type"), buff.get("rule_type")
        if isinstance(stat, str) and stat:
            if stat in STAT_SYSTEMS:
                systems[STAT_SYSTEMS[stat]] = [stat]
            else:
                unknown.append(("stat", stat))
        if isinstance(rule, str) and rule:
            condition = RULE_SYSTEMS.get(rule)
            if condition is None and rule not in RULES_WITHOUT_SYSTEM:
                unknown.append(("rule", rule))
    return _Definition(key, ref, fields, file, span, {s: tuple(k) for s, k in systems.items()}, condition, tuple(unknown))


# Known rule types that name the actor or fight, not one system's state.
RULES_WITHOUT_SYSTEM = frozenset(("always", "actorStatus", "is_actor_status", "actor_base_class", "attacking_monster_type", "monsterSize",
    "monsterType", "monster_type_count_min"))


class _Systems:
    """Every effect and buff definition of one graph, classified once."""

    def __init__(self, graph, cancelled):
        self.graph = graph
        self.definitions, self.by_key = [], {}
        count = 0
        for key, refs in graph.nodes.items():
            if key[1] not in ("effect", "buff"):
                continue
            for ref in refs:
                count += 1
                if count % 256 == 0 and cancelled():
                    raise _Cancelled
                snapshot = graph.definitions.get(ref)
                if snapshot is not None:
                    item = _definition(key, ref, snapshot)
                    self.definitions.append(item)
                    self.by_key.setdefault(key, []).append(item)
        self.definitions.sort(key=lambda d: (d.key[1] != "effect", d.key[2].casefold(), str(d.key[0]), d.file, d.span))
        self.through = {}               # effect key -> {system: (buff ids)} reached through a resolved buff
        for key in self.by_key:
            if key[1] == "effect":
                found = {}
                for edge in graph.out.get(key, ()):
                    if edge.target_type == "buff" and edge.status is LinkStatus.RESOLVED:
                        for target in edge.targets:
                            for buff in self.by_key.get(target, ()):
                                for system in buff.systems:
                                    found.setdefault(system, []).append(edge.target_id)
                self.through[key] = {s: tuple(dict.fromkeys(b)) for s, b in found.items()}

    def members(self, system):
        for d in self.definitions:
            through = () if system in d.systems else self.through.get(d.key, {}).get(system, ())
            if system in d.systems or through:
                yield d, through


def _number(value):
    if type(value) in (int, float):
        return float(value)
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _threshold(state, field, limit, above):
    if limit is None:
        return Verdict.UNKNOWN, Reason.BAD_VALUE
    if field not in state:
        return Verdict.UNKNOWN, Reason.NOT_GIVEN
    if state[field] == limit:
        return Verdict.UNKNOWN, Reason.BOUNDARY
    return (Verdict.TRUE if (state[field] > limit) is above else Verdict.FALSE), Reason.COMPARED


def _choice(state, field, wanted):
    if field not in state:
        return Verdict.UNKNOWN, Reason.NOT_GIVEN
    return (Verdict.TRUE if state[field] == wanted else Verdict.FALSE), Reason.COMPARED


THRESHOLDS = {"lightabove": ("torch", True), "lightbelow": ("torch", False), "hpabove": ("hp", True), "hpbelow": ("hp", False),
    "stress_above": ("stress", True), "stress_below": ("stress", False)}
CHOICES = {"in_camp": ("place", "camp"), "in_corridor": ("place", "corridor"), "in_room": ("place", "room"), "meleeonly": ("attack", "melee"),
    "rangedonly": ("attack", "ranged"), "afflicted": ("resolve", "afflicted"), "virtued": ("resolve", "virtued"),
    "firstroundonly": ("first_round", "yes"), "at_deaths_door": ("deaths_door", "yes"), "is_stealthed": ("stealthed", "yes"),
    "is_guarded": ("guarded", "yes"), "is_guarding": ("guarding", "yes")}
FLIP = {Verdict.TRUE: Verdict.FALSE, Verdict.FALSE: Verdict.TRUE, Verdict.UNKNOWN: Verdict.UNKNOWN}


def _buff_condition(definition, buff, state):
    rule = buff.get("rule_type")
    if not isinstance(rule, str) or not rule:
        return ConditionCheck("rule_type", "", Verdict.UNKNOWN, Reason.NOT_STATED, None)
    data = _pairs(buff.get("rule_data"))
    inverted = buff.get("is_false_rule")
    written = rule + "".join(f" {k}={_text(v)}" for k, v in data.items() if _text(v) not in ("", "0", "0.0"))
    if rule in THRESHOLDS:
        written = f"{rule} {_text(data.get('float'))}"
    field = None
    if rule == "always":
        verdict, reason = Verdict.TRUE, Reason.COMPARED
    elif rule in THRESHOLDS:
        field, above = THRESHOLDS[rule]
        limit = _number(data.get("float"))
        if field == "hp" and limit is not None:
            limit = round(limit * 100, 6) if 0 <= limit <= 1 else None      # written as a fraction of maximum HP
        verdict, reason = _threshold(state, field, limit, above)
    elif rule in CHOICES:
        field, wanted = CHOICES[rule]
        verdict, reason = _choice(state, field, wanted)
    else:
        verdict, reason = Verdict.UNKNOWN, Reason.UNSUPPORTED
    if inverted not in (None, True, False):
        verdict, reason = Verdict.UNKNOWN, Reason.BAD_VALUE
    return ConditionCheck(rule, written, FLIP[verdict] if inverted is True else verdict, reason, field, inverted is True)


def _effect_conditions(definition, state):
    fields = dict(definition.fields)
    out = []
    if "on_hit" in fields or "on_miss" in fields:
        written = " · ".join(f"{k} {' '.join(fields[k])}" for k in ("on_hit", "on_miss") if k in fields)
        verdict, reason = Verdict.UNKNOWN, Reason.NOT_GIVEN
        if "outcome" in state:
            name = "on_" + state["outcome"]
            value = " ".join(fields.get(name, ())).casefold()
            verdict, reason = {"true": (Verdict.TRUE, Reason.COMPARED), "false": (Verdict.FALSE, Reason.COMPARED)}.get(value,
                (Verdict.UNKNOWN, Reason.BAD_VALUE if name in fields else Reason.NOT_STATED))
        out.append(ConditionCheck("on_hit/on_miss", written, verdict, reason, "outcome"))
    for name, values in definition.fields:
        if ROLE_OF.get(name) is PartRole.CONDITION and name not in ("on_hit", "on_miss"):
            # "true" here only lets the effect reach a dead target or corpse as well; it never stops one.
            widens = name in ("can_apply_on_death", "can_apply_on_corpse") and " ".join(values).casefold() == "true"
            out.append(ConditionCheck(name, f"{name} {' '.join(values)}", *((Verdict.TRUE, Reason.COMPARED) if widens else
                (Verdict.UNKNOWN, Reason.UNSUPPORTED)), None))
    return out


def _overall(checks):
    verdicts = {c.verdict for c in checks}
    if Verdict.FALSE in verdicts:
        return Verdict.FALSE
    return Verdict.TRUE if verdicts == {Verdict.TRUE} else Verdict.UNKNOWN


def _state(value):
    """Validated copy of the virtual state; an unknown name or value is an error, never ignored."""
    allowed = dict(STATE_FIELDS)
    out = {}
    for name, v in dict(value or {}).items():
        rule = allowed[name] if name in allowed else None
        if rule is None:
            raise ValueError("state name")
        if type(rule[0]) is int:
            if type(v) not in (int, float) or not rule[0] <= v <= rule[1]:
                raise ValueError("state number")
        elif v not in rule:
            raise ValueError("state choice")
        out[name] = v
    return out


class SystemExplorerService:
    def __init__(self, store):
        self._store = store
        self._relations = RelationExplorerService(store)
        self._cache = None

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        handler = {SCOPE_OVERVIEW: self._overview, SCOPE_SYSTEM: self._system, SCOPE_RECORD: self._record,
            SCOPE_RULES: self._rules}.get(getattr(query, "scope", None))
        if handler is None:
            return _failure(ErrorCode.UNSUPPORTED, "alpha.analysis_systems.error.scope")
        if len(query.text or "") > MAX_TEXT:
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis_systems.error.query")
        allowed = tuple(dict.fromkeys(allowed_sources))
        if query.source_filter is not None:
            allowed = tuple(s for s in allowed if s in set(query.source_filter))
        try:
            graph = graph_for(self._store, allowed, cancelled)
            held = self._cache
            if held is None or held.graph is not graph:
                held = self._cache = _Systems(graph, cancelled)
            result = handler(held, query, allowed)
        except _Cancelled:
            return Result(ResultStatus.CANCELLED)
        except (TypeError, ValueError):
            return _failure(ErrorCode.INVALID_INPUT, "alpha.analysis_systems.error.query")
        if self._store.revision != graph.revision:
            return _failure(ErrorCode.STALE_REVISION, "alpha.analysis_systems.error.changed")
        return result

    @staticmethod
    def _ok(data):
        return Result(ResultStatus.OK, data, verification=Verification.UNVERIFIED)

    def _node(self, systems, definition):
        return replace(self._relations._node(systems.graph, definition.key, {}), ref=definition.ref)

    def _limits(self, graph):
        return dict(incomplete_sources=self._relations._incomplete(graph), base_missing=not graph.has_base, index_revision=graph.revision)

    # -- overview (GSE-001) ---------------------------------------------
    @staticmethod
    def _summary(systems, system):
        counts, kinds, through = Counter(), Counter(), 0
        for d, via in systems.members(system):
            if via:
                through += 1
            else:
                kinds[d.key[1]] += 1
                counts.update(dict.fromkeys(d.systems[system], 1))
        return SystemSummary(system, SYSTEMS[system][0], kinds["effect"], kinds["buff"], through,
            tuple(sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))))

    def _overview(self, systems, query, allowed):
        group = query.filters.get("group")
        group = None if group is None else SystemGroup(group)
        text = (query.text or "").strip().casefold()
        rows = [self._summary(systems, s) for s, spec in SYSTEMS.items() if group is None or group in spec[0]]
        if text:
            rows = [r for r in rows if text in r.system_id or any(text in k.casefold() for k, _ in r.keys)]
        counts, example, in_base = Counter(), {}, set()
        for d in systems.definitions:
            for slot in dict.fromkeys(d.unknown):
                counts[slot] += 1
                example.setdefault(slot, d)
                if d.ref.source is SourceType.BASE_GAME:
                    in_base.add(slot)
        slots = [s for s in sorted(counts, key=lambda s: (-counts[s], s)) if not text or text in s[1].casefold()]
        nothing = sum(not d.systems and not systems.through.get(d.key) for d in systems.definitions)
        return self._ok(SystemOverview(tuple(rows), tuple(UnclassifiedKey(*s, counts[s], s in in_base, self._node(systems, example[s]))
            for s in slots[:MAX_KEYS]), len(slots), nothing, len(systems.definitions), **self._limits(systems.graph)))

    # -- one system (GSE-002, 006, 009, 015) ----------------------------
    def _system(self, systems, query, allowed):
        system = query.filters.get("system")
        if system not in SYSTEMS:
            return _failure(ErrorCode.NOT_FOUND, "alpha.analysis_systems.error.system_missing")
        graph = systems.graph
        found = list(systems.members(system))
        origins = {d.key: tuple(dict.fromkeys(e.origin for e in graph.into.get(d.key, ()))) for d, _ in found}
        members = tuple(SystemMember(self._node(systems, d), d.systems.get(system, ()), via, len(origins[d.key]), d.file, d.span)
            for d, via in found[:MAX_MEMBERS])
        return self._ok(SystemDetail(self._summary(systems, system), members, len(found), self._scope(graph, found, origins),
            self._interactions(systems, system), tuple(r for r in RULES if system in r.systems), **self._limits(graph)))

    def _scope(self, graph, found, origins):
        """Written targets, conditions and limits. A value the file leaves out stays "" (not stated)."""
        rows, users = Counter(), {}
        for d, _ in found:
            fields = dict(d.fields)
            if d.key[1] == "effect":
                rows[("target", " ".join(fields.get("target", ())))] += 1
                if "monsterType" in fields:
                    rows[("monsterType", " ".join(fields["monsterType"]))] += 1
            else:
                rows[("rule", " ".join(fields.get("rule_type", ())))] += 1
            for origin in origins[d.key]:
                users[origin] = True
        for origin in users:
            rows[("used_by", origin[1])] += 1
            if origin[1] in SKILLS:
                names = set()
                for ref in graph.nodes[origin]:
                    snapshot = self._store.get(ref)
                    if snapshot is not None:
                        names.update(k for k, _ in snapshot.parsed_data.get("fields") or () if k in LIMIT_FIELDS)
                rows.update(("limit", n) for n in names)
        order = ("target", "rule", "monsterType", "limit", "used_by")
        return tuple(ScopeRow(k, v, n) for (k, v), n in sorted(rows.items(), key=lambda r: (order.index(r[0][0]), -r[1], r[0][1])))

    def _interactions(self, systems, system):
        found = {}

        def add(other, kind, outgoing, d):
            if other == system:
                return
            slot = found.setdefault((other, kind, outgoing), [0, d])
            slot[0] += 1

        for d in systems.definitions:
            if d.condition is not None:
                if d.condition == system:
                    for other in d.systems:
                        add(other, InteractionKind.CONDITION, True, d)
                elif system in d.systems:
                    add(d.condition, InteractionKind.CONDITION, False, d)
            if system in d.systems:
                for other in d.systems:
                    add(other, InteractionKind.TOGETHER, True, d)
                for other in systems.through.get(d.key, ()):
                    add(other, InteractionKind.REFERENCE, True, d)
            elif system in systems.through.get(d.key, ()):
                for other in d.systems:
                    add(other, InteractionKind.REFERENCE, False, d)
        kinds = tuple(InteractionKind)
        return tuple(SystemInteraction(other, kind, outgoing, n, self._node(systems, d), d.file, d.span)
            for (other, kind, outgoing), (n, d) in sorted(found.items(), key=lambda i: (kinds.index(i[0][1]), -i[1][0], i[0][0], not i[0][2])))

    # -- one definition (GSE-002, 003, 015) -----------------------------
    def _record(self, systems, query, allowed):
        f = query.filters
        state = _state(f.get("state"))
        graph = systems.graph
        keys = [k for k in graph.by_name.get((f.get("type"), f.get("id")), ()) if k in systems.by_key and f.get("source") in (None, str(k[0]))]
        if not keys:
            return _failure(ErrorCode.NOT_FOUND, "alpha.analysis_systems.error.record_missing")
        keys.sort(key=lambda k: (graph.nodes[k][0].source is not SourceType.BASE_GAME, str(k[0])))
        d = min(systems.by_key[keys[0]], key=lambda x: (x.file, x.span))
        edges = {(e.target_type, e.target_id): e for e in graph.out.get(d.key, ())}
        parts = []
        if d.key[1] == "effect":
            for name, values in d.fields:
                role = PartRole.ACTION if name in EFFECT_SYSTEMS else ROLE_OF.get(name, PartRole.UNCLASSIFIED)
                system = (EFFECT_SYSTEMS[name],) if name in EFFECT_SYSTEMS else ()
                kind = {"buff_ids": "buff", "riposte_effect": "effect"}.get(name)
                if kind is None:
                    parts.append(RecordPart(role, name, " ".join(values), system))
                    continue
                for value in values:
                    edge = edges.get((kind, value))
                    target = edge.targets[0] if edge is not None and edge.targets else None
                    parts.append(RecordPart(PartRole.REFERENCE, name, value,
                        tuple(dict.fromkeys(s for x in systems.by_key.get(target, ()) for s in x.systems)),
                        edge.status if edge is not None else LinkStatus.UNKNOWN,
                        self._relations._node(graph, target, {}) if target is not None else None))
            checks = _effect_conditions(d, state)
        else:
            buff = _pairs(graph.definitions[d.ref].parsed_data.get("buff"))
            for name, values in d.fields:
                system = tuple(d.systems) if name == "stat_type" else (d.condition,) if name == "rule_type" and d.condition else ()
                parts.append(RecordPart(BUFF_ROLES.get(name, PartRole.OPTION), name, " ".join(values), system))
            checks = [_buff_condition(d, buff, state)]
        roles = tuple(PartRole)
        parts.sort(key=lambda p: roles.index(p.role))
        origins = tuple(dict.fromkeys(e.origin for e in graph.into.get(d.key, ())))
        names = self._relations._names(origins[:MAX_USERS], query.language, allowed)
        verdict = _overall(checks)
        return self._ok(SystemRecord(self._node(systems, d), tuple(dict.fromkeys((*d.systems, *systems.through.get(d.key, ())))), tuple(parts),
            tuple(checks), verdict, tuple(self._relations._node(graph, k, names) for k in origins[:MAX_USERS]), len(origins), d.file, d.span,
            # The definition was read; the virtual check ran only if it reached a verdict; the game is never started here.
            CheckState.PASS, CheckState.NOT_RUN if verdict is Verdict.UNKNOWN else CheckState.PARTIAL, CheckState.NOT_RUN, **self._limits(graph)))

    def _rules(self, systems, query, allowed):
        return self._ok(RuleList(RULES, systems.graph.revision))
