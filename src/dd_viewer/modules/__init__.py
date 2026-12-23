"""Screen modules: register a screen without editing shared files.

A screen module is one file ``dd_viewer/modules/<name>.py`` that defines ``MODULE = ScreenModule(...)``.
The app discovers every file in this package at start and merges what each declares:

- ``groups``     new sidebar groups (e.g. a new "data analysis" group).
- ``routes``     new routes (``ModuleRoute``) or existing route ids (``"monster.viewer"``) to enable.
- ``moved``      ``(old route id, dd1:// address)`` of menus that became a part of a screen (this module's
                 or another one's, which then builds the panel). The old id stays a valid name for that part:
                 its own address parameters are passed on to the new address.
- ``panel``      ``"package.module:Class"`` built as ``Class(shell, bridge)``. The panel has
                 ``translate()``, ``show_route(route)`` and, when it accepts address parameters,
                 ``open_params(route, params)``. Optional: ``route_opened()`` (the route was opened by name,
                 not by back or forward) and ``page_route()`` (id of the part on screen). One panel may serve several routes. A module route
                 wins over the shared catalog screen for the same route (e.g. ``curio.list``).
- ``address_params`` parameter names accepted in ``dd1://<route>?…`` for this module's routes.
- ``read_scope`` + ``service``: ``ReadOperation.MODULE_READ`` with ``Query.scope`` equal to
                 ``read_scope`` or starting with ``read_scope + "."`` is sent to
                 ``factory(store).read(query, allowed_sources=ids, scopes=SourceScopes, cancelled=fn)``
                 which returns a ``Result``. The factory is ``"package.module:factory"``.
- ``app_context()`` gives panels and factories the app data folder, protected folders and the
                 saved-Workspace storage (``app_context().workspace_saves()``).
- ``strings``    a JSON file next to the module file: ``{"ko": {...}, "en": {...}}``. Keys start with
                 ``"alpha.<module_id>."``; other UI languages use
                 ``frontend/Languages/More`` and then English. Menu names are the key ``menu.<id>`` there.
- ``categories`` extra shared-catalog categories as plain dicts (CatalogCategory fields), served by
                 ``catalog_provider`` = ``"package.module:factory"`` → object with ``list``, ``find`` and
                 ``detail`` like ``CatalogService``.
- ``catalog_sections`` ``"package.module:function"`` called as
                 ``function(category_id, ref, snapshot, allowed, language, store)`` → extra
                 ``CatalogSection``s appended to an existing catalog detail.

Module files hold data only (strings, tuples, dicts), so importing them is cheap and they do not
import the frontend or backend.
"""
from dataclasses import dataclass, field
from functools import lru_cache
from importlib import import_module
from importlib.resources import files
import json
import pkgutil
import re

_ID = re.compile(r"^[a-z][a-z0-9_]{0,31}$")
_ROUTE = re.compile(r"^[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)?$")


@dataclass(frozen=True, slots=True)
class ModuleGroup:
    group_id: str
    ko: str
    en: str
    icon: str = "folder"
    after: str | None = None      # existing group id to place this group after; None = at the end


@dataclass(frozen=True, slots=True)
class ModuleRoute:
    route_id: str                 # "<group>.<child>"
    ko: str
    en: str


@dataclass(frozen=True, slots=True)
class ScreenModule:
    module_id: str
    routes: tuple = ()            # ModuleRoute (new) or str (existing route id to enable)
    groups: tuple = ()
    moved: tuple = ()             # (old route id, address): no menu any more, the address opens instead
    panel: str | None = None
    address_params: frozenset = frozenset()
    read_scope: str | None = None
    service: str | None = None
    strings: str | None = None
    categories: tuple = ()
    catalog_provider: str | None = None
    catalog_sections: str | None = None
    package: str = field(default="", compare=False)   # filled in by discovery

    @property
    def route_ids(self):
        return tuple(r.route_id if isinstance(r, ModuleRoute) else r for r in self.routes)

    def validate(self):
        if not _ID.match(self.module_id):
            raise ValueError(f"module id {self.module_id!r}")
        for r in self.route_ids:
            if not isinstance(r, str) or not _ROUTE.match(r):
                raise ValueError(f"module {self.module_id}: route {r!r}")
        for g in self.groups:
            if not isinstance(g, ModuleGroup) or not _ID.match(g.group_id):
                raise ValueError(f"module {self.module_id}: group {g!r}")
        for ref in (self.panel, self.service, self.catalog_provider, self.catalog_sections):
            if ref is not None and (not isinstance(ref, str) or ref.count(":") != 1):
                raise ValueError(f"module {self.module_id}: reference {ref!r} must be 'package.module:name'")
        if (self.read_scope is None) != (self.service is None):
            raise ValueError(f"module {self.module_id}: read_scope and service go together")
        if self.read_scope is not None and not _ID.match(self.read_scope):
            raise ValueError(f"module {self.module_id}: read_scope {self.read_scope!r}")
        if bool(self.categories) != bool(self.catalog_provider):
            raise ValueError(f"module {self.module_id}: categories and catalog_provider go together")
        return self


@dataclass(frozen=True, slots=True)
class AppContext:
    """What the composition root knows and modules may need (e.g. saved Workspace copies)."""
    app_root: object = None            # Path of the app data folder, or None (memory only)
    protected_roots: tuple = ()        # folders the app must never write (program, game, ...)

    def workspace_saves(self):
        """The same saved-Workspace storage the Export screen uses."""
        from dd_viewer.bootstrap import _workspace_saves
        return _workspace_saves(self.app_root)


_CONTEXT = [AppContext()]


def set_app_context(context):
    _CONTEXT[0] = context


def app_context():
    """Call from a module's panel or service factory: app data folder, protected folders, saves."""
    return _CONTEXT[0]


def load(reference):
    """'package.module:name' → object (imported on first use)."""
    module, name = reference.split(":")
    return getattr(import_module(module), name)


def _collect(package_name):
    package = import_module(package_name)
    found = []
    for info in sorted(pkgutil.iter_modules(package.__path__), key=lambda i: i.name):
        if info.name.startswith("_"):
            continue
        value = getattr(import_module(f"{package_name}.{info.name}"), "MODULE", None)
        if isinstance(value, ScreenModule):
            found.append(value.validate())
    ids, routes, scopes = set(), {}, {}
    for m in found:
        if m.module_id in ids:
            raise ValueError(f"duplicate module id {m.module_id!r}")
        ids.add(m.module_id)
        if m.panel:
            for r in m.route_ids:
                if r in routes:
                    raise ValueError(f"route {r!r} claimed by {routes[r]} and {m.module_id}")
                routes[r] = m.module_id
        if m.read_scope:
            if m.read_scope in scopes:
                raise ValueError(f"read scope {m.read_scope!r} claimed twice")
            scopes[m.read_scope] = m.module_id
    return tuple(found)


@lru_cache(maxsize=1)
def modules():
    """All screen modules in this package, sorted by file name."""
    return _collect(__name__)


@lru_cache(maxsize=4)
def strings(language):
    """Merged module UI strings for one UI language ('ko' or 'en'; others → {})."""
    out = {}
    for m in modules():
        if not m.strings:
            continue
        data = json.loads(files(__name__).joinpath(m.strings).read_text(encoding="utf-8"))
        table = data.get(language) or {}
        prefix = f"alpha.{m.module_id}."
        for key, value in table.items():
            if not key.startswith(prefix) or not isinstance(value, str) or not value:
                raise ValueError(f"module {m.module_id}: string key {key!r} must start with {prefix!r}")
            out[key] = value
    return out


def menu_names(language):
    """``menu.<id>`` → name of every module group and new route, so that language files can translate them."""
    return {f"menu.{getattr(item, 'group_id', None) or item.route_id}": getattr(item, language)
            for m in modules() for item in (*m.groups, *m.routes) if not isinstance(item, str)}


def module_for_scope(scope):
    if not isinstance(scope, str):
        return None
    head = scope.split(".", 1)[0]
    return next((m for m in modules() if m.read_scope == head), None)
