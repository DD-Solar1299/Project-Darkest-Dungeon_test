"""A09 and UI-only state contract tests; no Qt needed."""
from uuid import uuid4
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.navigation_state import NavigationState
from dd_viewer.shared.models.identity import RecordRef,SourceType
from dd_viewer.shared.models.navigation import RouteSupport


def test_registry_order_count_and_v1_boundary():
    registry=RouteRegistry()
    groups=registry.groups()
    assert tuple(g.group_id for g in groups)==("data","favorites","hero","monster","curio","dungeon","hamlet","codex","tools")
    assert [len(g.routes) for g in groups]==[6,0,6,6,5,6,6,12,4]
    assert len({r.route_id for g in groups for r in g.routes})==51
    assert registry.route("hero.codex").support is RouteSupport.PENDING
    # Screen modules may claim deferred routes, so pick any route still deferred instead of naming one.
    deferred=[r.route_id for g in groups for r in g.routes if r.support is RouteSupport.DEFERRED]
    assert deferred
    assert registry.resolve_menu("home").supported
    assert not registry.resolve_menu("unknown").supported
    assert registry.resolve_menu("hero.viewer").reason=="not_implemented"
    # Release scope: catalog list routes are implementable; other monster screens stay deferred.
    assert registry.resolve_menu("monster.list").reason=="not_implemented"
    assert all(registry.resolve_menu(r).reason=="deferred_v2" for r in deferred)


def test_navigation_preserves_context_for_pending_and_unknown():
    registry=RouteRegistry()
    state=NavigationState(registry)
    ref=RecordRef("combat_skill",uuid4(),"test",SourceType.USER_CUSTOM,uuid4(),record_revision=0)
    result=registry.resolve_record(ref,"read")
    assert not result.supported and result.target_ref==ref and result.route_id is None
    for key in ("hero.viewer","monster.list","unknown","home"):
        state.navigate(key)
    assert state.active_route=="home" and not state.history and state.back() is None


def test_sidebar_click_only_manual_auto_independence():
    s=NavigationState(RouteRegistry())
    s.toggle_group("data")
    s.toggle_group("hero")
    s.enter("tools")
    assert s.expanded("data") and s.expanded("hero") and not s.expanded("tools")
    s.enter("monster")
    assert not s.expanded("tools") and not s.expanded("monster")
    s.toggle_group("hero")
    s.enter("hero")
    assert not s.expanded("hero")
    s.leave("hero")
    s.enter("hero")
    assert not s.expanded("hero")
    s.set_width(999)
    assert s.collapsed and not s.expanded("data") and s.pinned=={"data"}
    s.toggle_manual()
    s.set_width(1001)
    assert s.collapsed
    s.toggle_manual()
    assert s.expanded("data") and not s.expanded("hero")
