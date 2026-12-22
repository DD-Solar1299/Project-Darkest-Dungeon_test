"""Mod manager: session commands and Qt panel, offscreen, over real synthetic folders."""
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from importlib.resources import files
from string import Formatter
from types import SimpleNamespace
from uuid import uuid4
import pytest
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import create_read_session,create_preferences,READ_ROUTES
from dd_viewer.backend.discovery.mod_files import ModFileReader
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.modding.mod_check import ModCheckService
from dd_viewer.backend.services.modding.mod_plan import ModPlanService
from dd_viewer.frontend import ui_language
from dd_viewer.frontend.app import mod_manager_panel as module
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.task import TaskState
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import SyncBridge,settle
from tests.unit.test_catalog import put
from tests.unit.test_mod_manager import BASE,QUIRKS,j,project

app=QApplication.instance() or QApplication([])
TEXTS=json.loads(files("dd_viewer.frontend").joinpath("Languages","Alpha","mods.json").read_text(encoding="utf-8"))["languages"]
ALPHA={"project.xml":project("Alpha","",tags="<Tags>overhauls</Tags>"),QUIRKS:j({"quirks":[{"id":"tough"},{"id":"frail"}]}),
    "effects/a.effects.darkest":b'effect: .name "Broken".target "target" .on_hit true\n'}
BETA={"project.xml":project("Beta"),QUIRKS:j({"quirks":[{"id":"tough"},{"id":"frail","x":1}]})}


class Bridge(SyncBridge):
    def submit(self,command,*,external=False):
        task=SimpleNamespace(operation_id=uuid4(),state=TaskState.SUCCEEDED)
        self.commands.append(command)
        result=self.session.execute(command,lambda:False)
        QTimer.singleShot(0,lambda:self.completed.emit(SimpleNamespace(task=task),result))
        return task


def snapshot(root):
    return {p:(p.read_bytes(),p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


@pytest.fixture
def session(tmp_path):
    for path,raw in BASE.items():
        put(tmp_path/"game",path,raw)
    for folder,files in (("111",ALPHA),("222",BETA)):
        for path,raw in files.items():
            put(tmp_path/"262060"/folder,path,raw)
    (tmp_path/"262060"/"notes").mkdir()
    put(tmp_path/"262060"/"notes","readme.txt",b"x")
    session=create_read_session()
    session._mod_check=ModCheckService(ModFileReader())     # the menu connection passes it later
    run=lambda **k:session.execute(ReadCommand(**k),lambda:False)
    token=run(operation=R.PREVIEW,path=str(tmp_path/"game"),source_type=SourceType.BASE_GAME).data.token
    run(operation=R.REGISTER,token=token,confirmed=True)
    session.run=run
    yield session
    session.close()


def test_texts_match_between_languages():
    fields=lambda text:sorted(f for _,f,_,_ in Formatter().parse(text) if f)
    assert set(TEXTS["en"])==set(TEXTS["ko"])
    for key,text in TEXTS["en"].items():
        assert key.startswith("alpha.mods.") and text and fields(text)==fields(TEXTS["ko"][key]),key


def test_commands_need_an_exact_envelope():
    query=Query("mods","none")
    ReadCommand(R.MOD_LIST,query=query)
    ReadCommand(R.MOD_CHECK,query=Query("mods","none",source_filter=()))
    for bad in (dict(operation=R.MOD_CHECK,query=query),dict(operation=R.MOD_LIST,query=Query("x","none")),
            dict(operation=R.MOD_LIST,query=query,confirmed=True),dict(operation=R.MOD_FOLDER),dict(operation=R.MOD_FOLDER,path="x",query=query)):
        with pytest.raises(ValueError):
            ReadCommand(**bad)


def test_session_registers_a_folder_of_mods_and_checks_without_an_index(session,tmp_path):
    before=snapshot(tmp_path)
    folder=str(tmp_path/"262060")
    look=session.run(operation=R.MOD_FOLDER,path=folder).data
    assert (look.new,look.known,len(look.rejected),look.registered)==(("Alpha","Beta"),0,1,False)
    assert session.run(operation=R.MOD_LIST,query=Query("mods","none")).data.mods==()
    assert session.run(operation=R.MOD_FOLDER,path=folder,confirmed=True).data.registered
    again=session.run(operation=R.MOD_FOLDER,path=folder).data
    assert (again.new,again.known)==((),2)
    listing=session.run(operation=R.MOD_LIST,query=Query("mods","none")).data
    assert listing.base_ready and {(m.name,m.source_type) for m in listing.mods}=={("Alpha",SourceType.STEAM_MOD),("Beta",SourceType.STEAM_MOD)}
    ids={m.name:m.source_id for m in listing.mods}
    # Alpha has a syntax problem that keeps the search index from publishing it; the check still explains it.
    report=session.run(operation=R.MOD_CHECK,query=Query("mods","none",source_filter=(ids["Beta"],ids["Alpha"]))).data
    rules={f.rule_id:f for f in report.findings}
    assert rules["C01"].mod_id==ids["Beta"] and rules["C01"].others==(ids["Alpha"],) and rules["L07"].mod_id==ids["Alpha"]
    assert session.run(operation=R.MOD_CHECK,query=Query("mods","none",source_filter=(uuid4(),))).status is ResultStatus.ERROR
    assert snapshot(tmp_path)==before


def test_protected_folder_is_refused(tmp_path):
    session=create_read_session(protected_roots=(tmp_path/"app",))
    try:
        (tmp_path/"app").mkdir()
        assert session.execute(ReadCommand(R.MOD_FOLDER,path=str(tmp_path)),lambda:False).status is ResultStatus.ERROR
    finally:
        session.close()


def test_panel_order_check_fix_and_log(session,tmp_path,monkeypatch):
    bridge=Bridge(session)
    navigation=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.mod_manager"))
    favorites,settings=create_preferences(navigation,ui_language="koreana")
    shell=AppShell(navigation,"test",bridge,favorites=favorites,settings_service=settings)
    for language in ("en","ko"):
        for key,text in TEXTS[language].items():
            monkeypatch.setitem(ui_language._delta(language),key,text)
    asked=[]
    monkeypatch.setattr(module,"confirm",lambda parent,title,text:asked.append(text) or True)
    try:
        panel=module.ModManagerPanel(shell,bridge,ModPlanService())
        shell.page_layout.addWidget(panel)
        shell.open_route("tools.mod_manager")
        panel.show_route("tools.mod_manager")
        settle()
        assert not panel.isHidden() and panel.table.rowCount()==0
        before=snapshot(tmp_path)
        panel.send(ReadCommand(R.MOD_FOLDER,path=str(tmp_path/"262060")))
        for _ in range(4):
            settle()
        assert asked and "Alpha" in asked[0] and panel.table.rowCount()==2
        assert "alpha.mods" not in panel.status.text() and panel.table.item(0,5).text()=="overhauls"
        panel.check();settle()
        assert panel.tabs.currentIndex()==1 and panel.report.order==panel.enabled()
        winner=panel.report.name_of(panel.report.order[0])
        row=next(i for i,f in enumerate(panel.found) if f.rule_id=="C01")
        panel.findings.selectRow(row)
        assert panel.findings.item(row,2).text()==winner and QUIRKS in panel.places.toPlainText()
        button=panel.buttons["raise_other"]
        assert not button.isHidden() and panel.buttons["to_top"].isHidden() and panel.buttons["open_builder"].isHidden()
        # One press moves the losing mod up and checks again.
        button.click()
        for _ in range(3):
            settle()
        assert panel.report.name_of(panel.report.order[0])!=winner and not panel.report_stale
        # Turning a mod off marks the result as old until the next check.
        panel.table.item(1,1).setCheckState(Qt.CheckState.Unchecked);settle()
        assert panel.report_stale and len(panel.enabled())==1 and button.isHidden()
        panel.check();settle()
        assert not any(f.rule_id=="C01" for f in panel.report.findings)
        panel.search.setText("overhaul")
        assert panel.table.rowCount()==1
        panel.open_log(put(tmp_path/"logs","app.log",b"ERROR : JSON: Member not found: crit_doet\n"))
        assert panel.log_table.rowCount()==1 and "crit_doet" in panel.log_table.item(0,3).text()
        after=snapshot(tmp_path);after.pop(tmp_path/"logs"/"app.log")
        assert after==before
        for language in ("english","koreana"):
            shell.language=language;panel.translate()
            assert all("alpha." not in b.text() for b in panel.buttons.values())
    finally:
        shell.close()
