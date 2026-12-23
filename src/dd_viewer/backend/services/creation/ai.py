"""Requests to an outside AI and its answers.

The program calls no AI. It writes a request as text; the person copies it out (or opens it to a
connected program, which can only read it) and pastes the answer in. An answer becomes a list of
candidates; only the ones the person accepts change the plan, and nothing here writes a mod.
"""
from hashlib import sha256
import json
import re
from uuid import UUID, uuid4

from dd_viewer.backend.services.creation.plans import PlanError, review_mark
from dd_viewer.shared.models.creation import AI_KINDS, DECISIONS, LINK_KINDS, MAX_LINE, MAX_PIECES, MAX_TEXT, RECIPE_BY_ID, TYPE_BY_ID

SCHEMA = 1
MAX_REPLY, MAX_CANDIDATES = 400_000, 300
FIELDS = {"piece": ("type", "name", "data_id", "note"), "update": ("target", "name", "note"),
          "line": ("target", "speaker", "language", "situation", "text"), "remark": ("target", "text"),
          "link": ("from", "to", "relation", "condition"), "system": ("recipe", "values", "rows")}
# What an answer to each kind of request may hold.
MAX_CHOICES = 200                            # records of the registered data named in one request
ALLOWED = {"ideas": ("piece", "link"), "fill": ("update",), "lines": ("line",), "review": ("remark",), "system": ("system",)}
_TOKENS = re.compile(r"\{colour_start\|[^{}|]+\}|\{colour_end\}")


def new_request(plan, kind, targets, instruction, terms, words, recipe="", samples=None):
    """A request about ``targets`` (piece keys). ``words(key)`` gives the wording of the text."""
    marks = {k: review_mark(plan, k) for k in targets}
    request = {"schema": SCHEMA, "id": str(uuid4()), "revision": 0, "saved_at": "", "plan_id": plan["id"], "kind": kind, "targets": marks,
               "instruction": instruction, "terms": terms, "recipe": recipe if kind == "system" else "", "text": "", "open": False, "replies": []}
    request["text"] = text(request, plan, words, samples)
    return normal(request)


def normal(request):
    """The request with its form checked. Raises PlanError."""
    try:
        keys = {"schema", "id", "revision", "saved_at", "plan_id", "kind", "targets", "instruction", "terms", "recipe", "text", "open", "replies"}
        if set(request) != keys or request["schema"] != SCHEMA or request["kind"] not in AI_KINDS or type(request["open"]) is not bool:
            raise PlanError("request")
        if request["kind"] == "system" and request["recipe"] not in RECIPE_BY_ID:
            raise PlanError("recipe")
        texts = ("saved_at", "instruction", "terms", "text")
        if not all(isinstance(request[k], str) and len(request[k]) <= MAX_REPLY for k in texts):
            raise PlanError("text")
        if not all(isinstance(k, str) and isinstance(v, str) for k, v in request["targets"].items()):
            raise PlanError("targets")
        replies = []
        for reply in request["replies"]:
            items = []
            for c in reply["items"]:
                if c["kind"] not in FIELDS or c["decision"] not in DECISIONS or type(c["applied"]) is not bool:
                    raise PlanError("candidate")
                items.append({"kind": c["kind"], "data": {k: c["data"][k] for k in FIELDS[c["kind"]]}, "decision": c["decision"], "applied": c["applied"],
                              "key": str(c.get("key", ""))})
            replies.append({"digest": str(reply["digest"]), "dropped": [str(x) for x in reply["dropped"]], "items": items})
        return {**request, "id": str(UUID(request["id"])), "plan_id": str(UUID(request["plan_id"])), "revision": int(request["revision"]),
                "targets": dict(request["targets"]), "replies": replies}
    except (KeyError, TypeError, AttributeError, ValueError) as error:
        raise error if isinstance(error, PlanError) else PlanError(str(error)) from error


# ---------------------------------------------------------------- the text that goes out

def text(request, plan, words, samples=None):
    """Only the plan's own wording: no folder, saved copy, account or file name goes out."""
    names = {p["key"]: p for p in plan["pieces"]}
    kind = request["kind"]
    out = [words("ai.head." + kind), "", words("ai.rules"), ""]
    out += [f"{words(k)}: {plan[k].strip()}" for k in ("title", "target", "goal", "setting") if plan[k].strip()]
    out.append(f"{words('kind')}: {words('k.' + plan['kind'])}")
    if request["instruction"].strip():
        out += ["", f"## {words('ai.instruction')}", request["instruction"].strip()]
    if request["terms"].strip():
        out += ["", f"## {words('ai.terms')}", request["terms"].strip()]
    if request["targets"]:
        out += ["", f"## {words('ai.targets')}"]
        for key in request["targets"]:
            p = names[key]
            out.append(json.dumps({"target": key, "type": p["type"], "name": p["name"], "data_id": p["data_id"], "intent": p["intent"],
                                   "note": p["note"]}, ensure_ascii=False))
        links = [x for x in plan["links"] if x["from"] in request["targets"] and x["to"] in request["targets"]]
        out += [json.dumps({"from": x["from"], "relation": x["kind"], "to": x["to"], "condition": x["condition"]}, ensure_ascii=False) for x in links]
    out += ["", f"## {words('ai.format')}", json.dumps(_example(request, samples), ensure_ascii=False, indent=1)]
    if kind == "ideas":
        out += [f"type: {', '.join(TYPE_BY_ID)}", f"relation: {', '.join(LINK_KINDS)}"]
    if kind == "system":
        recipe = RECIPE_BY_ID[request["recipe"]]
        for title, forms in (("values", recipe.fields), ("rows", recipe.columns)):
            for f in forms:
                choices = f.choices if f.kind == "choice" else tuple((samples or {}).get(f.choices[0], ()))[:MAX_CHOICES] if f.kind == "sample" else ()
                out.append(f"{title}.{f.key}: {words('c.' + f.key)} · {words('ai.type.' + f.kind)}" + (f" ({', '.join(choices)})" if choices else ""))
        out.append(words("ai.row_count").format(low=recipe.min_rows, high=recipe.max_rows))
    return "\n".join(out) + "\n"


def _example(request, samples):
    first = next(iter(request["targets"]), "")
    if request["kind"] == "system":
        recipe = RECIPE_BY_ID[request["recipe"]]
        item = {"kind": "system", "recipe": recipe.recipe_id, "values": {f.key: f.default for f in recipe.fields}, "rows": [{c.key: c.default for c in recipe.columns}]}
        items = [item]
    elif request["kind"] == "ideas":
        items = [{"kind": "piece", "ref": "a", "type": "trinket", "name": "", "data_id": "", "note": ""},
                 {"kind": "link", "from": first or "a", "relation": "needs", "to": "a", "condition": ""}]
    else:
        items = [{"kind": k, **{f: first if f == "target" else "koreana" if f == "language" else "" for f in FIELDS[k]}} for k in ALLOWED[request["kind"]]]
    return {"request_id": request["id"], "items": items}


# ---------------------------------------------------------------- the answer that comes in

def _json(raw):
    """The one JSON object of an answer, also inside a code block or between sentences."""
    start = raw.find("{")
    while start >= 0:
        try:
            value, _ = json.JSONDecoder().raw_decode(raw[start:])
            if isinstance(value, dict) and "items" in value:
                return value
        except (ValueError, RecursionError):
            pass
        start = raw.find("{", start + 1)
        if start > MAX_REPLY:
            break
    return None


def read_reply(request, raw):
    """{"request": with the answer added, "refused"}. Nothing in the plan changes."""
    if len(raw) > MAX_REPLY:
        return {"request": None, "refused": "reply_too_long"}
    value = _json(raw) if raw.count("{") < 5000 else None
    if value is None or not isinstance(value["items"], list):
        return {"request": None, "refused": "reply_no_json"}
    if value.get("request_id") != request["id"]:
        return {"request": None, "refused": "reply_other_request"}
    digest = sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    if any(r["digest"] == digest for r in request["replies"]):
        return {"request": None, "refused": "reply_again"}
    items, dropped, refs = [], [], {}
    for i, item in enumerate(value["items"][:MAX_CANDIDATES], 1):
        kind = item.get("kind") if isinstance(item, dict) else None
        if kind not in ALLOWED[request["kind"]]:
            dropped.append(f"{i}: kind")
            continue
        data = {k: item.get(k, "") for k in FIELDS[kind]}
        wrong = _wrong(kind, data, request)
        if wrong:
            dropped.append(f"{i}: {wrong}")
            continue
        if kind == "piece" and isinstance(item.get("ref"), str) and item["ref"]:
            refs[item["ref"]] = f"#{len(items)}"
        items.append({"kind": kind, "data": data, "decision": "open", "applied": False, "key": ""})
    if len(value["items"]) > MAX_CANDIDATES:
        dropped.append(f"> {MAX_CANDIDATES}")
    for c in items:                 # links between new pieces point at the candidate, "#<number>"
        if c["kind"] == "link":
            c["data"].update({end: refs.get(c["data"][end], c["data"][end]) for end in ("from", "to")})
    return {"request": normal({**request, "replies": [*request["replies"], {"digest": digest, "dropped": dropped, "items": items}]}), "refused": None}


def _wrong(kind, data, request):
    if kind == "system":
        recipe = RECIPE_BY_ID[request["recipe"]]
        if data["recipe"] != request["recipe"]:
            return "recipe"
        if not isinstance(data["values"], dict) or not isinstance(data["rows"], list) or not all(isinstance(r, dict) for r in data["rows"]):
            return "rows"
        if len(data["rows"]) > recipe.max_rows or not data["rows"]:
            return "rows"
        unknown = set(data["values"]) - {f.key for f in recipe.fields} | {k for r in data["rows"] for k in r} - {c.key for c in recipe.columns}
        return ", ".join(sorted(map(str, unknown))[:5]) if unknown else ""
    for key, value in data.items():
        if not isinstance(value, str) or len(value) > (MAX_TEXT if key in ("note", "text") else MAX_LINE):
            return key
    if "target" in data and data["target"] not in request["targets"]:
        return "target"
    if kind == "piece" and data["type"] not in TYPE_BY_ID:
        return "type"
    if kind == "link" and data["relation"] not in LINK_KINDS:
        return "relation"
    if kind in ("line", "remark") and not data["text"].strip():
        return "text"
    return ""


def terms(request):
    """((word, wanted wording), ...) from lines such as ``Hamlet = 영지``; a line without = must stay as it is."""
    out = []
    for line in request["terms"].splitlines():
        word, sign, wanted = line.partition("=")
        if word.strip():
            out.append((word.strip(), wanted.strip() if sign else word.strip()))
    return out


def review(request, plan, build, known=None):
    """[[findings of candidate]] of the last answer, and the targets it left out. ``build(data)`` checks a system form."""
    if not request["replies"]:
        return {"items": [], "missing": []}
    items = request["replies"][-1]["items"]
    pieces = {p["key"]: p for p in plan["pieces"]}
    ids = {k: {i.casefold() for i in v} for k, v in (known or {}).items()}
    out, seen = [], {}
    for i, c in enumerate(items):
        data, found = c["data"], []
        add = lambda level, code, detail="": found.append({"level": level, "code": code, "detail": detail})
        if "target" in data:
            if data["target"] not in pieces:
                add("error", "target_gone")
            elif request["targets"][data["target"]] != review_mark(plan, data["target"]) and not c["applied"]:
                add("warning", "target_changed")
        if c["kind"] == "piece":
            group = TYPE_BY_ID[data["type"]].known
            if data["data_id"] and data["data_id"].casefold() in ids.get(group, ()):
                add("warning", "id_exists", data["data_id"])
            name = (data["type"], data["name"].strip().casefold())
            if name in {(p["type"], p["name"].strip().casefold()) for p in plan["pieces"]} and not c["applied"]:
                add("warning", "same_name", data["name"])
            add("info", "ai_guess")
        if c["kind"] == "link":
            for end in ("from", "to"):
                if data[end].startswith("#"):
                    if items[int(data[end][1:])]["decision"] != "accepted":
                        add("warning", "link_needs_piece")
                elif data[end] not in pieces:
                    add("error", "target_gone", data[end])
        if c["kind"] == "system":
            found += [f for f in build(data)["findings"] if f["level"] != "info"]
        mark = json.dumps([c["kind"], data], ensure_ascii=False, sort_keys=True)
        if mark in seen:
            add("warning", "twice", str(seen[mark] + 1))
        seen.setdefault(mark, i)
        words = " ".join(data[k] for k in ("name", "note", "text") if k in data)
        tokens = _TOKENS.findall(words)
        if sum(t.startswith("{colour_start") for t in tokens) != tokens.count("{colour_end}"):
            add("error", "colour_marks")
        for word, wanted in terms(request):
            if word != wanted and word in words and wanted not in words:
                add("warning", "term", f"{word} = {wanted}")
        if c["kind"] == "line":
            add("info", "when_unknown")
        out.append(found)
    answered = {c["data"].get("target") for c in items}
    missing = [k for k in request["targets"] if k not in answered] if request["kind"] in ("fill", "lines") else []
    return {"items": out, "missing": missing}


def decide(request, index, decision):
    """The request with one candidate of the last answer accepted, rejected or held."""
    if decision not in DECISIONS:
        raise PlanError("decision")
    request = json.loads(json.dumps(request))
    item = request["replies"][-1]["items"][index]
    if not item["applied"]:
        item["decision"] = decision
    return normal(request)


def apply(request, plan, blocked=()):
    """{"plan", "request", "systems", "count"}: accepted candidates put into a copy of the plan. ``blocked`` = candidate
    numbers with an error. The plan is not saved; a system form is only handed back to be opened."""
    plan, request = json.loads(json.dumps(plan)), json.loads(json.dumps(request))
    items = request["replies"][-1]["items"] if request["replies"] else []
    pieces, made, systems, count = {p["key"]: p for p in plan["pieces"]}, {}, [], 0
    for i, c in enumerate(items):
        if c["applied"] and c["kind"] == "piece":
            made[f"#{i}"] = c["key"] if c["key"] in pieces else None
    for i, c in sorted(enumerate(items), key=lambda x: x[1]["kind"] == "link"):
        data = c["data"]
        if c["decision"] != "accepted" or c["applied"] or i in blocked:
            continue
        if c["kind"] == "piece":
            if len(plan["pieces"]) >= MAX_PIECES:
                continue
            key = uuid4().hex[:8]
            made[f"#{i}"] = c["key"] = key
            plan["pieces"].append({"key": key, **data, "intent": "new", "progress": "idea", "support": "unknown", "output": None, "reviewed": ""})
        elif c["kind"] == "link":
            ends = [made.get(data[e]) if data[e].startswith("#") else data[e] if data[e] in pieces else None for e in ("from", "to")]
            if None in ends:
                continue
            plan["links"].append({"from": ends[0], "to": ends[1], "kind": data["relation"], "condition": data["condition"]})
        elif c["kind"] == "system":
            systems.append(data)
        else:
            piece = pieces.get(data["target"])
            if piece is None:
                continue
            new = data["note"] if c["kind"] == "update" else data["text"]
            if c["kind"] == "line":
                new = " · ".join(x for x in (data["speaker"], data["language"], data["situation"]) if x.strip()) + ": " + new
            note = "\n".join(x for x in (piece["note"].rstrip(), new.strip()) if x)       # what the person wrote stays
            if len(note) > MAX_TEXT:
                continue
            piece["note"] = note
            if c["kind"] == "update" and data["name"].strip() and not piece["name"].strip():
                piece["name"] = data["name"].strip()
        c["applied"] = True
        count += 1
    return {"plan": plan, "request": normal(request), "systems": systems, "count": count}
