"""Resource Manager > texts: translation and colours of the same book."""
from PySide6.QtWidgets import QVBoxLayout,QWidget
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.app.text_translation_view import TextTranslationView
from dd_viewer.frontend.app.translation_panel import ROUTE as TRANSLATION_ROUTE
from dd_viewer.frontend.components.primitives import SegmentChoice

PARTS=("translation","colours")


class TextView(QWidget):
    def __init__(self,shell,bridge,book,texts,colours,ask):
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
        root.addWidget(self.translation,1);root.addWidget(self.colours,1)
        self.reload=False
        self.mode.currentIndexChanged.connect(lambda *_:self.show_mode())
        self.colours.hide()

    def translate(self):
        for i,part in enumerate(PARTS):
            self.mode.setItemText(i,self.shell.ui("alpha.resource.text."+part))
        self.translation.translate();self.colours.translate()

    def say(self,text):
        (self.colours if self.mode.currentData()=="colours" else self.translation).status.setText(text)

    def show_mode(self,reload=False):
        """``reload``: the registered sources changed since the tables were read."""
        colours=self.mode.currentData()=="colours"
        self.colours.setVisible(colours)
        if reload:
            self.translation.loaded=False
        self.translation.show_route("" if colours else TRANSLATION_ROUTE)
        self.colours.present(reload)        # the translation preview needs the colours too

    def show_text(self,key):
        self.translation.query.setText(key)
        self.translation.loaded=False
        self.mode.setCurrentIndex(self.mode.findData("translation"))
