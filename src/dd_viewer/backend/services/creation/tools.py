"""Own tools: saved system forms put one after another, with a few inputs left open.

A tool holds data only. It runs nothing by itself: ``run`` fills the open inputs and gives the forms
to the same recipes the screen uses. An imported or changed tool counts as not reviewed.
"""
from hashlib import sha256
import json
from uuid import UUID, uuid4

from dd_viewer.backend.services.creation import recipes
from dd_viewer.backend.services.creation.plans import PlanError
from dd_viewer.shared.models.creation import MAX_LINE, MAX_TEXT, RECIPE_BY_ID

SCHEMA = 1
MAX_STEPS, MAX_INPUTS, MAX_FILE = 8, 60, 500_000
_KEYS = {"schema", "id", "revision", "saved_at", "name", "purpose", "steps", "inputs", "reviewed"}


def new_tool(name="", purpose=""):
    return normal({"schema": SCHEMA, "id": str(uuid4()), "revision": 0, "saved_at": "", "name": name, "purpose": purpose, "steps": [],
                   "inputs": [], "reviewed": ""})


def normal(tool):
    """The tool with its form checked. Raises PlanError."""
    try:
        if set(tool) != _KEYS or tool["schema"] != SCHEMA or len(tool["steps"]) > MAX_STEPS or len(tool["inputs"]) > MAX_INPUTS:
            raise PlanError("tool")
        if not all(isinstance(tool[k], str) for k in ("name", "purpose", "saved_at", "reviewed")) or len(tool["name"]) > MAX_LINE or len(tool["purpose"]) > MAX_TEXT:
            raise PlanError("text")
        steps = []
        for s in tool["steps"]:
            if set(s) != {"recipe", "form", "values", "rows"} or not isinstance(s["recipe"], str) or not isinstance(s["form"], str) or len(s["rows"]) > 50:
                raise PlanError("step")
            for part in (s["values"], *s["rows"]):
                if not all(isinstance(k, str) and isinstance(v, (str, int, float)) for k, v in part.items()):
                    raise PlanError("value")
            steps.append({**s, "values": dict(s["values"]), "rows": [dict(r) for r in s["rows"]]})
        inputs = [{"step": int(x["step"]), "row": int(x["row"]), "key": str(x["key"]), "label": str(x["label"])[:MAX_LINE]} for x in tool["inputs"]]
        for x in inputs:
            if x["key"] not in _place({"steps": steps}, x):
                raise PlanError("input")
        if len({(x["step"], x["row"], x["key"]) for x in inputs}) != len(inputs):
            raise PlanError("input")
        return {**tool, "id": str(UUID(tool["id"])), "revision": int(tool["revision"]), "steps": steps, "inputs": inputs}
    except (KeyError, IndexError, TypeError, AttributeError, ValueError) as error:
        raise error if isinstance(error, PlanError) else PlanError(str(error)) from error


def _place(tool, item):
    """The dict an input belongs to: a row, or the values of its step (row -1)."""
    if item["step"] < 0 or item["row"] < -1:
        raise PlanError("input")
    step = tool["steps"][item["step"]]
    return step["values"] if item["row"] == -1 else step["rows"][item["row"]]


def signature(recipe_id):
    """Changes when a form gets other fields, so a tool made for the old form is looked at again."""
    recipe = RECIPE_BY_ID.get(recipe_id)
    return "" if recipe is None else sha256(repr((recipe.fields, recipe.columns)).encode()).hexdigest()[:16]


def step(recipe_id, values, rows):
    return {"recipe": recipe_id, "form": signature(recipe_id), "values": dict(values), "rows": [dict(r) for r in rows]}


def digest(tool):
    """What a review stands for: everything the tool does, not its number or save time."""
    raw = json.dumps([tool[k] for k in ("name", "purpose", "steps", "inputs")], ensure_ascii=False, sort_keys=True)
    return sha256(raw.encode()).hexdigest()


def check(tool):
    """[{level, code, detail}] about the definition; the values are checked by ``run``."""
    out = []
    add = lambda level, code, detail="": out.append({"level": level, "code": code, "detail": detail})
    if not tool["name"].strip():
        add("error", "tool_name")
    if not tool["steps"]:
        add("error", "tool_steps")
    for i, s in enumerate(tool["steps"], 1):
        if s["recipe"] not in RECIPE_BY_ID:
            add("error", "no_recipe", f"{i}: {s['recipe']}")
        elif s["form"] != signature(s["recipe"]):
            add("error", "tool_old_form", str(i))
    if tool["steps"] and not tool["inputs"]:
        add("info", "tool_no_inputs")
    if tool["reviewed"] != digest(tool):
        add("warning", "tool_unreviewed")
    return out


def run(tool, mod_id, title, answers, known=None, samples=None):
    """The files of all steps as one mod, in the form ``recipes.build`` gives. Writes nothing.

    ``answers`` = one value per open input. Step 2 and later use ``<mod_id>_<number>`` for their names."""
    findings = check(tool)
    filled = json.loads(json.dumps(tool["steps"]))
    for item, answer in zip(tool["inputs"], answers):
        _place({"steps": filled}, item)[item["key"]] = answer
    files, resources, made = {}, [], []
    if not any(f["level"] == "error" for f in findings):
        for i, s in enumerate(filled, 1):
            built = recipes.build(s["recipe"], mod_id if i == 1 or not isinstance(mod_id, str) else f"{mod_id}_{i}", title, s["values"], s["rows"], known, samples)
            mark = f"[{i}] " if len(filled) > 1 else ""
            findings += [{**f, "detail": mark + f["detail"] if f["detail"] else mark.strip()} for f in built["findings"]]
            for f in built["files"]:
                files.setdefault(f["path"], f)         # every step brings the same project.xml
            resources += built["resources"]
            made += built["made"]
    ok = bool(files) and not any(f["level"] == "error" for f in findings)
    return {"ok": ok, "files": list(files.values()) if ok else [], "resources": resources, "findings": findings, "made": made if ok else []}


def export_text(tool):
    """The definition as text for a file. It holds no paths, results or review."""
    return json.dumps({"dd_viewer_creation_tool": SCHEMA, **{k: tool[k] for k in ("name", "purpose", "steps", "inputs")}}, ensure_ascii=False, indent=2) + "\n"


def import_text(raw):
    """{"tool", "refused"}: a new, not reviewed tool. Importing runs and saves nothing."""
    try:
        value = json.loads(raw) if len(raw) <= MAX_FILE else None
        if not isinstance(value, dict) or value.pop("dd_viewer_creation_tool", None) != SCHEMA or set(value) != {"name", "purpose", "steps", "inputs"}:
            raise PlanError("file")
        return {"tool": normal({**new_tool(), **value}), "refused": None}
    except (ValueError, RecursionError):
        return {"tool": None, "refused": "tool_file"}
