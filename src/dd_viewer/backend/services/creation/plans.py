"""Creation plans: the saved form, the checks and the text to hand to someone else.

Every function works on plain dicts and touches no game, mod or Save file. Reaching the end of a
plan's story on paper never counts as a test in the game, and the checks say so.
"""
from hashlib import sha256
import json
import re
from uuid import UUID, uuid4

from dd_viewer.shared.models.creation import (DLC_WORDS, DOMAINS, FLOW, INTENTS, LINK_KINDS, MAX_LINE, MAX_LINKS, MAX_PIECES, MAX_TEXT,
                                              OUT_OF_DATA, PLAN_KINDS, PROGRESS, SUPPORT, TYPE_BY_ID)

SCHEMA = 1
_KEY = re.compile(r"[a-z0-9]{1,16}")
_TEXTS = ("title", "target", "goal", "setting")
_PIECE_TEXTS = ("name", "data_id", "note")


class PlanError(ValueError):
    """The plan does not have the expected form."""


def new_plan(kind="overhaul", title=""):
    return normal({"id": str(uuid4()), "kind": kind, "title": title})


def new_piece(type_id="scene", **values):
    return {"key": uuid4().hex[:8], "type": type_id, "name": "", "data_id": "", "note": "", "intent": "new", "progress": "idea",
            "support": "format" if TYPE_BY_ID[type_id].domain else "unknown", "output": None, "reviewed": "", **values}


def _text(value, limit):
    if not isinstance(value, str) or len(value) > limit:
        raise PlanError("text")
    return value


def _one_of(value, allowed):
    if value not in allowed:
        raise PlanError(str(value))
    return value


def _output(value):
    if value is None:
        return None
    kind = _one_of(value["kind"], ("saved", "folder"))
    if kind == "saved":
        return {"kind": kind, "id": str(UUID(value["id"]))}
    return {"kind": kind, "path": _text(value["path"], 2000)}


def normal(plan):
    """The plan with every field present and checked. Raises PlanError; unknown fields are refused, not lost."""
    try:
        extra = set(plan) - {"schema", "id", "revision", "saved_at", "kind", "pieces", "links", *_TEXTS}
        if extra or plan.get("schema", SCHEMA) != SCHEMA:
            raise PlanError("fields")
        out = {"schema": SCHEMA, "id": str(UUID(plan["id"])), "revision": int(plan.get("revision", 0)),
               "saved_at": _text(plan.get("saved_at", ""), 64), "kind": _one_of(plan.get("kind", "overhaul"), PLAN_KINDS)}
        out.update({k: _text(plan.get(k, ""), MAX_LINE if k in ("title", "target") else MAX_TEXT) for k in _TEXTS})
        pieces, links = plan.get("pieces", ()), plan.get("links", ())
        if len(pieces) > MAX_PIECES or len(links) > MAX_LINKS:
            raise PlanError("too_many")
        out["pieces"] = []
        for p in pieces:
            if set(p) - {"key", "type", "intent", "progress", "support", "output", "reviewed", *_PIECE_TEXTS} or not _KEY.fullmatch(p["key"]):
                raise PlanError("piece")
            out["pieces"].append({
                "key": p["key"], "type": _one_of(p["type"], TYPE_BY_ID), "intent": _one_of(p["intent"], INTENTS),
                "progress": _one_of(p["progress"], PROGRESS), "support": _one_of(p["support"], SUPPORT),
                "output": _output(p.get("output")), "reviewed": _text(p.get("reviewed", ""), 64),
                **{k: _text(p.get(k, ""), MAX_TEXT if k == "note" else MAX_LINE) for k in _PIECE_TEXTS}})
        keys = [p["key"] for p in out["pieces"]]
        if len(set(keys)) != len(keys):
            raise PlanError("repeated_key")
        out["links"] = [{"from": _one_of(x["from"], keys), "to": _one_of(x["to"], keys), "kind": _one_of(x["kind"], LINK_KINDS),
                         "condition": _text(x.get("condition", ""), MAX_LINE)} for x in links]
        return out
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise error if isinstance(error, PlanError) else PlanError(str(error)) from error


# ---------------------------------------------------------------- review marks

def review_mark(plan, key):
    """Changes when the piece, its links, a piece it needs, or the plan's setting text changes."""
    pieces = {p["key"]: {k: v for k, v in p.items() if k != "reviewed"} for p in plan["pieces"]}
    links = sorted(json.dumps(x, sort_keys=True) for x in plan["links"] if key in (x["from"], x["to"]))
    needed = [pieces[x["to"]] for x in plan["links"] if x["kind"] == "needs" and x["from"] == key]
    raw = json.dumps([plan["setting"], pieces[key], links, needed], ensure_ascii=False, sort_keys=True)
    return sha256(raw.encode()).hexdigest()


def review_state(plan, piece):
    if not piece["reviewed"]:
        return "none"
    return "done" if piece["reviewed"] == review_mark(plan, piece["key"]) else "stale"


# ---------------------------------------------------------------- the course of the story as a picture

def flow_layout(plan):
    """{"nodes": {key: (column, row)}, "links": [{"from", "to", "kind", "condition", "back", "through"}], "columns", "rows"}.

    A piece stands right of everything that leads to it; a link that goes back to an earlier piece is marked ``back``.
    ``through`` = the free places a long link passes, so it crosses no box."""
    keys = [p["key"] for p in plan["pieces"] if p["progress"] != "excluded"]
    flow = [x for x in plan["links"] if x["kind"] in FLOW and x["from"] in keys and x["to"] in keys]
    members = [k for k in keys if any(k in (x["from"], x["to"]) for x in flow)]
    after, entered = {}, {x["to"] for x in flow}
    for x in flow:
        after.setdefault(x["from"], []).append(x["to"])
    state, back, done = {}, set(), []           # 1 = on the way, 2 = finished
    for root in [k for k in members if k not in entered] + members:
        if root in state:
            continue
        state[root], work = 1, [(root, iter(after.get(root, ())))]
        while work:
            key, following = work[-1]
            step = next(following, None)
            if step is None:
                state[key] = 2
                done.append(key)
                work.pop()
            elif state.get(step) == 1:
                back.add((key, step))
            elif step not in state:
                state[step] = 1
                work.append((step, iter(after.get(step, ()))))
    column = dict.fromkeys(members, 0)
    for key in reversed(done):
        for step in after.get(key, ()):
            if (key, step) not in back:
                column[step] = max(column[step], column[key] + 1)
    links = [{**x, "back": (x["from"], x["to"]) in back} for x in flow]
    width = max(column.values(), default=-1) + 1
    places = [[k for k in members if column[k] == c] for c in range(width)]
    lead = {}                                   # {place: the places left of it}
    for i, x in enumerate(links):
        if not x["back"]:
            chain = [x["from"], *((i, c) for c in range(column[x["from"]] + 1, column[x["to"]])), x["to"]]
            for a, b in zip(chain, chain[1:]):
                lead.setdefault(b, []).append(a)
            for spot in chain[1:-1]:
                places[spot[1]].append(spot)
    row = {}
    for spots in places:
        # Each stands near what leads to it; the order of the pieces decides the rest.
        spots.sort(key=lambda s: sum(row[a] for a in lead.get(s, ())) / len(lead[s]) if s in lead else 0)
        row.update((s, i) for i, s in enumerate(spots))
    for i, x in enumerate(links):
        x["through"] = [] if x["back"] else [(c, row[i, c]) for c in range(column[x["from"]] + 1, column[x["to"]])]
    return {"nodes": {k: (column[k], row[k]) for k in members}, "links": links, "columns": width, "rows": max(map(len, places), default=0)}


# ---------------------------------------------------------------- checks

def _loops(keys, edges):
    """Groups of keys that lead back to themselves (Tarjan, without recursion)."""
    number, low, on, stack, out = {}, {}, set(), [], []
    for root in keys:
        if root in number:
            continue
        work = [(root, iter(edges.get(root, ())))]
        number[root] = low[root] = len(number)
        stack.append(root)
        on.add(root)
        while work:
            key, following = work[-1]
            step = next(following, None)
            if step is None:
                work.pop()
                if work:
                    low[work[-1][0]] = min(low[work[-1][0]], low[key])
                if low[key] == number[key]:
                    group = []
                    while True:
                        last = stack.pop()
                        on.discard(last)
                        group.append(last)
                        if last == key:
                            break
                    if len(group) > 1 or key in edges.get(key, ()):
                        out.append([k for k in keys if k in group])
            elif step not in number:
                number[step] = low[step] = len(number)
                stack.append(step)
                on.add(step)
                work.append((step, iter(edges.get(step, ()))))
            elif step in on:
                low[key] = min(low[key], number[step])
    return out


def _plain_words(text):
    return "".join(c for c in text.casefold() if c.isalnum())


def _place_words(place, title):
    """The ways a DLC folder or mod is written: its folder, its title, and for an official DLC its usual names."""
    out = {_plain_words(place), _plain_words(re.sub(r"^[0-9]+_", "", place)), _plain_words(title)}
    for ending, words in DLC_WORDS.items():
        if place.casefold().endswith(ending):
            out.update(map(_plain_words, words))
    return {word for word in out if len(word) > 1}


def _check_places(plan, active, places, add):
    """The DLCs and mods written under "needs", and those the pieces take game records from, against the registered ones."""
    there = {place: _place_words(place, title) for place, title in places["names"].items()}
    typed = [part.strip() for part in re.split(r"[,;\n]", plan["target"]) if _plain_words(part)]
    match = lambda part: {place for place, words in there.items() if any(w in _plain_words(part) or _plain_words(part) in w for w in words)}
    named = {part: match(part) for part in typed}
    for part, found in named.items():
        if not found:
            add("warning", "place_missing", (), part)
    said, wanted = set().union(*named.values()) if named else set(), {}
    for p in active:
        owners = places["only_in"].get(TYPE_BY_ID[p["type"]].known, {}).get(p["data_id"].strip(), ()) if p["intent"] != "new" else ()
        if owners and not said & set(owners):
            wanted.setdefault(tuple(owners), []).append(p["key"])
    for owners, keys in wanted.items():
        add("warning", "place_not_named", keys, " / ".join(places["names"].get(o) or o for o in owners))


def check(plan, known=None, outputs=None, places=None):
    """{"ok", "findings", "counts"}. ``known`` = {ID group: IDs} of the registered sources, ``outputs`` =
    {piece key: bool} whether the linked mod can still be opened, ``places`` = ``creation.places``; None = not looked at."""
    plan = normal(plan)
    findings, pieces = [], {p["key"]: p for p in plan["pieces"]}
    active = [p for p in plan["pieces"] if p["progress"] != "excluded"]
    keys = [p["key"] for p in active]

    def add(level, code, items=(), detail=""):
        findings.append({"level": level, "code": code, "pieces": [k for k in items], "detail": detail})

    if not plan["title"].strip():
        add("warning", "no_title")
    if not active:
        add("warning", "no_pieces")
    unnamed = [p["key"] for p in active if not p["name"].strip() and not p["data_id"].strip()]
    if unnamed:
        add("warning", "unnamed", unnamed)

    # -- one record listed twice, and IDs against the registered sources
    seen, unchecked = {}, set()
    for p in active:
        found, data_id = TYPE_BY_ID[p["type"]], p["data_id"].strip()
        if not data_id:
            if found.domain and p["intent"] != "new":
                add("warning", "which_record", [p["key"]])
            continue
        seen.setdefault((found.known or found.type_id, data_id.casefold()), []).append(p["key"])
        ids = (known or {}).get(found.known) if found.known else None
        if not ids:
            unchecked.add(p["key"])
        elif p["intent"] == "new" and p["output"] is None and data_id.casefold() in {i.casefold() for i in ids}:
            add("warning", "id_exists", [p["key"]], data_id)
        elif p["intent"] != "new" and data_id not in ids:
            add("error", "id_missing", [p["key"]], data_id)
    for (_, data_id), same in seen.items():
        if len(same) > 1:
            add("warning", "repeated", same, data_id)
    if unchecked:
        add("info", "ids_unchecked", [k for k in keys if k in unchecked])

    if places is not None:
        _check_places(plan, active, places, add)
    elif plan["target"].strip():
        add("info", "places_unchecked")

    # -- what the game can do and what has been made
    for state in (*OUT_OF_DATA, "unknown"):
        some = [p["key"] for p in active if p["support"] == state]
        if some:
            add("info" if state == "unknown" else "warning", "support_" + state, some)
    claimed = [p["key"] for p in active if p["progress"] == "made" and p["support"] in OUT_OF_DATA]
    if claimed:
        add("error", "made_unsupported", claimed)
    empty = [p["key"] for p in active if p["progress"] == "made" and p["output"] is None and p["intent"] != "keep" and TYPE_BY_ID[p["type"]].route]
    if empty:
        add("warning", "made_without_output", empty)
    gone = [p["key"] for p in active if p["output"] is not None and (outputs or {}).get(p["key"]) is False]
    if gone:
        add("error", "output_gone", gone)

    # -- needs
    needs = {}
    for x in plan["links"]:
        if x["kind"] == "needs" and x["from"] in keys:
            needs.setdefault(x["from"], []).append(x["to"])
    for loop in _loops(keys, needs):
        add("error", "needs_loop", loop)
    for key, wanted in needs.items():
        missing = [k for k in dict.fromkeys(wanted) if not _present(pieces[k])]
        if missing:
            # A mod that holds a piece without what it needs must not be put together.
            add("error" if pieces[key]["output"] is not None else "warning", "needs_missing", [key, *missing])

    # -- the course of the story or campaign, on paper only
    flow = [x for x in plan["links"] if x["kind"] in FLOW and x["from"] in keys and x["to"] in keys]
    if flow:
        after = {}
        for x in flow:
            after.setdefault(x["from"], []).append(x["to"])
        members = [k for k in keys if any(k in (x["from"], x["to"]) for x in flow)]
        entered = {x["to"] for x in flow}
        starts = [k for k in members if k not in entered]
        reached, queue = set(starts), list(starts)
        while queue:
            for step in after.get(queue.pop(), ()):
                if step not in reached:
                    reached.add(step)
                    queue.append(step)
        if not starts:
            add("warning", "no_start", members)
        elif len(starts) > 1:
            add("info", "many_starts", starts)
        lost = [k for k in members if k not in reached]
        if starts and lost:
            add("warning", "unreachable", lost)
        for loop in _loops(members, after):
            add("info", "loop", loop)
        ends = [k for k in members if k not in after]
        add("info" if ends else "warning", "ends" if ends else "no_end", ends)
        for key in members:
            out = [x for x in flow if x["from"] == key]
            bare = [x["to"] for x in out if not x["condition"].strip() and x["kind"] in ("next", "choice")]
            if len(out) > 1 and bare:
                add("warning", "branch_without_condition", [key, *dict.fromkeys(bare)])
            kinds = {x["kind"] for x in out}
            if len(kinds & {"success", "fail"}) == 1:
                add("info", "one_outcome", [key])
        alone = [p["key"] for p in active if p["type"] in ("scene", "state") and p["key"] not in members]
        if alone:
            add("warning", "not_linked", alone)
        add("info", "paper_only")

    stale = [p["key"] for p in active if review_state(plan, p) == "stale"]
    if stale:
        add("warning", "review_again", stale)
    return {"ok": not any(f["level"] == "error" for f in findings), "findings": findings, "counts": counts(plan)}


def _present(piece):
    """The piece is there for others to use: in the game already, or inside a linked mod."""
    return piece["progress"] != "excluded" and (piece["intent"] == "keep" or piece["output"] is not None or
                                                 not TYPE_BY_ID[piece["type"]].route and piece["progress"] == "made")


def counts(plan):
    """Each state counted on its own: finished editing is not reviewed, and neither is tested in the game."""
    active = [p for p in plan["pieces"] if p["progress"] != "excluded"]
    return {"all": len(plan["pieces"]), "active": len(active), "excluded": len(plan["pieces"]) - len(active),
            "made": sum(p["progress"] == "made" for p in active), "output": sum(p["output"] is not None for p in active),
            "reviewed": sum(review_state(plan, p) == "done" for p in active),
            "domains": {d: sum(TYPE_BY_ID[p["type"]].domain == d for p in active) for d in DOMAINS}}


# ---------------------------------------------------------------- text for another person or an outside AI

def brief(plan, words):
    """The plan as text. ``words(key, **values)`` gives the wording. No folder or saved-copy names are included."""
    plan = normal(plan)
    names = {p["key"]: p["name"].strip() or p["data_id"].strip() or words("t." + p["type"]) for p in plan["pieces"]}
    out = [f"# {plan['title'].strip() or words('untitled')}", f"{words('kind')}: {words('k.' + plan['kind'])}"]
    out += [f"{words(k)}: {plan[k].strip()}" for k in ("target", "goal", "setting") if plan[k].strip()]
    out += ["", f"## {words('pieces')}"]
    for p in plan["pieces"]:
        if p["progress"] == "excluded":
            continue
        ident = f" ({p['data_id'].strip()})" if p["data_id"].strip() and p["data_id"].strip() != names[p["key"]] else ""
        out.append(f"- [{words('t.' + p['type'])}] {names[p['key']]}{ident} · {words('i.' + p['intent'])} · {words('p.' + p['progress'])} · {words('s.' + p['support'])}")
        out += [f"  {line}" for line in p["note"].strip().splitlines()]
    if plan["links"]:
        out += ["", f"## {words('links')}"]
        out += [f"- {names[x['from']]} → {words('l.' + x['kind'])} → {names[x['to']]}" + (f" ({x['condition'].strip()})" if x["condition"].strip() else "")
                for x in plan["links"]]
    return "\n".join((*out, "", words("brief_rules"), ""))
