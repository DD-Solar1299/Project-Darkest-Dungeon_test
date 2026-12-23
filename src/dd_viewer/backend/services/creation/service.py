"""Commands of System & Overhaul Creation: one implementation for the screen, API and MCP.

``CreationService`` keeps plans in app data and stores finished mods as saved Workspace copies, which
Data Files > Export Mod checks and writes out. ``CreationReader`` is the index side (MODULE_READ).
"""
from base64 import b64decode
import json
from pathlib import Path
import re
from html import unescape
from uuid import UUID, uuid4

from dd_viewer.backend.services.common.codex_drafts import CodexDraftService
from dd_viewer.backend.services.creation import ai, plans, recipes, tools
from dd_viewer.backend.services.common.dungeon import parse_entry
from dd_viewer.backend.services.hamlet.tables import plain, read_tables
from dd_viewer.backend.services.modding.codex_template import darkest_line
from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage, PlanChanged
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
from dd_viewer.backend.settings.work_history import note_kind
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.creation import SPECIAL_EFFECTS
from dd_viewer.shared.models.home_overview import CREATED
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.parsed import FileKind, ParseStatus
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

DLC_FOLDER = re.compile(r"dlc/([0-9]+_[^/]+)/")
_TITLE = re.compile(r"<Title>\s*(.*?)\s*</Title>", re.S)
HERO_INFO = re.compile(r"(?:^|/)heroes/([^/]+)/\1\.info\.darkest$")


def _mod_title(root):
    """The title in a registered mod's project.xml, "" when there is none."""
    try:
        with open(root / "project.xml", "rb") as file:
            found = _TITLE.search(file.read(1 << 20).decode("utf-8", "replace"))
    except OSError:
        return ""
    return unescape(found[1].removeprefix("<![CDATA[").removesuffix("]]>")) if found else ""


class CreationService:
    def __init__(self, storage=None, saves=None, app_root=None, protected=()):
        self.protected = tuple(protected)   # folders no file is ever written into
        self.storage = storage or CreationPlanStorage(app_root)
        self.requests = CreationPlanStorage(app_root, "ai", ai.normal)
        self.tools = CreationPlanStorage(app_root, "tools", tools.normal)
        self.saves = saves
        self.builder = ModBuilderService(saves)

    # -- plans
    new_plan = staticmethod(plans.new_plan)
    new_piece = staticmethod(plans.new_piece)
    brief = staticmethod(plans.brief)
    review_mark = staticmethod(plans.review_mark)
    review_state = staticmethod(plans.review_state)
    flow_layout = staticmethod(plans.flow_layout)

    def plans(self):
        found, broken = self.storage.list()
        return {"plans": list(found), "unreadable": list(broken)}

    def get_plan(self, plan_id, revision=None):
        return self.storage.get(plan_id, revision)

    def revisions(self, plan_id):
        return list(self.storage.revisions(plan_id))

    def save_plan(self, plan):
        return self._save(self.storage, plan)

    @staticmethod
    def _save(storage, record):
        try:
            return {"plan": storage.save(record), "refused": None}
        except PlanChanged:
            return {"plan": None, "refused": "plan_changed"}
        except plans.PlanError:
            return {"plan": None, "refused": "bad_plan"}
        except (OSError, ValueError):
            return {"plan": None, "refused": "not_saved"}

    def check(self, plan, known=None, places=None):
        return plans.check(plan, known, self._outputs(plan), places)

    def _outputs(self, plan):
        there = {r["id"] for r in self.saved_copies()}
        return {p["key"]: p["output"]["id"] in there if p["output"]["kind"] == "saved" else Path(p["output"]["path"]).is_dir()
                for p in plan["pieces"] if p["output"] is not None}

    def saved_copies(self):
        return self.builder.saved_copies()

    # -- system recipes
    start = staticmethod(recipes.start)
    pieces_for = staticmethod(recipes.pieces_for)

    def build(self, recipe, mod_id, title, values, rows, known=None, samples=None):
        return recipes.build(recipe, mod_id, title, values, rows, known, samples)

    def save_mod(self, recipe, mod_id, title, values, rows, known=None, samples=None):
        """approved_write into the app's own saved copies."""
        return self._store_mod(self.build(recipe, mod_id, title, values, rows, known, samples))

    def _store_mod(self, made):
        if not made["ok"]:
            return {"built": made, "workspace_id": None, "refused": "plan_has_errors"}
        if self.saves is None or not self.saves.persistent:
            return {"built": made, "workspace_id": None, "refused": "no_app_data"}
        try:
            files = validated_files([WorkspaceFile(uuid4(), f["path"], b64decode(f["data"]) if "data" in f else f["content"].encode()) for f in made["files"]])
            project = SavedProject(uuid4(), 0, now(), files)
            self.saves.save(project)
            note_kind(self.saves, project.workspace_id, CREATED)
        except (OSError, ValueError):
            return {"built": made, "workspace_id": None, "refused": "not_saved"}
        return {"built": made, "workspace_id": str(project.workspace_id), "refused": None}

    # -- requests to an outside AI: the person copies the text out and pastes the answer in
    new_request = staticmethod(ai.new_request)
    request_text = staticmethod(ai.text)
    read_reply = staticmethod(ai.read_reply)
    decide = staticmethod(ai.decide)
    apply_accepted = staticmethod(ai.apply)

    @staticmethod
    def review_reply(request, plan, known=None, samples=None):
        """Findings of every candidate of the last answer; a system form goes through the same checks as a typed one."""
        return ai.review(request, plan, lambda d: recipes.build(d["recipe"], "ai_check", "", d["values"], d["rows"], known, samples), known)

    def ai_requests(self, plan_id):
        return [r for r in self.requests.list()[0] if r["plan_id"] == plan_id]

    def save_request(self, request):
        return self._save(self.requests, request)

    # -- own tools: saved forms with a few open inputs
    new_tool = staticmethod(tools.new_tool)
    tool_step = staticmethod(tools.step)
    check_tool = staticmethod(tools.check)
    tool_digest = staticmethod(tools.digest)
    export_tool = staticmethod(tools.export_text)
    import_tool = staticmethod(tools.import_text)
    run_tool = staticmethod(tools.run)

    def write_tool(self, tool, path, folders=()):
        """The definition as a file outside the program, game and registered (``folders``) folders."""
        target = Path(path).resolve()
        if any(target.is_relative_to(Path(folder).resolve()) for folder in (*self.protected, *folders)):
            return {"path": None, "refused": "protected_folder"}
        try:
            target.write_text(tools.export_text(tool), encoding="utf-8")
        except OSError:
            return {"path": None, "refused": "not_written"}
        return {"path": str(target), "refused": None}

    def tool_list(self):
        found, broken = self.tools.list()
        return {"tools": list(found), "unreadable": list(broken)}

    def save_tool(self, tool):
        return self._save(self.tools, tool)

    def save_tool_mod(self, tool, mod_id, title, answers, known=None, samples=None):
        """approved_write into the app's own saved copies; only for a tool the person has reviewed as it is."""
        made = tools.run(tool, mod_id, title, answers, known, samples)
        if tool["reviewed"] != tools.digest(tool):
            return {"built": made, "workspace_id": None, "refused": "tool_not_reviewed"}
        return self._store_mod(made)

    # -- one mod from the finished pieces
    def combine(self, plan, title=None, game=None, known=None):
        """What the mod made from the linked outputs would hold. Earlier pieces win where files overlap."""
        checked = self.check(plan, known)
        if not checked["ok"]:
            return {"plan": None, "refused": "plan_has_errors", "detail": ""}
        sources = self._sources(plan)
        if not sources:
            return {"plan": None, "refused": "no_outputs", "detail": ""}
        try:
            return self.builder.plan(sources, game=game, mode="whole", title=self._title(plan, title))
        except OSError as error:
            return {"plan": None, "refused": "unreadable", "detail": error.__class__.__name__}

    def save_combined(self, plan, digest, title=None, game=None, known=None):
        """approved_write into the app's own saved copies. ``digest`` is the previewed one."""
        if not self.check(plan, known)["ok"]:
            return {"workspace_id": None, "refused": "plan_has_errors", "detail": ""}
        try:
            return self.builder.save(self._sources(plan), digest, game=game, mode="whole", title=self._title(plan, title))
        except OSError as error:
            return {"workspace_id": None, "refused": "unreadable", "detail": error.__class__.__name__}

    @staticmethod
    def _title(plan, title):
        return (title or plan["title"]).strip() or "Overhaul"

    @staticmethod
    def _sources(plan):
        out = []
        for p in plan["pieces"]:
            if p["output"] is not None and p["progress"] != "excluded" and p["output"] not in out:
                out.append(p["output"])
        return out


class CreationReader:
    """``creation.ids``: IDs in the registered sources by group. ``creation.places``: the DLCs and mods they
    come from. ``creation.plans``: saved plans with their checks.
    ``creation.samples``: records the forms can start from. ``creation.requests``: requests opened to outside programs."""

    def __init__(self, store, storage=None, requests=None):
        self._store, self._storage, self._requests = store, storage, requests
        self._samples_kept = (None, None)
        self._drafts = CodexDraftService(store)
        self._kept = self._places_kept = (None, None)

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        if query.scope == "creation.ids":
            key = (self._store.revision, tuple(allowed_sources))
            if self._kept[0] != key:
                ids = self._ids(allowed_sources, cancelled)
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                self._kept = key, ids
            return Result(ResultStatus.OK, self._kept[1])
        if query.scope == "creation.samples":
            key = (self._store.revision, tuple(allowed_sources))
            if self._samples_kept[0] != key:
                samples = self._samples(allowed_sources, scopes, cancelled)
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                self._samples_kept = key, samples
            return Result(ResultStatus.OK, self._chosen(self._samples_kept[1], query.filters))
        if query.scope == "creation.places":
            key = (self._store.revision, tuple(allowed_sources))
            if self._places_kept[0] != key:
                places = self._places(allowed_sources, scopes, cancelled)
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                self._places_kept = key, places
            return Result(ResultStatus.OK, self._places_kept[1])
        if query.scope == "creation.requests":
            found = [] if self._requests is None else self._requests.list()[0]
            return Result(ResultStatus.OK, {"requests": [{"id": r["id"], "kind": r["kind"], "text": r["text"]} for r in found if r["open"]]})
        if query.scope == "creation.plans":
            found, broken = (self._storage or CreationPlanStorage()).list()
            return Result(ResultStatus.OK, {"plans": [{**{k: p[k] for k in ("id", "revision", "saved_at", "kind", "title")},
                "counts": plans.counts(p)} for p in found], "unreadable": list(broken)})
        return Result(ResultStatus.ERROR, errors=(ErrorInfo(ErrorCode.UNSUPPORTED, ErrorCategory.INTERNAL, Severity.ERROR, "alpha.creation.failed"),))

    @staticmethod
    def _chosen(samples, filters):
        """``ids`` = only these records; ``names_only`` = the IDs of each group. The records are long, so API callers pick."""
        ids = filters.get("ids")
        if ids is not None:
            samples = {group: {i: r for i, r in records.items() if i in ids} for group, records in samples.items()}
        return {group: tuple(sorted(records)) for group, records in samples.items()} if filters.get("names_only") else samples

    def _ids(self, allowed, cancelled):
        out = {k: set(v) for k, v in self._drafts._known_ids(allowed)}
        for ref in (r for kind in ("monster", "dungeon", "curio") for r in self._store.list_refs(data_type=kind)):
            if ref.source_id in allowed:
                out.setdefault(ref.data_type, set()).add(ref.data_id)
        for source_id in allowed:
            if cancelled():
                break
            town = read_tables(self._store, source_id, cancelled)
            for group, entries in (("town_event", town.events), ("district", town.districts), ("building", town.buildings)):
                out.setdefault(group, set()).update(e.data_id for e in entries)
        return {k: tuple(sorted(v)) for k, v in out.items()}

    def _places(self, allowed, scopes, cancelled):
        """{"names": {DLC or mod folder: title}, "only_in": {ID group: {ID: (folders)}}}; IDs of the game itself are left out."""
        roots, names = {s.ref.source_id: s for s in scopes if s.ref.source_id in allowed}, {}
        for scope in roots.values():
            if scope.ref.source_type is SourceType.BASE_GAME:
                for entry in self._store.list_inventory(scope.ref.source_id):
                    if found := DLC_FOLDER.match(entry.ref.path):
                        names[found[1]] = ""
            else:
                names[scope.root.name] = _mod_title(scope.root)
        owners = {}
        for kind, group in (("quirk", "quirk"), ("disease", "quirk"), ("trinket", "trinket"), ("effect", "effect"), ("hero_class", "hero"),
                            ("monster", "monster"), ("curio", "curio"), ("dungeon", "dungeon")):
            for ref in self._store.list_refs(data_type=kind):
                if cancelled():
                    return {}
                scope = roots.get(ref.source_id)
                if scope is None:
                    continue
                place = scope.root.name
                if scope.ref.source_type is SourceType.BASE_GAME:
                    snapshot = self._store.get(ref)
                    found = snapshot and DLC_FOLDER.match(snapshot.related_files[0].path)
                    place = found[1] if found else None
                owners.setdefault(group, {}).setdefault(ref.data_id, set()).add(place)
        return {"names": names, "only_in": {group: {i: tuple(sorted(places)) for i, places in ids.items() if None not in places} for group, ids in owners.items()}}

    def _samples(self, allowed, scopes, cancelled):
        """{"effect": {name: line}, "quest": {id: {"text": JSON, "texts": [(language, key, text)]}}, "hero": {id: {"text", "path", "name"}},
        "hero_skill": {"hero/skill": {"name"}}}; the first source wins."""
        effects, quests, heroes, skills, labels = {}, {}, {}, {}, {}
        roots = {s.ref.source_id: s for s in scopes}
        for source_id in allowed:
            own = {}
            for entry in self._store.list_inventory(source_id):
                if cancelled():
                    return {}
                if entry.kind is FileKind.EFFECT or entry.ref.path.casefold().endswith(".effects.darkest"):
                    snapshot = self._store.file_snapshot(entry.ref)
                    for node in snapshot.parsed.nodes if snapshot and snapshot.parsed else ():
                        names = [f.name for f in node.fields]
                        if node.name != "effect" or not SPECIAL_EFFECTS.keys() & set(names) or len(set(names)) < len(names):
                            continue
                        name = next((v.value for f in node.fields if f.name == "name" for v in f.values), "")
                        if name:
                            effects.setdefault(name, darkest_line(node))
                elif found := HERO_INFO.search(entry.ref.path):
                    snapshot = self._store.file_snapshot(entry.ref)
                    nodes = snapshot.parsed.nodes if snapshot and snapshot.parsed and snapshot.parsed.status is ParseStatus.OK else ()
                    if nodes and found[1] not in heroes:
                        heroes[found[1]] = {"text": "".join(darkest_line(n) + "\n" for n in nodes), "path": entry.ref.path, "name": ""}
                        skills.update((f"{found[1]}/{v.value}", {"name": ""}) for n in nodes if n.name == "combat_skill"
                                      for f in n.fields if f.name == "id" for v in f.values)
                elif entry.ref.path.casefold().endswith("quest.plot_quests.json") and source_id in roots:
                    parsed = parse_entry(roots[source_id], entry)
                    data = plain(parsed.structured) if parsed.status is ParseStatus.OK else None
                    for quest in (data.get("plot_quests") if isinstance(data, dict) else None) or ():
                        if isinstance(quest, dict) and isinstance(quest.get("id"), str) and quest["id"] and quest["id"] not in quests:
                            own[quest["id"]] = quests[quest["id"]] = {"text": json.dumps(quest, ensure_ascii=False), "texts": []}
            if own or heroes:
                # The game's text keys for a quest hold its ID; the longest ID in a key is its owner.
                ids = sorted(own, key=len, reverse=True)
                for _, language, key, text in self._store.localization_rows(source_id, ("koreana", "english")):
                    if key.startswith(("hero_class_name_", "combat_skill_name_")) and (language == "koreana" or key not in labels):
                        labels[key] = text
                    owner = next((i for i in ids if i in key), None)
                    if owner:
                        own[owner]["texts"].append((language, key, text))
        for ident, hero in heroes.items():
            hero["name"] = labels.get("hero_class_name_" + ident, "")
        for ident, skill in skills.items():
            skill["name"] = labels.get("combat_skill_name_" + ident.replace("/", "_"), "")
        return {"effect": effects, "quest": quests, "hero": heroes, "hero_skill": skills}


def create(store):
    from dd_viewer.modules import app_context
    root = app_context().app_root
    return CreationReader(store, CreationPlanStorage(root), CreationPlanStorage(root, "ai", ai.normal))


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "creation.ids": {"access": "read", "summary": "Record IDs in the registered sources, by kind"},
    "creation.plans": {"access": "read", "summary": "Saved creation plans with progress counts"},
    "creation.samples": {"access": "read", "tier": 2,    # the records are original game text
                         "summary": "Special combat effects, plot quests, hero files and hero skills the combat, quests, map and modes forms can start from. "
                                    "filters: {\"names_only\": true} for IDs, {\"ids\": [...]} for the records to pass on as samples"},
    "creation.places": {"access": "read", "summary": "Registered DLC folders and mods, and the records that only they hold"},
    "creation.requests": {"access": "read", "summary": "Creation requests the user opened to outside AI programs"},
    **{f"mod.creation.{name}": {"handler": _command(name), "access": access} for name, access in (
        ("check", "read"), ("build", "read"), ("combine", "read"),
        ("save_plan", "approved_write"), ("save_mod", "approved_write"), ("save_combined", "approved_write"),
        ("tool_list", "read"), ("run_tool", "read"), ("save_request", "approved_write"), ("save_tool", "approved_write"), ("save_tool_mod", "approved_write"), ("write_tool", "approved_write"))},
}
