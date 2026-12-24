"""Rows of controls wrap for long words, and the top bar never cuts the page name in the middle."""
import gc
import os

os.environ.setdefault("QT_QPA_PLATFORM","offscreen")

import pytest
from PySide6.QtWidgets import QApplication,QHBoxLayout,QLabel,QPushButton,QVBoxLayout,QWidget

from dd_viewer.frontend.components.wrap_row import LongCheckBox,WrapRow

app=QApplication.instance() or QApplication([])


def page(words,width,stretch=False):
    holder=QWidget()
    outer=QVBoxLayout(holder)
    row=WrapRow()
    buttons=[QPushButton(word) for word in words]
    for button in buttons:
        row.addWidget(button)
    if stretch:
        row.addStretch(1)
    outer.addLayout(row)
    outer.addStretch(1)
    holder.resize(width,400)
    holder.show()
    app.processEvents()
    return holder,buttons


def test_short_words_stay_on_one_line():
    holder,buttons=page(["One","Two","Three"],700)
    assert len({b.y() for b in buttons})==1
    assert [b.x() for b in buttons]==sorted(b.x() for b in buttons)


def test_long_words_continue_on_the_next_line_without_overlap():
    holder,buttons=page(["A rather long button name %d"%n for n in range(6)],420)
    assert len({b.y() for b in buttons})>1
    assert holder.minimumSizeHint().width()<420
    for i,one in enumerate(buttons):
        assert one.geometry().right()<=holder.width() and one.width()>=one.minimumSizeHint().width()
        assert not any(one.geometry().intersects(two.geometry()) for two in buttons[i+1:])


def test_hidden_controls_take_no_room_and_stretch_keeps_natural_widths():
    holder,buttons=page(["One","Two","Three"],700,stretch=True)
    assert all(b.width()<=b.sizeHint().width()+1 for b in buttons)
    before=buttons[2].x()
    buttons[0].hide()
    app.processEvents()
    assert buttons[2].x()<before


def test_a_control_can_be_put_between_others():
    holder,buttons=page(["One","Three"],700)
    second=QPushButton("Two")
    holder.layout().itemAt(0).insertWidget(1,second)
    second.show()
    app.processEvents()
    assert buttons[0].x()<second.x()<buttons[1].x()


def test_label_and_control_pairs_survive_garbage_collection():
    holder=QWidget()
    outer=QVBoxLayout(holder)
    row=WrapRow()
    for n in range(4):
        pair=QHBoxLayout()
        pair.addWidget(QLabel("Label %d"%n))
        pair.addWidget(QPushButton("A longer control %d"%n))
        row.addLayout(pair)
    outer.addLayout(row)
    del pair,row,outer
    gc.collect()
    holder.resize(300,400)
    holder.show()
    app.processEvents()
    labels=holder.findChildren(QLabel)
    assert len(labels)==4 and len({x.y() for x in labels})>1
    holder.deleteLater()
    app.processEvents()


def test_long_check_box_keeps_its_sentence():
    sentence="I confirm that "+"this is a rather long sentence "*6
    box=LongCheckBox(sentence)
    assert box.text()==sentence and box.sizeHint().width()<LongCheckBox.LINE+60
    box.setText("Short")
    assert box.text()=="Short"


@pytest.mark.parametrize("language",["english","de","ru","fr"])
def test_location_button_shows_whole_words(language):
    from dd_viewer.backend.services.common.navigation import RouteRegistry
    from dd_viewer.bootstrap import APP_ROUTES,create_preferences,module_routes
    from dd_viewer.modules import modules
    from dd_viewer.frontend.app.shell import AppShell
    navigation=RouteRegistry(enabled_routes=(*APP_ROUTES,*module_routes()),extensions=modules())
    _,settings=create_preferences(navigation,ui_language=language)
    shell=AppShell(navigation,"test",settings_service=settings)
    shell.resize(1280,900)
    shell.show()
    for route in ("analysis.performance","hero.settings","home"):
        shell.open_route(route)
        app.processEvents()
        text=shell.current.text()
        full,label=shell._location
        assert shell.current.toolTip()==full and shell.current.accessibleName()==full
        # Fonts differ between systems: whole words where they fit, otherwise cut only at the end.
        assert text in (full,label) or (text.endswith("…") and label.startswith(text[:-1].rstrip()) and len(text)>4)
        assert shell.current.fontMetrics().horizontalAdvance(text)<shell.current.width()
    shell._location=("Group : "+"Very long page name "*9,"Very long page name "*9)
    shell.fit_location()
    assert shell.current.text().startswith("Very long") and shell.current.text().endswith("…")
    assert shell.current.fontMetrics().horizontalAdvance(shell.current.text())<shell.current.width()
    shell.close()
