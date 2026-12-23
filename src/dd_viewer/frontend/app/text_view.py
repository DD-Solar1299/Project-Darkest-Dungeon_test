"""Resource Manager > texts: translation, colours and fonts of the same book."""
from PySide6.QtWidgets import QVBoxLayout,QWidget
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.app.text_fonts_view import TextFontsView
from dd_viewer.frontend.app.text_translation_view import TextTranslationView
from dd_viewer.frontend.app.translation_panel import ROUTE as TRANSLATION_ROUTE
from dd_viewer.frontend.components.primitives import SegmentChoice

PARTS=("translation","colours","fonts")


class TextView(QWidget):
    def __init__(self,shell,bridge,book,texts,colours,fonts,ask):
        super().__init__()
        self.setObjectName("resourceText")
        self.shell,self.book=shell,book
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.mode=SegmentChoice();self.mode.setObjectName("textMode")
        for part in PARTS:
            self.mode.addItem("",part)
        root.addWidget(self.mode)
        self.colours=TextColoursView(shell,book,colours,ask,self.show_text)
        self.translation=TextTranslationView(shell,bridge,book,texts,self.colours)
        self.fonts=TextFontsView(shell,book,fonts,ask,self.show_text)
        self.parts={"translation":self.translation,"colours":self.colours,"fonts":self.fonts}
        for part in self.parts.values():
            root.addWidget(part,1)
        self.reload=False
        self.mode.currentIndexChanged.connect(lambda *_:self.show_mode())
        self.colours.hide();self.fonts.hide()

    def translate(self):
        for i,part in enumerate(PARTS):
            self.mode.setItemText(i,self.shell.ui("alpha.resource.text."+part))
        self.translation.translate();self.colours.translate();self.fonts.translate()

    def say(self,text):
        self.parts[self.mode.currentData()].status.setText(text)

    def show_mode(self,reload=False):
        """``reload``: the registered sources changed since the tables were read."""
        part=self.mode.currentData()
        self.colours.setVisible(part=="colours");self.fonts.setVisible(part=="fonts")
        if reload:
            self.translation.loaded=False
        if reload:
            self.colours.page=self.fonts.page=None
        self.translation.show_route(TRANSLATION_ROUTE if part=="translation" else "")
        # One read at a time: the translation preview needs the colours too.
        (self.fonts if part=="fonts" else self.colours).present(False)

    def show_text(self,key):
        self.translation.query.setText(key)
        self.translation.loaded=False
        self.mode.setCurrentIndex(self.mode.findData("translation"))
