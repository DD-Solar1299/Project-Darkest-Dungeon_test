"""Hero creation wizard (V2 mod builder), Qt offscreen, synthetic game folder in tmp_path only."""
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


def make_window(routes=("favorites","tools.mod_builder"),service=None):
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


def test_wizard_route_address_and_home_door():
    w=make_window()
    door=dict(w.home_purpose.target_buttons["c"])[Address("tools.mod_builder")]
    assert door.isEnabled()
    door.click()
    p=w.hero_template_panel
    assert w.state.active_route=="tools.mod_builder" and not p.isHidden()
    assert not p.make_button.isEnabled() and not p.preview_button.isEnabled()
    assert w.open_address("dd1://tools.mod_builder?kind=hero&id=my_knight&base=crusader").supported
    assert p.hero_id.text()=="my_knight" and p.base.currentData()=="crusader" and p.borrow.isEnabled()
    assert not w.open_address("dd1://tools.mod_builder?kind=monster").supported
    assert not w.open_address("dd1://tools.mod_builder?kind=hero&path=C:/x").supported
    p.hero_id.setText("crusader")
    assert "base_id" not in p.id_status.text() and p.id_status.text()  # message shown for a base id
    w.go_back()
    assert p.isHidden()
    w.close()
    hidden=make_window(routes=("favorites",))
    assert hidden.hero_template_panel is None
    hidden.close()


def test_wizard_preview_make_and_check(tmp_path):
    game=fake_game(tmp_path/"steamapps"/"common"/"DarkestDungeon")
    w=make_window(service=HeroTemplateService())
    w.open_address("dd1://tools.mod_builder?kind=hero&id=my_knight&base=crusader")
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
