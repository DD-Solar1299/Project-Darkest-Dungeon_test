"""Text problems, tone guide and AI requests: real read session + screens through a synchronous bridge, offscreen."""
import json
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import time
import pytest
from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from dd_viewer.backend.localization.loc2 import build_loc2,key_hash,read_loc2,table_entries
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.bootstrap import READ_ROUTES,create_preferences,create_read_session
from dd_viewer.frontend.app import text_ai_view,text_guide_view,text_problems_view,work_book
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.modules import AppContext,app_context,modules,set_app_context
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType
from tests.integration.test_catalog_ui import SyncBridge,settle,app  # noqa: F401
from tests.unit.test_catalog import base_fixture,put


def table(**languages):
    return ('<?xml version="1.0" encoding="utf-8"?><root>'+"".join(f'<language id="{language}">'+"".join(
        f'<entry id="{k}"><![CDATA[{t}]]></entry>' for k,t in rows)+"</language>" for language,rows in languages.items())+"</root>").encode()


def register(session,root):
    """As in test_catalog_ui, for a mod with one table that cannot be read."""
    run=lambda c:session.execute(c,lambda:False)
    token=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.LOCAL_MOD)).data.token
    ref=run(ReadCommand(R.REGISTER,token=token,confirmed=True)).data.refresh_ref
    assert run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True)).status is ResultStatus.PARTIAL


@pytest.fixture
def screen(tmp_path,monkeypatch):
    mod=tmp_path/"mod"
    base_fixture(mod)
    put(mod,"localization/only_english.loc2",build_loc2([("str_monster_skill_groping_hands","Groping Hands"),("own_id","Deal %d stress")]))
    put(mod,"localization/only_koreana.loc2",build_loc2([("str_monster_skill_groping_hands","사기 증진")]))
    put(mod,"monsters/hand/hand_A/hand_A.info.darkest",b'skill: .id "groping_hands"\n')
    put(mod,"localization/bad.string_table.xml",'<?xml version="1.0" encoding="utf-8"?>\n<root><language id="koreana">\n<entry id="broken"><![CDATA[글</entry>\n'
        '</language></root>'.encode())
    put(mod,"localization/new.string_table.xml",table(english=[("unbuilt","Text"),("no_korean","Only English")],koreana=[("unbuilt","글"),("[pc]key","글")]))
    # Old copies in folders of their own, as real mods keep them, are not problems.
    put(mod,"localization/백업/old.string_table.xml",b"<root><entry")
    put(mod,"localization/백업/older.string_table.xml",table(english=[("old_en","Old")],koreana=[("old_ko","옛 글")]))
    put(mod,"localization/백업/old_koreana.loc2",build_loc2([("old_only","옛 글")]))
    root=tmp_path/"app";root.mkdir()
    before=app_context()
    set_app_context(AppContext(app_root=root))
    session=create_read_session(app_root=root)
    register(session,mod)
    nav=RouteRegistry(enabled_routes=(*READ_ROUTES,"tools.translation","tools.resource_manager"),extensions=modules())
    fav,settings=create_preferences(nav,ui_language="koreana")
    w=AppShell(nav,"test",SyncBridge(session),favorites=fav,settings_service=settings)
    monkeypatch.setattr(work_book.QInputDialog,"getText",lambda *a,**k:("글 북",True))
    panel=w.module_panels["resource"]
    def ready():
        owner,text=panel.saved_view,panel.text_view
        for _ in range(500):
            settle()
            if not owner.busy and owner.task_id is None and not owner.list_pending and panel.task_id is None and panel.queued is None \
                    and all(v.task_id is None and v.queued is None for v in (text.translation,text.problems)):
                settle()
                if not owner.busy and owner.task_id is None:return
            time.sleep(.01)
        raise AssertionError("text view stayed busy")
    w.open_address("dd1://tools.resource_manager?area=text");ready()
    def show(part):
        panel.text_view.mode.setCurrentIndex(panel.text_view.mode.findData(part));ready()
        return panel.text_view.parts[part]
    try:
        yield w,panel,show,ready,mod
    finally:
        w.close();session.close();set_app_context(before)


def test_problems_become_xml_in_the_book(screen,monkeypatch):
    w,panel,show,ready,mod=screen
    view=show("problems")
    before={p:p.read_bytes() for p in mod.rglob("*") if p.is_file()}
    view.find_button.click();ready()
    found={(p.kind,p.path):i for i,p in enumerate(view.scan.problems)}
    assert set(found)>={("LOC2_ONLY","localization/only.string_table.xml"),("BROKEN_XML","localization/bad.string_table.xml"),
        ("NOT_BUILT","localization/new.string_table.xml"),("MISSING","localization/new.string_table.xml")} and any(k=="NO_TEXT" for k,_ in found)
    assert not any("백업" in path for _,path in found)
    assert next(p.count for p in view.scan.problems if p.kind=="NOT_BUILT")==1                 # "[pc]" texts have tables of their own
    assert "기본 게임" in view.status.text()                                                      # only the mod is registered
    asked,answer=[],[False]
    monkeypatch.setattr(text_problems_view,"confirm",lambda _p,_t,text:asked.append(text) or answer[0])
    def pick(kind):
        view.table.setCurrentCell(next(i for (k,path),i in found.items() if k==kind and (k not in ("NOT_BUILT","MISSING") or "new" in path)),0);ready()
        assert view.made is not None and view.made.problem.kind==kind,view.status.text()
        return view.code.toPlainText()
    # Every kind shows its XML before anything is stored.
    assert "글" in pick("BROKEN_XML") and "]]&gt;" not in view.info.text()
    assert "unbuilt" in pick("NOT_BUILT") and "Only English" in pick("MISSING") and "str_monstername_" in pick("NO_TEXT")
    code=pick("LOC2_ONLY")
    assert "str_monster_skill_groping_hands" in code and "unknown_text_" in code and "1" in view.info.text()
    view.copy_button.click();assert QGuiApplication.clipboard().text()==code
    view.put_button.click();ready()
    assert asked and not panel.work.texts and not app_context().workspace_saves().list()      # said no
    answer[0]=True
    view.put_button.click();ready()
    assert panel.work.texts[("koreana","str_monster_skill_groping_hands")]==("사기 증진",)
    for kind in ("BROKEN_XML","NOT_BUILT","MISSING","NO_TEXT"):
        pick(kind);view.put_button.click();ready()
    assert panel.work.texts[("koreana","broken")]==("글",) and panel.work.texts[("koreana","no_korean")]==("Only English",)
    assert {p:p.read_bytes() for p in mod.rglob("*") if p.is_file()}==before                   # the mod is untouched
    # The texts of the book are translated on the first tab, with what each text is for.
    view.open_button.click();ready()
    text=panel.text_view.translation
    assert not text.isHidden() and text.source.currentText()=="지금 북의 글"
    rows=[r.key for r in text.page.rows]
    text.table.setCurrentCell(rows.index("str_monster_skill_groping_hands"),0)
    assert "몬스터" in text.detail_meta.text().splitlines()[0] and "groping_hands" in text.detail_meta.text().splitlines()[0]
    unknown=next(k for k in rows if k.startswith("unknown_text_"))
    text.table.setCurrentCell(rows.index(unknown),0)
    text.detail_target.setPlainText("스트레스 %d")
    text.save_button.click();ready()
    assert panel.work.texts[("koreana",unknown)]==("스트레스 %d",) and [r.key for r in text.page.rows]==rows
    # The game finds the text under the id nobody knows.
    saves=app_context().workspace_saves()
    files={f.path:f.content for f in saves.get(panel.work.view.copy_id).files}
    built=build_loc2([r for f in files if f.endswith(".string_table.xml") for r in table_entries(files[f]).get("koreana",())])
    assert key_hash("own_id") in read_loc2(built)
    w.lang.setCurrentIndex(w.lang.findData("english"));settle()
    assert view.find_button.text()=="Find problems"


def test_guide_and_ai_answer(screen,monkeypatch):
    w,panel,show,ready,mod=screen
    guide=show("guide")
    item=next(i for i in range(guide.list.count()) if tuple(guide.list.item(i).data(Qt.ItemDataRole.UserRole))==("styles","name"))
    guide.list.setCurrentRow(item)
    guide.editor.setPlainText("이름은 짧게 옮긴다")
    assert guide.buttons["save"].isEnabled()
    guide.buttons["save"].click()
    monkeypatch.setattr(text_guide_view.QInputDialog,"getText",lambda *a,**k:("my_hero",True))
    guide.buttons["speaker"].click()
    assert guide.current()==("speakers","my_hero")
    guide.editor.setPlainText("반말")
    guide.target.setCurrentIndex(guide.target.findData("japanese"));guide.target.setCurrentIndex(guide.target.findData("koreana"))
    assert guide.guide["speakers"]=={"my_hero":"반말"} and (app_context().app_root/"translation/guide.json").exists()
    # The request holds the shown texts; its answer goes into the book.
    text=show("translation")
    text.query.clear();text.run_search();ready()
    view=show("ai")
    asks=view.asks()
    number=next(i for i,a in enumerate(asks,1) if a.key=="no_korean");other=next(i for i,a in enumerate(asks,1) if a.key=="unbuilt")
    view.copy_button.click()
    assert QGuiApplication.clipboard().text()==view.request.toPlainText() and "Only English" in view.request.toPlainText()
    view.answer.setPlainText("no idea");view.read_button.click()
    assert view.table.rowCount()==0 and not view.put_button.isEnabled()
    view.answer.setPlainText("\n".join(json.dumps({"n":n,"text":t},ensure_ascii=False) for n,t in ((number,"영어뿐"),(other,"본문"))))
    view.read_button.click()
    assert view.table.rowCount()==2 and view.put_button.isEnabled()
    row=next(i for i in range(2) if view.table.item(i,2).text()=="본문")
    view.table.item(row,0).setCheckState(Qt.CheckState.Unchecked)
    view.table.item(1-row,2).setText("영어만")
    monkeypatch.setattr(text_ai_view,"confirm",lambda *a:True)
    view.put_button.click();ready()
    assert panel.work.texts=={("koreana","no_korean"):("영어만",)}
    show("translation");view=show("ai")
    assert "no_korean" not in [a.key for a in view.asks()]                                     # done in the book
