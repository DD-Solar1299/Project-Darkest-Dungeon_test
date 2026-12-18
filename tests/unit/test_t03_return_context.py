"""Navigation history snapshots are local UI state, bounded and exact."""
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.navigation_state import NavigationState


def test_navigation_context_and_unavailable_history_skip():
    state=NavigationState(RouteRegistry(enabled_routes=("settings","favorites")))
    state.navigate("settings",context=("home search",))
    state.navigate("favorites",context=("settings search",))
    assert state.history==["home","settings"] and len(state.contexts)==2
    assert not state.navigate("hero.viewer",context=("ignored",)).supported
    assert state.history==["home","settings"]
    state.service=RouteRegistry(enabled_routes=("favorites",))
    assert state.back().supported and state.active_route=="home"
    assert state.restored_context==("home search",) and not state.history and not state.contexts
    for i in range(110):
        state.navigate("favorites" if i%2==0 else "home",context=i)
    assert len(state.history)==len(state.contexts)==100 and state.contexts[-1]==109
    assert state.back().supported and state.restored_context==109
