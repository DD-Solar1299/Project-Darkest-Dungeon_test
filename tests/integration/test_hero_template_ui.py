"""New hero wizard in Hero Settings (REQ-HERO-SETTING-001 SET-02), Qt offscreen, synthetic game folder in tmp_path only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.modding.hero_template_io import HeroTemplateService
from dd_viewer.bootstrap import create_preferences
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.models.address import Address
from tests.unit.test_hero_template import BASE_ART,BASE_CAMP,BASE_INFO,BASE_UP

app=QApplication.instance() or QApplication([])


def make_window(routes=("favorites","hero.settings"),service=None):
    nav=RouteRegistry(enabled_routes=routes)
    favorites,settings=create_preferences(nav,ui_language="koreana")
    return AppShell(nav,"test",None,favorites=favorites,settings_service=settings,hero_template=service)


def fake_game(root):
    files={"heroes/crusader/crusader.info.darkest":BASE_INFO,"heroes/crusader/crusader.art.darkest":BASE_ART,
           "upgrades/heroes/crusader.upgrades.json":BASE_UP,"raid/camping/default.camping_skills.json":BASE_CAMP,
           "heroes/crusader/anim/crusader.sprite.idle.atlas":"\ncrusader.sprite.idle.png\n"}
    for rel,text in files.items():
        (root/rel).parent.mkdir(parents=True,exist_ok=True)
        (root/rel).write_text(text,encoding="utf-8")
    return root


def test_wizard_lives_in_hero_settings_and_address():
    w=make_window()
    p=w.hero_template_panel
    assert w.open_route("hero.settings").supported and not p.isHidden()
    assert not p.make_button.isEnabled() and not p.preview_button.isEnabled()
    assert w.open_address("dd1://hero.settings?new=hero&id=my_knight&base=crusader").supported
    assert w.state.active_route=="hero.settings"
    assert p.hero_id.text()=="my_knight" and p.base.currentData()=="crusader" and p.borrow.isEnabled()
    assert not w.open_address("dd1://hero.settings?new=monster").supported
    assert not w.open_address("dd1://hero.settings?new=hero&path=C:/x").supported
    # Mod Builder keeps its own (multi-mod) role and is not this wizard
    assert not w.state.service.resolve_menu("tools.mod_builder").supported
    assert not w.open_address("dd1://tools.mod_builder?kind=hero").supported
    p.hero_id.setText("crusader")
    assert p.id_status.text()
    w.go_back()
    assert p.isHidden()
    w.close()
    hidden=make_window(routes=("favorites",))
    assert hidden.hero_template_panel is None
    hidden.close()


def test_wizard_becomes_last_hero_settings_tab():
    from PySide6.QtWidgets import QLabel,QTabWidget
    w=make_window()
    tabs=QTabWidget()
    tabs.addTab(QLabel("comic"),"comic")
    tabs.addTab(QLabel("relations"),"relations")
    p=w.hero_template_panel
    p.embed_in(tabs)
    assert tabs.count()==3 and tabs.indexOf(p)==2 and tabs.tabText(2)==w.ui("alpha.herotpl.tab")
    p.open_params((("new","hero"),("id","abc")))
    assert tabs.currentWidget() is p and p.hero_id.text()=="abc"
    w.close()


def test_wizard_preview_make_and_check(tmp_path):
    game=fake_game(tmp_path/"steamapps"/"common"/"DarkestDungeon")
    w=make_window(service=HeroTemplateService())
    w.open_address("dd1://hero.settings?new=hero&id=my_knight&base=crusader")
    p=w.hero_template_panel
    p.game.setText(str(game))
    plan=p.preview()
    assert plan["ok"] and p.files.rowCount()==len(plan["files"])
    origins={p.files.item(r,1).text() for r in range(p.files.rowCount())}
    assert "base:crusader" in origins
    # inside the game folder (mods) is refused, nothing written
    p.output.setText(str(game/"mods"/"my_knight"))
    assert p.make() is None and "게임" in p.status.text() and not (game/"mods").exists()
    out=tmp_path/"out"
    p.output.setText(str(out))
    p.borrow.setChecked(True)
    result=p.make()
    assert result and (out/"heroes/my_knight/my_knight.info.darkest").is_file()
    assert "my_knight.sprite.idle.png" in (out/"heroes/my_knight/anim/my_knight.sprite.idle.atlas").read_text()
    assert p.check_button.isEnabled()
    report=p.check_folder()
    assert not [f for f in report["findings"] if f["level"]=="error"]
    # second make into the same folder is refused (never overwrites)
    assert p.make() is None
    # component choice reaches the plan
    for i in range(p.components.count()):
        item=p.components.item(i)
        if item.data(Qt.ItemDataRole.UserRole)=="loc":
            item.setCheckState(Qt.CheckState.Unchecked)
    assert "loc" not in p.preview()["components"]
    w.close()
