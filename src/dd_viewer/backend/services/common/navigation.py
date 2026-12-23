"""A09 pure route registry. No DB, filesystem, UI, or capability grant."""
from dataclasses import replace
from dd_viewer.shared.models.navigation import Route, RouteGroup, RouteResolution, RouteSupport
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.address import parse_address

# Stable internal candidate IDs; labels are separate UI-language resources.
# PLAN05-04 order is authoritative. Deferred categories are sidebar-only in V1.
def _group(key, ko, en, icon, children, deferred=False):
    support = RouteSupport.DEFERRED if deferred else RouteSupport.PENDING
    return RouteGroup(key,ko,en,icon,tuple(Route(key+"."+child,key,k,e,
        RouteSupport.PENDING if key+"."+child in _CATALOG_ROUTES else support) for child,k,e in children))


# Release scope (2026-12-21): the catalog screen serves these non-hero routes. The rest of
# each deferred group stays deferred until its own screen exists.
# The list comes from the catalog categories, so a new category needs no edit here.
from dd_viewer.shared.models.catalog import CATEGORY_BY_ROUTE as _CATALOG_BY_ROUTE
_CATALOG_ROUTES = frozenset(_CATALOG_BY_ROUTE)


_GROUPS = (
    _group("data","데이터 파일","Data Files","folder",(
        ("base","기본 게임","Base Game"),("local","로컬 모드","Local Mods"),
        ("steam","스팀 모드","Steam Workshop Mods"),("custom","사용자 모드","User Custom Mods"),
        ("workspace","작업 진행 모드","Workspace Copy"),("export","모드 내보내기","Export Mod"))),
    _group("favorites","즐겨찾기","Favorites","star",()),
    _group("hero","영웅","Heroes","shield",(
        ("list","영웅 목록","Hero List"),("viewer","영웅 뷰어","Hero Viewer"),("build","영웅 구성","Hero Build"),
        ("codex","영웅 도감","Hero Codex"),("skin","영웅 스킨","Hero Skins"),("settings","영웅 설정","Hero Settings"))),
    _group("monster","몬스터","Monsters","skull",(
        ("list","몬스터 목록","Monster List"),("viewer","몬스터 뷰어","Monster Viewer"),("build","몬스터 구성","Monster Build"),
        ("codex","몬스터 도감","Monster Codex"),("skin","몬스터 스킨","Monster Skins"),("settings","몬스터 설정","Monster Settings")),True),
    _group("curio","골동품","Curios","box",(
        ("list","골동품 목록","Curio List"),("viewer","골동품 뷰어","Curio Viewer"),("codex","골동품 도감","Curio Codex"),
        ("skin","골동품 스킨","Curio Skins"),("settings","골동품 설정","Curio Settings")),True),
    _group("dungeon","던전","Dungeons","map",(
        ("list","던전 목록","Dungeon List"),("viewer","던전 뷰어","Dungeon Viewer"),("build","던전 구성","Dungeon Build"),
        ("codex","던전 도감","Dungeon Codex"),("skin","던전 스킨","Dungeon Skins"),("settings","던전 설정","Dungeon Settings")),True),
    _group("hamlet","마을","Hamlet","home",(
        ("list","마을 모습","Hamlet Overview"),("viewer","마을 뷰어","Hamlet Viewer"),("build","마을 구성","Hamlet Build"),
        ("codex","마을 도감","Hamlet Codex"),("skin","마을 스킨","Hamlet Skins"),("settings","마을 설정","Hamlet Settings")),True),
    _group("codex","도감","Codex","book",(
        ("quirk","기벽","Quirks"),("disease","질병","Diseases"),("trinket","장신구","Trinkets"),("skill","스킬","Skills"),
        ("buff","버프 / 디버프","Buffs / Debuffs"),("effect","효과","Effects"),("affliction","영웅의 기상 / 절망","Virtue / Affliction"),
        ("item","아이템","Items"),("narration","나레이션","Narration"),("journal","일지","Journals"),
        ("media","사운드 / 영상","Sound / Video"),("settings","설정","Settings")),True),
    _group("tools","도구","Tools","tool",(
        ("translation","번역 도구","Translation"),("mod_manager","모드 관리","Mod Manager"),
        ("mod_builder","모드 생성","Mod Builder"),("document_export","내보내기","Document Export"))),
)
_DEFERRED = frozenset()


class RouteRegistry:
    def __init__(self, *, enabled_routes=(), extensions=()):
        self._routes = {"home":Route("home",None,"홈","Home",RouteSupport.READY),
            "settings":Route("settings",None,"설정","Settings",RouteSupport.PENDING),
            # SCN-RESUME (CR-UX-SCN-001): top-level page, reached from Home doors and shortcuts.
            "resume":Route("resume",None,"이어서 플레이","Continue Playing",RouteSupport.PENDING)}
        groups=list(_GROUPS)
        # Screen modules (dd_viewer.modules): new groups and routes without editing this file.
        for m in extensions:
            for g in m.groups:
                if any(x.group_id==g.group_id for x in groups):
                    continue
                new=RouteGroup(g.group_id,g.ko,g.en,g.icon,())
                at=next((i+1 for i,x in enumerate(groups) if x.group_id==g.after),len(groups))
                groups.insert(at,new)
        for m in extensions:
            for r in m.routes:
                if isinstance(r,str):
                    continue
                gid=r.route_id.split(".",1)[0]
                i=next((i for i,x in enumerate(groups) if x.group_id==gid),None)
                if i is None:
                    raise ValueError("module route without group: "+r.route_id)
                if any(x.route_id==r.route_id for x in groups[i].routes):
                    continue
                groups[i]=RouteGroup(groups[i].group_id,groups[i].ko,groups[i].en,groups[i].icon_key,
                    (*groups[i].routes,Route(r.route_id,gid,r.ko,r.en,RouteSupport.PENDING)))
        self._groups=tuple(groups)
        for group in self._groups:
            self._routes[group.group_id]=Route(group.group_id,None,group.ko,group.en,
                RouteSupport.DEFERRED if group.group_id in _DEFERRED else RouteSupport.PENDING)
            self._routes.update((r.route_id,r) for r in group.routes)
        # A module that claims an existing route makes it implementable (deferred → pending).
        for m in extensions:
            for key in m.route_ids:
                route=self._routes.get(key)
                if route is None:
                    raise ValueError("module claims unknown route: "+key)
                if route.support is RouteSupport.DEFERRED:
                    self._routes[key]=replace(route,support=RouteSupport.PENDING)

        for key in enabled_routes:
            route=self._routes.get(key)
            if route is None or route.support is RouteSupport.DEFERRED:
                raise ValueError("unsupported enabled route")
            self._routes[key]=replace(route,support=RouteSupport.READY)
        # A menu that moved into another screen leaves the sidebar; its id still opens the new place.
        self._moved={old:address for m in extensions for old,address in m.moved
            if self._routes[parse_address(address).route_id].support is RouteSupport.READY}
        for old,address in self._moved.items():     # named after the group it is in now
            self._routes[old]=replace(self._routes[old],group_id=self._routes[parse_address(address).route_id].group_id)
        self._groups=tuple(replace(g,routes=tuple(self._routes[r.route_id] for r in g.routes if r.route_id not in self._moved))
            for g in self._groups)

    def groups(self):
        return self._groups

    def moved(self,route_id):
        """Address that replaced this menu, or None."""
        return self._moved.get(route_id)

    def moved_routes(self):
        return tuple(self._moved)

    def route(self,route_id):
        return self._routes.get(route_id)

    def resolve_menu(self,route_id):
        route=self.route(route_id)
        if route is None:
            return RouteResolution(None,False,"unknown_route")
        if route.support is RouteSupport.DEFERRED:
            return RouteResolution(route_id,False,"deferred_v2")
        if route.support is RouteSupport.PENDING:
            return RouteResolution(route_id,False,"not_implemented")
        return RouteResolution(route_id,True)

    def resolve_record(self,ref,capability):
        if not isinstance(ref,RecordRef):
            raise TypeError("exact record required")
        if capability in ("hero.viewer","hero.build","hero.codex","hero.skin","hero.settings"):
            if ref.entity_type!="hero_class" or ref.record_revision is None:
                return RouteResolution(capability,False,"exact_hero_record_required",ref)
            if capability in ('hero.viewer','hero.build','hero.codex','hero.skin') and self.resolve_menu(capability).supported:
                return RouteResolution(capability,True,target_ref=ref)
            # Menu readiness is not a record destination contract. Explicitly
            # preserve the intended destination and exact target until implemented.
            return RouteResolution(capability,False,"record_route_not_implemented",ref)
        return RouteResolution(None,False,"record_route_not_implemented",ref)
