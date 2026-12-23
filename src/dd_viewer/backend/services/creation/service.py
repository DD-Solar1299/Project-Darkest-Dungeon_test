"""Commands of System & Overhaul Creation: one implementation for the screen, API and MCP.

``CreationService`` keeps plans in app data and stores finished mods as saved Workspace copies, which
Data Files > Export Mod checks and writes out. ``CreationReader`` is the index side (MODULE_READ).
"""
from pathlib import Path
from uuid import UUID, uuid4

from dd_viewer.backend.services.common.codex_drafts import CodexDraftService
from dd_viewer.backend.services.creation import plans, recipes
from dd_viewer.backend.services.hamlet.tables import read_tables
from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
from dd_viewer.backend.settings.creation_plan_storage import CreationPlanStorage, PlanChanged
from dd_viewer.backend.settings.workspace_save_storage import SavedProject, now
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.errors import ErrorCategory, ErrorCode, ErrorInfo, Severity
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files


class CreationService:
    def __init__(self, storage=None, saves=None):
        self.storage = storage or CreationPlanStorage()
        self.saves = saves
        self.builder = ModBuilderService(saves)

    # -- plans
    new_plan = staticmethod(plans.new_plan)
    new_piece = staticmethod(plans.new_piece)
    brief = staticmethod(plans.brief)
    review_mark = staticmethod(plans.review_mark)
    review_state = staticmethod(plans.review_state)

    def plans(self):
        found, broken = self.storage.list()
        return {"plans": list(found), "unreadable": list(broken)}

    def get_plan(self, plan_id, revision=None):
        return self.storage.get(plan_id, revision)

    def revisions(self, plan_id):
        return list(self.storage.revisions(plan_id))

    def save_plan(self, plan):
        try:
            return {"plan": self.storage.save(plan), "refused": None}
        except PlanChanged:
            return {"plan": None, "refused": "plan_changed"}
        except plans.PlanError:
            return {"plan": None, "refused": "bad_plan"}
        except (OSError, ValueError):
            return {"plan": None, "refused": "not_saved"}

    def check(self, plan, known=None):
        return plans.check(plan, known, self._outputs(plan))

    def _outputs(self, plan):
        there = {r["id"] for r in self.saved_copies()}
        return {p["key"]: p["output"]["id"] in there if p["output"]["kind"] == "saved" else Path(p["output"]["path"]).is_dir()
                for p in plan["pieces"] if p["output"] is not None}

    def saved_copies(self):
        return self.builder.saved_copies()

    # -- system recipes
    start = staticmethod(recipes.start)
    pieces_for = staticmethod(recipes.pieces_for)

    def build(self, recipe, mod_id, title, values, rows, known=None):
        return recipes.build(recipe, mod_id, title, values, rows, known)

    def save_mod(self, recipe, mod_id, title, values, rows, known=None):
        """approved_write into the app's own saved copies."""
        made = self.build(recipe, mod_id, title, values, rows, known)
        if not made["ok"]:
            return {"built": made, "workspace_id": None, "refused": "plan_has_errors"}
        if self.saves is None or not self.saves.persistent:
            return {"built": made, "workspace_id": None, "refused": "no_app_data"}
        try:
            files = validated_files([WorkspaceFile(uuid4(), f["path"], f["content"].encode()) for f in made["files"]])
            project = SavedProject(uuid4(), 0, now(), files)
            self.saves.save(project)
        except (OSError, ValueError):
            return {"built": made, "workspace_id": None, "refused": "not_saved"}
        return {"built": made, "workspace_id": str(project.workspace_id), "refused": None}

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
    """``creation.ids``: IDs in the registered sources by group. ``creation.plans``: saved plans with their checks."""

    def __init__(self, store, storage=None):
        self._store, self._storage = store, storage
        self._drafts = CodexDraftService(store)
        self._kept = (None, None)

    def read(self, query, *, allowed_sources, scopes=(), cancelled=lambda: False):
        if query.scope == "creation.ids":
            key = (self._store.revision, tuple(allowed_sources))
            if self._kept[0] != key:
                ids = self._ids(allowed_sources, cancelled)
                if cancelled():
                    return Result(ResultStatus.CANCELLED)
                self._kept = key, ids
            return Result(ResultStatus.OK, self._kept[1])
        if query.scope == "creation.plans":
            found, broken = (self._storage or CreationPlanStorage()).list()
            return Result(ResultStatus.OK, {"plans": [{**{k: p[k] for k in ("id", "revision", "saved_at", "kind", "title")},
                "counts": plans.counts(p)} for p in found], "unreadable": list(broken)})
        return Result(ResultStatus.ERROR, errors=(ErrorInfo(ErrorCode.UNSUPPORTED, ErrorCategory.INTERNAL, Severity.ERROR, "alpha.creation.failed"),))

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


def create(store):
    from dd_viewer.modules import app_context
    return CreationReader(store, CreationPlanStorage(app_context().app_root))


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


COMMANDS = {
    "creation.ids": {"access": "read", "summary": "Record IDs in the registered sources, by kind"},
    "creation.plans": {"access": "read", "summary": "Saved creation plans with progress counts"},
    **{f"mod.creation.{name}": {"handler": _command(name), "access": access} for name, access in (
        ("check", "read"), ("build", "read"), ("combine", "read"),
        ("save_plan", "approved_write"), ("save_mod", "approved_write"), ("save_combined", "approved_write"))},
}
