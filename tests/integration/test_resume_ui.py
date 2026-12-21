"""SCN-RESUME page, Qt offscreen, synthetic Save files in tmp_path only."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from PySide6.QtWidgets import QApplication
from dd_viewer.backend.services.common.navigation import RouteRegistry
from dd_viewer.backend.services.common.resume import ResumeService
from dd_viewer.backend.settings.resume_notes_storage import FileResumeNotesStorage
from dd_viewer.bootstrap import create_preferences
from dd_viewer.frontend.app.shell import AppShell
from dd_viewer.shared.models.address import Address
from tests.unit.test_save_resume import roster,estate,campaign,write_profile

app=QApplication.instance() or QApplication([])


def make_window(resume=None,routes=("favorites","resume")):
    nav=RouteRegistry(enabled_routes=routes)
    favorites,settings=create_preferences(nav,ui_language="koreana")
    return AppShell(nav,"test",None,favorites=favorites,settings_service=settings,resume=resume)


def test_resume_reached_from_home_door_and_address():
    w=make_window()
    door=dict(w.home_purpose.target_buttons["f"])[Address("resume")]
    assert door.isEnabled()
    door.click()
    assert w.state.active_route=="resume" and not w.resume_panel.isHidden()
    assert w.resume_panel.status.text()==w.ui("alpha.resume.no_folder") and not w.resume_panel.reread.isEnabled()
    assert w.resume_panel.read() is None
    assert all(not b.isEnabled() for b in w.resume_panel.jump_buttons.values())  # V2 viewers not built yet
    w.go_back()
    assert w.resume_panel.isHidden()
    w.close()
    hidden=make_window(routes=("favorites",))
    assert hidden.resume_panel is None and not dict(hidden.home_purpose.target_buttons["f"])[Address("resume")].isEnabled()
    hidden.close()


def test_resume_reads_summary_highlights_and_keeps_notes(tmp_path):
    save=write_profile(tmp_path/"profile_0",**{"persist.roster.json":roster(),"persist.estate.json":estate(),
                                               "persist.campaign_log.json":campaign()})
    before=sorted((p.name,p.read_bytes()) for p in save.iterdir())
    service=ResumeService(FileResumeNotesStorage(tmp_path/"app"))
    w=make_window(service)
    w.open_address("dd1://resume")
    panel=w.resume_panel
    panel.set_folder(str(save))
    result=panel.read()
    assert result.status.value=="OK" and panel.table.rowCount()==3
    assert panel.table.item(0,0).text()=="Reynauld" and panel.table.item(0,1).text()=="crusader"
    assert panel.table.item(1,0).text().startswith("⚠")  # stress 85 >= default 60
    assert panel.table.item(2,1).text().startswith("#")  # unknown modded class hash, not guessed
    assert "17" in panel.overview.text() and "gold 4250" in panel.overview.text() and "weald" in panel.overview.text()
    panel.threshold.setValue(90)
    assert not panel.table.item(1,0).text().startswith("⚠")
    panel.table.selectRow(0)
    panel.hero_note.setText("crypts tank")
    panel.save_hero_note()
    panel.note.setPlainText("buy 12 torches")
    panel.save_note()
    assert panel.table.item(0,6).text()=="crypts tank" and panel.note_status.text()==w.ui("alpha.resume.saved")
    w.close()
    assert sorted((p.name,p.read_bytes()) for p in save.iterdir())==before  # Save untouched
    again=make_window(ResumeService(FileResumeNotesStorage(tmp_path/"app")))
    again.open_address("dd1://resume")
    p2=again.resume_panel
    assert p2.threshold.value()==90 and p2.note.toPlainText()=="buy 12 torches" and p2.table.rowCount()==0  # no auto read
    p2.read()
    assert p2.table.item(0,6).text()=="crypts tank"
    again.close()


def test_resume_partial_and_error_messages(tmp_path):
    w=make_window()
    w.open_address("dd1://resume")
    panel=w.resume_panel
    panel.set_folder(str(tmp_path/"missing"))
    panel.read()
    assert panel.status.text()==w.ui("alpha.resume.folder_invalid")
    save=write_profile(tmp_path/"p",**{"persist.estate.json":estate()})
    panel.set_folder(str(save))
    panel.read()
    assert w.ui("alpha.resume.unknown") in panel.overview.text() and panel.table.rowCount()==0
    assert w.ui("alpha.resume.file_missing") in panel.sources.text()
    w.close()
