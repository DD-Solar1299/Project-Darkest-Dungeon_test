"""Reuse A13 card copy flow for one exact registered related file."""
from types import SimpleNamespace
from PySide6.QtWidgets import QDialog,QVBoxLayout
from dd_viewer.frontend.app.hero_copy import HeroCopyPanel
from dd_viewer.frontend.components.window_frame import dress

class HeroFileCopyDialog(QDialog):
    def __init__(self,panel,file):
        super().__init__(panel)
        self.panel=panel
        self.shell=panel.shell
        self.bridge=panel.bridge
        self.item=SimpleNamespace(record_ref=panel.expected[0])
        self.context=SimpleNamespace(index_revision=panel.expected[1])
        self.setWindowTitle(self.shell.ui("label.import_registered_file_isolated_workspace"))
        self.resize(800,500)
        layout=QVBoxLayout(self)
        self.copy_panel=HeroCopyPanel(self,selected_file=file)
        layout.addWidget(self.copy_panel)
        dress(self)

    @property
    def invalid(self):return self.panel.stale

    def t(self,ko,en):return self.panel.t(ko,en)

    def done(self,result):
        if self.copy_panel.blocks_close():return
        super().done(result)
