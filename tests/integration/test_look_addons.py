"""Look add-ons: colors, text size, corners and Home cards without code. Qt offscreen, synthetic files only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import json

import pytest

from dd_viewer.frontend.app.look_maker import LookMaker
from dd_viewer.frontend.components import theme
from dd_viewer.shared.models.extensions import LOOK_COLORS, AddonError, AddonLook, look_addon, parse_addon
from dd_viewer.shared.models.home_purpose import PURPOSE_KEYS
from test_home_extensions import fill, form, make_window

GREEN = {"dark": {"accent": "#7fd39a", "on_accent": "#0d1f14"}, "text_size": 15, "corner": 0,
         "home_order": ["h", "a"], "home_hidden": ["b"]}


@pytest.fixture(autouse=True)
def plain():
    yield
    theme.set_look(None)


def addon(**look):
    return {"format": "dd1-addon", "format_version": 1, "id": "green", "name": "Green", "version": "1.0",
            "permissions": ["look"], "look": look or GREEN}


def register(ext, path, name="Green"):
    ext.enable.setChecked(True)
    ext.list.setCurrentRow(-1)
    fill(ext, name, path)
    assert ext.add()
    assert ext.apply()


def test_the_color_names_are_the_program_tokens():
    assert LOOK_COLORS == set(theme.DARK) == set(theme.LIGHT)


@pytest.mark.parametrize("look,reason", [
    ({"dark": {"accent": "red"}}, "addon_look"), ({"dark": {"accent": "#fff;}"}}, "addon_look"), ({"dark": {"nope": "#ffffff"}}, "addon_look"),
    ({"dark": {"accent": 3}}, "addon_look"), ({"text_size": 40}, "addon_look"), ({"text_size": True}, "addon_look"),
    ({"corner": -1}, "addon_look"), ({"home_order": ["z"]}, "addon_look"), ({"home_order": ["a", "a"]}, "addon_look"),
    ({"home_hidden": [["a"]]}, "addon_look"), ({"stylesheet": "x"}, "addon_look"), ([], "addon_look")])
def test_anything_else_is_refused(look, reason):
    with pytest.raises(AddonError) as error:
        parse_addon({**addon(), "look": look})
    assert error.value.reason == reason


def test_a_look_needs_its_permission_and_survives_a_round_trip():
    with pytest.raises(AddonError):
        parse_addon({**addon(), "permissions": ["navigate"]})
    look = parse_addon(addon()).look
    assert parse_addon(look_addon("x", "X", look)).look == look


def test_unreadable_colors_are_found():
    assert theme.look_problem(AddonLook(dark=(("text_primary", "#1f222c"),))) == "look_contrast"
    assert theme.look_problem(parse_addon(addon()).look) is None
    for dark in (True, False):
        colors = theme.look_colors(dark, background="#102018", panel="#1a3024", brand="#205030", accent="#e0c050")
        assert theme.look_problem(AddonLook(**{"dark" if dark else "light": tuple(colors.items())})) is None


def test_look_changes_the_program_and_goes_away(tmp_path):
    path = tmp_path / "green.json"
    path.write_text(json.dumps(addon()), encoding="utf-8")
    window = make_window(tmp_path / "app")
    before = window.styleSheet()
    panel, ext = form(window, "internal")
    register(ext, path)
    assert window.colors["accent"] == "#7fd39a" and "#7fd39a" in window.styleSheet()
    assert "font-size:15px" in window.styleSheet() and "font-size:13px" not in window.styleSheet()
    assert window.home_purpose.visible_keys()[:2] == ("h", "a") and "b" not in window.home_purpose.visible_keys()
    window.open_route("home")
    assert "homeExtension_internal" not in [w.objectName() for w in window.findChildren(type(window.home_card))]
    window.close()
    window = make_window(tmp_path / "app")                       # kept for the next start
    assert window.colors["accent"] == "#7fd39a"
    panel, ext = form(window, "internal")
    ext.enable.setChecked(False)
    assert ext.apply()
    assert window.styleSheet() == before and window.home_purpose.visible_keys() == PURPOSE_KEYS


def test_the_users_own_home_order_wins(tmp_path):
    window = make_window(None)
    window.preview_look(parse_addon(addon()).look)
    window.home_purpose.move("h", 1)
    assert window.home_purpose.visible_keys()[:2] == ("a", "h") and "b" not in window.home_purpose.visible_keys()
    window.home_purpose.reset()
    window.home_purpose.set_hidden("c", True)
    window.preview_look(AddonLook(home_hidden=frozenset("d")))
    assert "d" in window.home_purpose.visible_keys()


def test_an_unreadable_look_is_listed_but_not_used(tmp_path):
    bad, good = tmp_path / "bad.json", tmp_path / "good.json"
    bad.write_text(json.dumps(addon(dark={"text_primary": "#1f222c"})), encoding="utf-8")
    good.write_text(json.dumps(addon()), encoding="utf-8")
    window = make_window(None)
    panel, ext = form(window, "internal")
    register(ext, bad, "Bad")
    assert window.look is None
    assert window.ui("alpha.extensions.reason.look_contrast") in ext.list.item(0).text()
    register(ext, good)
    assert window.colors["accent"] == "#7fd39a" and window.ui("alpha.extensions.look_used") in ext.list.item(1).text()


def test_make_a_look_in_the_program(tmp_path):
    window = make_window(None)
    panel, ext = form(window, "internal")
    maker = LookMaker(window, ext.service)
    maker.set_color("accent", "#7fd39a")
    maker.text_size.setValue(16)
    assert window.colors["accent"] == "#7fd39a"
    maker.set_color("text", "#1f222c")
    assert not maker.save_button.isEnabled() and window.colors["text_primary"] != "#1f222c"
    maker.set_color("text", None)
    maker.base.setCurrentIndex(1)
    maker.set_color("brand", "#205030")
    assert window.colors["brand"] == "#205030"
    maker.name.setText("봄")
    maker.save(tmp_path)
    assert maker.saved_path and window._theme == "dark"
    assert ext.use_look("봄", maker.saved_path)
    assert window.colors["accent"] == "#7fd39a" and window.look.text_size == 16 and not panel.dirty()


def test_leaving_the_maker_puts_the_look_back(tmp_path, monkeypatch):
    window = make_window(None)
    panel, ext = form(window, "internal")
    before = window.styleSheet()
    monkeypatch.setattr(LookMaker, "exec", lambda self: (self.set_color("accent", "#7fd39a"), self.done(0))[1])
    ext.open_look_maker()
    assert window.styleSheet() == before and window.look is None
