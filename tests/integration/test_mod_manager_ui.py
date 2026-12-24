"""Mod manager: session commands and Qt panel, offscreen, over real synthetic folders."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from types import SimpleNamespace
from uuid import uuid4
import pytest
from PySide6.QtCore import QTimer,Qt
from PySide6.QtWidgets import QApplication
from dd_viewer.bootstrap import create_read_session,create_preferences,module_routes,READ_ROUTES
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.frontend.app import mod_manager_panel as module
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import modules
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.contracts.task import TaskState
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import SyncBridge,settle
from tests.unit.test_catalog import put
from tests.unit.test_mod_manager import BASE,QUIRKS,j,project

app=QApplication.instance() or QApplication([])
ALPHA={"project.xml":project("Alpha","",tags="<Tags>overhauls</Tags>"),QUIRKS:j({"quirks":[{"id":"tough"},{"id":"frail"}]}),
    "effects/a.effects.darkest":b'{"effects":[]}'}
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
    run=lambda **k:session.execute(ReadCommand(**k),lambda:False)
    token=run(operation=R.PREVIEW,path=str(tmp_path/"game"),source_type=SourceType.BASE_GAME).data.token
    run(operation=R.REGISTER,token=token,confirmed=True)
    session.run=run
    yield session
    session.close()


def test_commands_need_an_exact_envelope(session):
    for bad in (dict(),dict(path=" "),dict(path="x",query=Query("mods.list","none")),dict(path="x",source_types=(SourceType.LOCAL_MOD,))):
        with pytest.raises(ValueError):
            ReadCommand(R.MOD_FOLDER,**bad)
    for scope,order in (("mods","x"),("mods.list",()),("mods.check",None)):
        query=Query(scope,"none",source_filter=None if order=="x" else order)
        result=session.run(operation=R.MODULE_READ,query=query,source_types=(SourceType.LOCAL_MOD,))
        assert result.status is ResultStatus.ERROR


def test_session_registers_a_folder_of_mods_and_checks_without_an_index(session,tmp_path):
    before=snapshot(tmp_path)
    folder=str(tmp_path/"262060")
    look=session.run(operation=R.MOD_FOLDER,path=folder).data
    assert (look.new,look.known,len(look.rejected),look.registered)==(("Alpha","Beta"),0,1,False)
    assert session.execute(module.read_mods(),lambda:False).data.mods==()
    assert session.run(operation=R.MOD_FOLDER,path=folder,confirmed=True).data.registered
    again=session.run(operation=R.MOD_FOLDER,path=folder).data
    assert (again.new,again.known)==((),2)
    listing=session.execute(module.read_mods(),lambda:False).data
    assert listing.base_ready and {(m.name,m.source_type) for m in listing.mods}=={("Alpha",SourceType.STEAM_MOD),("Beta",SourceType.STEAM_MOD)}
    ids={m.name:m.source_id for m in listing.mods}
    # Alpha has a syntax problem that keeps the search index from publishing it; the check still explains it.
    report=session.execute(module.read_mods((ids["Beta"],ids["Alpha"])),lambda:False).data
    rules={f.rule_id:f for f in report.findings}
    assert rules["C01"].mod_id==ids["Beta"] and rules["C01"].others==(ids["Alpha"],) and rules["L07"].mod_id==ids["Alpha"]
    assert session.execute(module.read_mods((uuid4(),)),lambda:False).status is ResultStatus.ERROR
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
    navigation=RouteRegistry(enabled_routes=(*READ_ROUTES,*module_routes()),extensions=modules())
    favorites,settings=create_preferences(navigation,ui_language="koreana")
    shell=AppShell(navigation,"test",bridge,favorites=favorites,settings_service=settings)
    asked=[]
    monkeypatch.setattr(module,"confirm",lambda parent,title,text:asked.append(text) or True)
    try:
        assert shell.open_address("dd1://tools.mod_manager").supported
        panel=shell.module_panels["mods"]
        settle()
        assert not panel.isHidden() and panel.table.rowCount()==0
        before_language=shell.lang.currentIndex()
        for language in ("ru","de"):   # longer headings than Korean, and no words of the last language left
            shell.lang.setCurrentIndex(shell.lang.findData(language))
            settle()
            header=panel.table.horizontalHeader()
            assert all(panel.table.columnWidth(c)>=header.sectionSizeHint(c) for c in (0,3))
            state=shell.read_panel
            if state.last_state:
                assert shell.ui("state.taskstate."+state.last_state.lower()) in state.task_status.text()
        shell.lang.setCurrentIndex(before_language)
        settle()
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
        assert not button.isHidden() and panel.buttons["to_top"].isHidden()
        # The merge screen is offered only where it is available.
        assert panel.buttons["open_builder"].isHidden()!=navigation.resolve_menu(module.BUILDER_ROUTE).supported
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
        # The order leaves the program only as new files in the picked folder.
        out=tmp_path/"out";out.mkdir()
        monkeypatch.setattr(module.QFileDialog,"getExistingDirectory",lambda *_:str(out))
        for language in ("english","koreana"):
            shell.language=language;panel.translate()
            panel.buttons["export_order"].click()
            assert "alpha." not in panel.status.text() and str(out) in panel.status.text()
            made=next(out.iterdir())
            guide=(made/"README.txt").read_text(encoding="utf-8-sig")
            assert str(made/"launch_options.json") in guide and "alpha." not in guide and "{" not in guide
            for path in made.iterdir():
                path.unlink()
            made.rmdir()
        panel.export_to(str(tmp_path/"262060"))
        assert "alpha." not in panel.status.text()
        after=snapshot(tmp_path);after.pop(tmp_path/"logs"/"app.log")
        assert after==before
        for language in ("english","koreana"):
            shell.language=language;panel.translate()
            assert all("alpha." not in b.text() for b in panel.buttons.values())
    finally:
        shell.close()
