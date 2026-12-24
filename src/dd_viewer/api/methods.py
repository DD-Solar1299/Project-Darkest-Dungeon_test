"""Public method table. ReadOperation names stay internal; only these names are API.

Tier 1 = external read, tier 2 = separate permission, tier 3 = preview only
(apply requires approval in the app), tier 4 = never exposed.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
import json
from typing import Any

from dd_viewer.api.codec import _int, file_ref, record_ref
from dd_viewer.shared.contracts.query import PageCursor, PageRequest, Query
from dd_viewer.shared.contracts.read_session import SOURCE_TYPES, ReadCommand, ReadOperation
from dd_viewer.shared.models.identity import SourceType

MAX_PAGE = 200


class InvalidParams(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class Method:
    name: str
    tier: int
    build: Callable[[Mapping[str, Any], Callable[[Any], PageCursor | None]], ReadCommand] | None = None
    # Synchronous, read-only service call that needs no read session (JSON-able return value).
    local: Callable[[Mapping[str, Any]], Any] | None = None
    summary: str | None = None
    # A local call that reads whole folders: runs outside the UI thread.
    slow: bool = False


def _text(p: Mapping[str, Any], key: str, default: str | None = None, *, limit: int = 256) -> str:
    value = p.get(key, default)
    if not isinstance(value, str) or not value.strip() or len(value) > limit:
        raise InvalidParams(f"{key} must be non-empty text")
    return value


def _types(p: Mapping[str, Any]) -> tuple[SourceType, ...]:
    raw = p.get("source_types")
    if raw is None:
        return SOURCE_TYPES
    if not isinstance(raw, list):
        raise InvalidParams("source_types must be a list")
    types = tuple(SourceType(t) for t in raw)
    if any(t not in SOURCE_TYPES for t in types) or len(set(types)) != len(types):
        raise InvalidParams("unsupported or duplicate source type")
    return types


def _page(p: Mapping[str, Any], cursor: Callable[[Any], PageCursor | None]) -> PageRequest:
    page = p.get("page") or {}
    if not isinstance(page, Mapping):
        raise InvalidParams("page must be an object")
    limit = page.get("limit", 50)
    if type(limit) is not int or not 1 <= limit <= MAX_PAGE:
        raise InvalidParams(f"page.limit must be 1..{MAX_PAGE}")
    return PageRequest(limit, cursor(page.get("cursor")))


def _filters(p: Mapping[str, Any]) -> Mapping[str, Any]:
    filters = p.get("filters") or {}
    if not isinstance(filters, Mapping):
        raise InvalidParams("filters must be an object")
    return filters


def _search(p, cursor):
    # Like the app's own search box: ids and the names shown in the game, unless the caller picks one field.
    query = Query("GLOBAL", _text(p, "language"), text=p.get("text"), filters={"field": "all", **_filters(p)}, page_request=_page(p, cursor))
    return ReadCommand(ReadOperation.SEARCH, query=query, source_types=_types(p))


def _list(p, cursor):
    sort = p.get("sort") or []
    if not isinstance(sort, list):
        raise InvalidParams("sort must be a list")
    query = Query(_text(p, "scope", limit=64), _text(p, "language"), text=p.get("text"), filters=_filters(p),
                  sort=tuple(sort), page_request=_page(p, cursor))
    return ReadCommand(ReadOperation.VIEW_LIST, query=query, source_types=_types(p))


def _revision(p) -> int | None:
    value = p.get("index_revision")
    return None if value is None else _int(value, "index_revision")


def _get(p, cursor):
    return ReadCommand(ReadOperation.DETAIL, record_ref=record_ref(p.get("record_ref")),
                       expected_index_revision=_revision(p), source_types=_types(p))


def _hero(op: ReadOperation):
    def build(p, cursor):
        revision = _revision(p)
        if revision is None:
            raise InvalidParams("index_revision required")
        reference = p.get("reference_language")
        return ReadCommand(op, record_ref=record_ref(p.get("record_ref")), expected_index_revision=revision,
                           hero_language=_text(p, "language", limit=64),
                           hero_reference_language=None if reference is None else _text(p, "reference_language", limit=64),
                           source_types=_types(p))
    return build


def _skins(p, cursor):
    revision = _revision(p)
    if revision is None:
        raise InvalidParams("index_revision required")
    return ReadCommand(ReadOperation.HERO_SKINS, record_ref=record_ref(p.get("record_ref")),
                       expected_index_revision=revision, source_types=_types(p))


def _one_type(p) -> tuple[SourceType, ...]:
    kind = SourceType(_text(p, "source_type", limit=32))
    if kind not in SOURCE_TYPES:
        raise InvalidParams("unsupported source type")
    return (kind,)


def _uuid(p, key):
    from uuid import UUID
    return UUID(_text(p, key, limit=64))


def _file_read(p, cursor):
    revision = _revision(p)
    if revision is None:
        raise InvalidParams("index_revision required")
    ref = record_ref(p.get("record_ref"))
    return ReadCommand(ReadOperation.HERO_FILE, record_ref=ref, hero_file=file_ref(p.get("file_ref")),
                       expected_index_revision=revision, source_types=(ref.source,))


def _loc_files(p, cursor):
    return ReadCommand(ReadOperation.LOC_FILES, source_id=_uuid(p, "source_id"), source_types=_one_type(p))


def _loc_diagnose(p, cursor):
    revision = _revision(p)
    if revision is None:
        raise InvalidParams("index_revision required")
    return ReadCommand(ReadOperation.LOC_DIAGNOSE, source_id=_uuid(p, "source_id"), source_types=_one_type(p),
                       loc_file=file_ref(p.get("file_ref")), expected_index_revision=revision,
                       loc_source_language=_text(p, "source_language", limit=64),
                       loc_target_language=_text(p, "target_language", limit=64))


def _category(p) -> str:
    from dd_viewer.shared.models.catalog import CATEGORY_BY_ID
    category = _text(p, "category", limit=32)
    if category not in CATEGORY_BY_ID:
        raise InvalidParams(f"category must be one of {sorted(CATEGORY_BY_ID)}")
    return category


def _catalog_list(p, cursor):
    query = Query("catalog." + _category(p), _text(p, "language"), text=p.get("text"),
                  page_request=_page(p, cursor))
    return ReadCommand(ReadOperation.CATALOG_LIST, query=query, source_types=_types(p))


def _catalog_get(p, cursor):
    query = Query("catalog.detail", _text(p, "language"))
    return ReadCommand(ReadOperation.CATALOG_DETAIL, query=query, record_ref=record_ref(p.get("record_ref")),
                       expected_index_revision=_revision(p), source_types=_types(p))


def _translation(p, cursor):
    from uuid import UUID
    filters = {"source_language": p.get("source_language", "english")}
    for key in ("status", "offset"):
        if p.get(key) is not None:
            filters[key] = p[key]
    ids = p.get("source_ids")
    if ids is not None and not isinstance(ids, list):
        raise InvalidParams("source_ids must be a list")
    query = Query("translation", _text(p, "language", limit=64), text=p.get("text"), filters=filters,
                  source_filter=None if ids is None else tuple(UUID(i) for i in ids),
                  page_request=PageRequest(_limit(p)))
    return ReadCommand(ReadOperation.TRANSLATION_TABLE, query=query, source_types=_types(p))


def _loc_resolve(p, cursor):
    from uuid import UUID
    keys, ids = p.get("keys"), p.get("source_ids")
    if not isinstance(keys, list) or not keys or any(not isinstance(k, str) for k in keys):
        raise InvalidParams("keys must be a list of localization keys")
    if ids is not None and not isinstance(ids, list):
        raise InvalidParams("source_ids must be a list")
    query = Query("translation", _text(p, "language", limit=64),
                  filters={"keys": tuple(keys), "fallback_language": p.get("fallback_language")},
                  source_filter=None if ids is None else tuple(UUID(i) for i in ids))
    return ReadCommand(ReadOperation.TRANSLATION_TABLE, query=query, source_types=_types(p))


def _limit(p) -> int:
    limit = p.get("limit", 200)
    if type(limit) is not int or not 1 <= limit <= MAX_PAGE:
        raise InvalidParams(f"limit must be 1..{MAX_PAGE}")
    return limit


def _hero_template(name: str, allowed: tuple[str, ...]):
    """mod.hero_template read commands (PR 8). ``write`` is never exposed: it needs approval in the app."""
    def call(p):
        unknown = set(p) - set(allowed)
        if unknown:
            raise InvalidParams(f"unexpected arguments: {sorted(unknown)}")
        from dd_viewer.backend.services.modding.hero_template_io import COMMANDS, HeroTemplateService
        spec = COMMANDS["mod.hero_template." + name]
        if spec["access"] != "read":
            raise InvalidParams("not a read command")
        return spec["handler"](HeroTemplateService(), **dict(p))
    return call


def _mod_builder():
    from dd_viewer.backend.services.modding.mod_builder import ModBuilderService
    from dd_viewer.modules import app_context
    return ModBuilderService(app_context().workspace_saves())


def _dlc():
    from dd_viewer.modules._dlc_setup import create_service
    return create_service()


def _overwrite():
    from dd_viewer.modules._overwrite_setup import create_service
    return create_service()


def _br_convert():
    from dd_viewer.modules._br_convert_setup import create_service
    return create_service()


def _br_compat():
    from dd_viewer.modules._br_convert_setup import create_compat_service
    return create_compat_service()


def _dll_edit():
    from dd_viewer.modules._dll_edit_setup import create_service
    return create_service()


def _creation():
    from dd_viewer.backend.services.creation.service import CreationService
    from dd_viewer.modules import app_context
    context = app_context()
    return CreationService(saves=context.workspace_saves(), app_root=context.app_root)


def _saved_plan(service, p):
    """``plan_id`` (from creation.plans) stands for the whole saved plan."""
    if "plan_id" not in p:
        return p
    if "plan" in p:
        raise InvalidParams("give plan or plan_id, not both")
    plan = service.get_plan(str(_uuid(p, "plan_id")))
    if plan is None:
        raise InvalidParams("no saved plan with this plan_id")
    return {**{k: v for k, v in p.items() if k != "plan_id"}, "plan": plan}


def _samples(service, p):
    """``samples`` as creation.samples returns them: {"effect": {name: line}, "quest": {id: {"text", "texts"}}}."""
    samples = p.get("samples")
    if samples is None:
        return p
    try:
        effects, quests = samples.get("effect") or {}, samples.get("quest") or {}
        good = (all(isinstance(line, str) and line.startswith("effect:") for line in effects.values())
                and all(isinstance(json.loads(q["text"]), dict) and all(len(t) == 3 and all(isinstance(x, str) for x in t) for t in q["texts"])
                        for q in quests.values()))
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        good = False
    if not good:
        raise InvalidParams("samples must be records from creation.samples")
    return p


def _saved_tool(service, p):
    """``tool_id`` (from mod.creation.tool_list) stands for the whole saved tool. No answers = the values saved in it."""
    p = dict(_samples(service, p))
    tool = service.tools.get(str(_uuid(p, "tool_id")))
    if tool is None:
        raise InvalidParams("no saved tool with this tool_id")
    del p["tool_id"]
    answers = p.setdefault("answers", [])
    if not isinstance(answers, list) or any(not isinstance(a, (str, int, float)) for a in answers) or len(answers) not in (0, len(tool["inputs"])):
        raise InvalidParams(f"answers must hold one value for each of the tool's {len(tool['inputs'])} inputs, in order")
    return {**p, "tool": tool}


def _cut(value: Any, rows: int) -> Any:
    """Shorten long lists of a plan; ``cut`` says how many rows each one really has."""
    if not isinstance(value, Mapping):
        return value
    out, cut = {}, {}
    for key, item in value.items():
        if isinstance(item, (list, tuple)) and len(item) > rows:
            cut[key], item = len(item), item[:rows]
        out[key] = item
    if cut:
        out["cut"] = cut
    return out


def _folder_command(name: str, module: str, factory: Callable[[], Any], allowed: tuple[str, ...],
                    prepare: Callable[[Any, dict], dict] = lambda service, p: p):
    """A read command of a folder-based mod tool (its COMMANDS table). Writing stays in the app."""
    def call(p):
        unknown = set(p) - set(allowed) - {"max_rows"}
        if unknown:
            raise InvalidParams(f"unexpected arguments: {sorted(unknown)}")
        rows = p.get("max_rows", 200)
        if type(rows) is not int or not 1 <= rows <= 5000:
            raise InvalidParams("max_rows must be 1..5000")
        from importlib import import_module
        spec = import_module("dd_viewer.backend.services." + module).COMMANDS[name]
        if spec["access"] != "read":
            raise InvalidParams("not a read command")
        try:
            service = factory()
            data = spec["handler"](service, **prepare(service, {k: v for k, v in p.items() if k != "max_rows"}))
        except InvalidParams:
            raise
        except ValueError as exc:
            reason = getattr(exc, "reason", None)  # the tool's own refusal, e.g. "empty_mod"
            if not isinstance(reason, str):
                raise
            return {"refused": reason, "detail": getattr(exc, "detail", "")}
        data = _cut(data, rows)
        if isinstance(data, dict) and isinstance(data.get("plan"), Mapping):
            data["plan"] = _cut(data["plan"], rows)
            if isinstance(data["plan"].get("options"), Mapping):  # lists of IDs to choose from
                data["plan"]["options"] = _cut(data["plan"]["options"], rows)
        return data
    return call


# Screen-module reads that return raw file bytes or raw source text for mod editing stay in the app.
MODULE_EXCLUDED = frozenset({"monster.image", "monster.settings", "dungeon.image", "dungeon.settings", "curio.source",
                             "codex.record"})


def _module_read(scope: str):
    def build(p, cursor):
        sort = p.get("sort") or []
        if not isinstance(sort, list):
            raise InvalidParams("sort must be a list")
        page = _page(p, cursor) if p.get("page") is not None else None
        ids = p.get("source_ids")
        if ids is not None and not isinstance(ids, list):
            raise InvalidParams("source_ids must be a list")
        from uuid import UUID
        query = Query(scope, _text(p, "language", "english", limit=64), text=p.get("text"), filters=_filters(p),
                      sort=tuple(sort), page_request=page,
                      source_filter=None if ids is None else tuple(UUID(i) for i in ids))
        return ReadCommand(ReadOperation.MODULE_READ, query=query, source_types=_types(p))
    return build


def module_methods() -> tuple[Method, ...]:
    """Read commands that screen modules declare in their service's COMMANDS table (access "read")."""
    from importlib import import_module
    from dd_viewer.modules import modules
    found = []
    for module in modules():
        if not module.read_scope:
            continue
        commands = getattr(import_module(module.service.split(":")[0]), "COMMANDS", None) or {}
        for scope, spec in commands.items():
            if (spec.get("access") == "read" and scope not in MODULE_EXCLUDED
                    and (scope == module.read_scope or scope.startswith(module.read_scope + "."))):
                found.append(Method(scope, spec.get("tier", 1), _module_read(scope), summary=spec.get("summary")))
    return tuple(sorted(found, key=lambda m: m.name))


METHODS: dict[str, Method] = {m.name: m for m in (
    Method("session.hello", 1),
    Method("system.capabilities", 1),
    Method("system.status", 1),
    Method("source.list", 1, lambda p, c: ReadCommand(ReadOperation.LIST)),
    Method("data.search", 1, _search),
    Method("data.list", 1, _list),
    Method("data.get", 1, _get),
    Method("hero.get", 1, _hero(ReadOperation.HERO_DETAIL)),
    Method("hero.build", 1, _hero(ReadOperation.HERO_BUILD)),
    Method("hero.codex", 1, _hero(ReadOperation.HERO_CODEX)),
    Method("hero.skins", 1, _skins),
    Method("catalog.list", 1, _catalog_list),
    Method("catalog.get", 1, _catalog_get),
    Method("translation.table", 1, _translation),
    Method("loc.resolve", 1, _loc_resolve),
    Method("mod.hero_template.catalog", 1, local=_hero_template("catalog", ())),
    Method("mod.hero_template.check_id", 1, local=_hero_template("check_id", ("hero_id",))),
    # Tier 2: only when the user allows extended access in the app settings.
    Method("ui.open", 2),
    Method("file.read", 2, _file_read),
    Method("loc.files", 2, _loc_files),
    Method("loc.diagnose", 2, _loc_diagnose),
    # Read files from folders the caller names (game folder, mod folder): extended access only.
    Method("mod.hero_template.plan", 2, local=_hero_template(
        "plan", ("hero_id", "game", "base", "components", "mod_title", "display_name")), slow=True),
    Method("mod.hero_template.check", 2, local=_hero_template("check", ("hero_id", "folder", "game")), slow=True),
    *(Method(name, 2, local=_folder_command(name, module, factory, allowed), slow=True)
      for name, module, factory, allowed in (
        ("mod.builder.saved_copies", "modding.mod_builder", _mod_builder, ()),
        ("mod.builder.inspect_all", "modding.mod_builder", _mod_builder, ("sources",)),
        ("mod.builder.plan", "modding.mod_builder", _mod_builder,
         ("mods", "game", "mode", "title", "keep_base", "numeric", "choices", "excluded")),
        ("mod.dlc.inspect", "modding.dlc_package", _dlc, ("source",)),
        ("mod.dlc.plan", "modding.dlc_package", _dlc,
         ("source", "features", "name", "number", "title", "title_en", "details", "details_en", "game")),
        ("mod.overwrite.plan", "modding.overwrite_package", _overwrite, ("source", "game", "kind", "title", "mods")),
        ("mod.overwrite.status", "modding.overwrite_package", _overwrite, ("folder", "game")),
        ("mod.br.plan", "modding.br_convert", _br_convert, ("source", "br", "dd1", "title", "choices", "borrow_art")),
        ("mod.br.check", "modding.br_compat", _br_compat, ("content", "br", "dd1")),
        ("mod.br.missing", "modding.br_compat", _br_compat, ("br", "dd1")),
        ("mod.br.supplement_plan", "modding.br_compat", _br_compat, ("picks", "br", "dd1", "test")),
        *((f"mod.dll.{command}", "modding.dll_edit", _dll_edit, allowed) for command, allowed in (
            ("find_dlls", ("folders", "game")), ("inspect", ("source", "game")), ("texts", ("source", "text", "sentences")),
            ("find_value", ("source", "kind", "value")), ("edit", ("source", "change")), ("compare", ("source", "changed")),
            ("read_list", ("path", "source")), ("plan", ("source", "edits", "game")))),
    )),
    *(Method(name, 2, local=_folder_command(name, "creation.service", _creation, allowed, prepare), slow=True)
      for name, allowed, prepare in (
        ("mod.creation.build", ("recipe", "mod_id", "title", "values", "rows", "known", "samples"), _samples),
        ("mod.creation.tool_list", (), _samples),
        ("mod.creation.run_tool", ("tool_id", "mod_id", "title", "answers", "known", "samples"), _saved_tool),
        ("mod.creation.check", ("plan", "plan_id", "known"), _saved_plan),
        ("mod.creation.combine", ("plan", "plan_id", "title", "game", "known"), _saved_plan))),
)}
for _method in module_methods():
    METHODS.setdefault(_method.name, _method)
