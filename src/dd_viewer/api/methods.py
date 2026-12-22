"""Public method table. ReadOperation names stay internal; only these names are API.

Tier 1 = external read, tier 2 = separate permission, tier 3 = preview only
(apply requires approval in the app), tier 4 = never exposed.
"""
from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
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
    query = Query("GLOBAL", _text(p, "language"), text=p.get("text"), filters=_filters(p), page_request=_page(p, cursor))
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
    Method("mod.hero_template.catalog", 1, local=_hero_template("catalog", ())),
    Method("mod.hero_template.check_id", 1, local=_hero_template("check_id", ("hero_id",))),
    # Tier 2: only when the user allows extended access in the app settings.
    Method("ui.open", 2),
    Method("file.read", 2, _file_read),
    Method("loc.files", 2, _loc_files),
    Method("loc.diagnose", 2, _loc_diagnose),
    # Read files from folders the caller names (game folder, mod folder): extended access only.
    Method("mod.hero_template.plan", 2, local=_hero_template(
        "plan", ("hero_id", "game", "base", "components", "mod_title", "display_name"))),
    Method("mod.hero_template.check", 2, local=_hero_template("check", ("hero_id", "folder", "game"))),
)}
