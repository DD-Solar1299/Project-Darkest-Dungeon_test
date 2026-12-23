"""Tab names with & are shown whole instead of turning the next letter into a shortcut."""
import pytest

pytest.importorskip("PySide6")
from PySide6.QtWidgets import QApplication

from dd_viewer.frontend.components.primitives import SegmentChoice


def test_ampersand_in_tab_names():
    app = QApplication.instance() or QApplication([])
    tabs = SegmentChoice()
    tabs.addItem("Sound & video", "media")
    assert tabs.tabText(0) == "Sound && video" and tabs.itemText(0) == "Sound & video"
    tabs.setItemText(0, "Pictures & skins")
    assert tabs.tabText(0) == "Pictures && skins" and tabs.itemText(0) == "Pictures & skins"
    tabs.close()
