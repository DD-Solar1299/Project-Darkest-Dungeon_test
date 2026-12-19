"""DIR-01 internal address and forward history; pure, no Qt."""
import pytest
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.navigation_state import NavigationState
from dd_viewer.shared.models.address import Address, AddressError, parse_address


def test_format_and_parse_round_trip():
    a = Address("hero.viewer", (("hero", "crusader"), ("note", "a b&c=한")))
    text = a.format()
    assert text.startswith("dd1://hero.viewer?hero=crusader&note=")
    assert parse_address(text) == a
    assert parse_address("dd1://home") == Address("home")
    assert parse_address("  hero.list ") == Address("hero.list")
    assert a.param("hero") == "crusader" and a.param("missing") is None


@pytest.mark.parametrize("text,reason", [
    ("", "invalid_length"), ("x" * 600, "invalid_length"), ("http://home", "invalid_scheme"),
    ("dd1://Hero", "invalid_route"), ("dd1://hero..list", "invalid_route"), ("dd1://../etc", "invalid_route"),
    ("dd1://home?x", "invalid_param"), ("dd1://home?X=1", "invalid_param"), ("dd1://home?a=1&a=2", "duplicate_param"),
    ("dd1://home?a=%ff", "invalid_param"),
])
def test_invalid_addresses_rejected_with_reason(text, reason):
    with pytest.raises(AddressError) as error:
        parse_address(text)
    assert error.value.reason == reason


def test_non_text_rejected():
    with pytest.raises(AddressError):
        parse_address(None)


def test_forward_history_after_back_and_cleared_by_new_navigation():
    state = NavigationState(RouteRegistry(enabled_routes=("hero.list", "hero.viewer", "favorites")))
    state.navigate("hero.list")
    state.navigate("hero.viewer")
    assert state.back().route_id == "hero.list"
    assert state.forward_history == ["hero.viewer"]
    assert state.forward().route_id == "hero.viewer" and state.active_route == "hero.viewer"
    assert state.history == ["home", "hero.list"] and state.forward() is None
    state.back()
    state.navigate("favorites")
    assert state.forward_history == [] and state.forward() is None
