"""Hero build share file: save on one set of sources, open on another. Synthetic data, offscreen."""
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from pathlib import Path
import pytest
from PySide6.QtWidgets import QFileDialog,QMessageBox
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.build_share import ShareError,SharedBuild,SharedPart,from_text,to_text
from dd_viewer.shared.models.hero_build import StatOverride
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import SyncBridge,settle,app  # noqa: F401

INFO=('id_index: .index 0\nresistances: .stun 0%\n'
    'weapon: .name "alpha_weapon_0" .dmg 6 12 .atk 0% .crit 3% .spd 1\n'
    'weapon: .name "alpha_weapon_1" .dmg 8 14 .atk 0% .crit 4% .spd 2 .upgradeRequirementCode 0\n'
    'armour: .name "alpha_armour_0" .hp 33 .prot 0 .def 5% .spd 0\n'
    'combat_skill: .id "hit" .level 0 .launch 21 .target ~12\n'
    'combat_skill: .id "hit" .level 1 .launch 43 .target @4321 .effect "one"\n')


def fill(root,info=INFO,effects=("one","two")):
    folder=root/"heroes"/"alpha"
    folder.mkdir(parents=True)
    (folder/"alpha.info.darkest").write_text(info,encoding="utf-8")
    (root/"effects").mkdir()
    (root/"effects"/"alpha.effects.darkest").write_text("\n".join(f'effect: .name "{e}" .chance 100%' for e in effects),encoding="utf-8")
    return root


class Desk:
    """One computer: its own session, sources and window."""
    def __init__(self,*sources):
        self.session=create_read_session()
        for root,kind in sources:
            token=self.run(ReadCommand(R.PREVIEW,path=str(root),source_type=kind)).data.token
            ref=self.run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
            assert self.run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.OK
        nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"hero.build"),extensions=modules())
        favorites,settings=create_preferences(nav,ui_language="koreana")
        self.window=AppShell(nav,"test",SyncBridge(self.session),favorites=favorites,settings_service=settings)
        self.panel=self.window.hero_build_panel
        assert self.window.open_route("hero.build").supported
        settle()

    def run(self,command):
        return self.session.execute(command,lambda:False)

    def close(self):
        self.window.close()
        self.session.close()

    def note(self):
        return self.panel.display_message()


def test_share_text():
    hero=SharedPart("hero","hero_class","alpha","local_mod","my mod")
    build=SharedBuild("밝은 구성",hero,(SharedPart("weapon","weapon","w","local_mod",None,1),SharedPart("modifier","quirk","fast","base_game")),
        3,True,(StatOverride("DMG",("1","2")),))
    assert from_text(to_text(build))==build
    assert "밝은 구성" in to_text(build)
    data=json.loads(to_text(build))
    def reason(text):
        with pytest.raises(ShareError) as caught:
            from_text(text)
        return caught.value.reason
    assert reason("no")=="not_a_build" and reason("[]")=="not_a_build" and reason("{}")=="not_a_build"
    assert reason(json.dumps({**data,"schema_version":2}))=="newer"
    for change in ({"name":""},{"hero":{}},{"parts":[{"slot":"weapon","type":"quirk","id":"x","source":"base_game"}]},{"parts":3},
            {"direct_values":{"Unknown":["1"]}},{"parts":[data["parts"][0]]*2},{"resolve_level":-1},{"direct_mode":False}):
        assert reason(json.dumps({**data,**change}))=="broken"
    assert from_text(json.dumps({**data,"later":1}))==build


def test_share_and_open_on_another_computer(tmp_path,monkeypatch):
    out=tmp_path/"out";out.mkdir()
    asked=[]
    first=Desk((fill(tmp_path/"game"),SourceType.LOCAL_MOD))
    try:
        panel=first.panel
        assert not panel.share_save.isEnabled() and panel.share_open.isEnabled()
        panel.load_heroes(None);settle()
        panel.heroes.setCurrentIndex(1)
        panel.open_selected();settle()
        panel.mode.setCurrentIndex(panel.mode.findData("USER_PREVIEW"))
        panel.weapon.setCurrentIndex(2)
        panel.skill.setCurrentIndex(2)
        assert not panel.share_save.isEnabled()             # what is not applied yet is not shared
        for ref in first.session._index._store.list_refs(data_type="effect"):
            panel.append_modifier(ref)
        panel.preview_selection();settle()
        assert panel.share_save.isEnabled(),first.note()
        panel.library.name.setText("My build")
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *_:str(tmp_path/"game"))
        panel.share_save.click();settle()
        assert first.note()==first.window.ui("alpha.document.refused.source_or_program_folder")
        assert not list((tmp_path/"game").rglob("*.json"))
        monkeypatch.setattr(QFileDialog,"getExistingDirectory",lambda *_:str(out))
        panel.share_save.click();settle()
        file,=out.iterdir()
        assert file.name.startswith("My build_") and file.name.endswith(".ddbuild.json") and str(file) in first.note()
        assert panel.snapshot is not None
        text=file.read_text(encoding="utf-8")
        shared=from_text(text)
        assert str(tmp_path) not in text and str(panel.snapshot.hero_ref.source_id) not in text
        assert [(p.slot,p.data_id,p.level) for p in shared.parts]==[("weapon","alpha_weapon_1",1),("armour","alpha_armour_0",0),
            ("skill","hit",1),("modifier","one",None),("modifier","two",None)]
    finally:
        first.close()
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *_:(str(file),""))
    monkeypatch.setattr(QMessageBox,"question",lambda _p,_t,text,*_:asked.append(text) or QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(QMessageBox,"information",lambda _p,_t,text,*_:asked.append(text))
    same=Desk((fill(tmp_path/"again"),SourceType.LOCAL_MOD))
    try:
        same.panel.share_open.click();settle()
        assert not asked and same.panel.snapshot is not None,same.note()
        got=same.panel.snapshot.selection
        assert (got.weapon.data_id,got.skill.data_id,[m.data_id for m in got.modifiers])==("alpha_weapon_1","hit",["one","two"])
        assert [r.draft.name for r in same.panel.library.library.records]==["My build"]
        assert same.panel.share_save.isEnabled()
    finally:
        same.close()
    # Another source type and one effect less: used, but said so; the missing one is left out.
    other=Desk((fill(tmp_path/"steam",effects=("one",)),SourceType.STEAM_MOD))
    try:
        other.panel.share_open.click();settle()
        assert len(asked)==1 and "two" in asked[0] and "alpha" in asked[0]
        assert [m.data_id for m in other.panel.snapshot.selection.modifiers]==["one"]
        monkeypatch.setattr(QMessageBox,"question",lambda *_:QMessageBox.StandardButton.No)
        other.panel.share_open.click();settle()
        assert len(other.panel.library.library.records)==1
        broken=out/"broken.json";broken.write_text("{",encoding="utf-8")
        monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *_:(str(broken),""))
        other.panel.share_open.click();settle()
        assert other.note()==other.window.ui("alpha.build_share.error.not_a_build") and other.panel.snapshot is not None
    finally:
        other.close()
    monkeypatch.setattr(QFileDialog,"getOpenFileName",lambda *_:(str(file),""))
    empty=Desk()
    try:
        empty.panel.share_open.click();settle()
        assert "alpha" in empty.note() and not empty.panel.library.library.records
        twice=[SharedPart("hero","hero_class","alpha","local_mod")]
        assert empty.run(ReadCommand(R.MODULE_READ,query=Query("build_share.match","english",filters={"build":twice[0]}),
            source_types=(SourceType.LOCAL_MOD,))).status is ResultStatus.ERROR
    finally:
        empty.close()
