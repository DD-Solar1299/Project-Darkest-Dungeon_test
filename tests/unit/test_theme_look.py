"""New program look (2026-12-22): readable colors, embedded images, icons and sidebar state."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import re
import pytest
from PySide6.QtCore import QFile
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QApplication,QToolButton
from dd_viewer.frontend.components.icons import KEYS,icon,set_icon,tint
from dd_viewer.frontend.components.theme import DARK,LIGHT,stylesheet


def contrast(a,b):
    def luminance(name):
        parts=[v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in QColor(name).getRgbF()[:3]]
        return .2126*parts[0]+.7152*parts[1]+.0722*parts[2]
    x,y=sorted((luminance(a),luminance(b)),reverse=True)
    return (x+.05)/(y+.05)


@pytest.mark.parametrize("colors",(DARK,LIGHT))
def test_text_is_readable_on_every_surface(colors):
    for text in ("text_primary","text_muted"):
        for surface in ("bg_app","surface_panel","surface_sidebar","surface_raised","surface_input"):
            assert contrast(colors[text],colors[surface])>=4.5,(text,surface)
    for text,surface in (("on_accent","accent"),("on_accent","accent_hover"),("selection_text","accent_soft"),
            ("warning","accent_soft"),("warning","surface_panel"),("success","bg_app"),("error","bg_app"),
            ("info","bg_app"),("accent","surface_panel"),("on_brand","brand"),("on_brand","brand_deep"),
            ("on_brand_muted","brand"),("brand_text","brand_soft"),("brand_text","surface_sidebar"),("text_muted","brand_soft")):
        assert contrast(colors[text],colors[surface])>=4.5,(text,surface)
    assert contrast(colors["border_focus"],colors["bg_app"])>=3


def test_stylesheet_images_are_embedded():
    for theme in ("dark","light"):
        paths=set(re.findall(r"url\((:[^)]+)\)",stylesheet(theme)))
        assert len(paths)==4
        for path in paths:
            assert QFile.exists(path) and QFile.exists(path.replace(".png","@2x.png"))


def test_icons_draw_and_follow_theme():
    app=QApplication.instance() or QApplication([])
    for key in KEYS:
        assert icon(key,"#ffffff").pixmap(24,24).toImage()!=icon("unknown","#000000").pixmap(24,24).toImage()
    button=QToolButton()
    button.setText("★")
    set_icon(button,"star_filled",tone="accent")
    tint(button,DARK)
    dark=button.icon().pixmap(20,20).toImage().pixelColor(10,10).name()
    tint(button,LIGHT)
    assert dark==DARK["accent"] and button.icon().pixmap(20,20).toImage().pixelColor(10,10).name()==LIGHT["accent"]
    assert button.text()=="★"


def test_dialog_title_strip_follows_title_and_closes():
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QDialog,QVBoxLayout
    from dd_viewer.frontend.components.window_frame import dress
    app=QApplication.instance() or QApplication([])
    dialog=QDialog()
    QVBoxLayout(dialog)
    header=dress(dialog)
    dialog.setWindowTitle("<b>제목</b>")
    dialog.show()
    app.processEvents()
    assert header.title.text()=="<b>제목</b>" and header.title.textFormat()==Qt.TextFormat.PlainText
    assert header.isVisible() and header.width()==dialog.width()
    header.close_button.click()
    assert not dialog.isVisible()


def test_sidebar_follows_page_and_notice_takes_no_space_when_empty():
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.frontend.app.shell import AppShell
    app=QApplication.instance() or QApplication([])
    window=AppShell(RouteRegistry(enabled_routes=("home","hero.list")),"test")
    try:
        window.show()
        assert window.notice.isHidden() and window.page_title.isHidden() and not window.camp.isHidden()
        assert window.open_route("hero.list").supported
        hero=next(g for g in window.groups if g.group.group_id=="hero")
        active=[b for r,b in hero.items if b.property("activeRoute")]
        assert [b.objectName() for b in active]==["route_hero.list"] and hero.button.property("insideGroup")
        assert not window.page_title.isHidden() and window.home_card.isHidden()
        window.open_route("no.such.route")
        assert not window.notice.isHidden() and window.notice.text()
        window.go_back()
        assert window.notice.isHidden() and not hero.button.property("insideGroup")
    finally:
        window.close()


def test_dialog_header_survives_garbage_collection(monkeypatch):
    """A dialog that Python collects still sends Qt events while it is taken apart."""
    import gc,sys
    from PySide6.QtWidgets import QDialog,QLabel,QVBoxLayout
    from dd_viewer.frontend.components.window_frame import dress
    app=QApplication.instance() or QApplication([])
    errors=[]
    monkeypatch.setattr(sys,"excepthook",lambda *a:errors.append(a[1]))
    monkeypatch.setattr(sys,"unraisablehook",lambda a:errors.append(a.exc_value))
    gc.collect();app.processEvents();errors.clear()
    dialog=QDialog();QVBoxLayout(dialog).addWidget(QLabel("x"));dress(dialog)
    dialog.show();app.processEvents();dialog.close()
    dialog.itself=dialog
    del dialog
    gc.collect();app.processEvents()
    assert errors==[]
