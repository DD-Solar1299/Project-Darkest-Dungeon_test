"""Resource Manager > texts: everything about the texts of one book, and the user's word list and tone guide."""
from PySide6.QtWidgets import QVBoxLayout,QWidget
from dd_viewer.frontend.app.text_ai_view import TextAiView
from dd_viewer.frontend.app.text_colours_view import TextColoursView
from dd_viewer.frontend.app.text_fonts_view import TextFontsView
from dd_viewer.frontend.app.text_glossary_view import TextGlossaryView
from dd_viewer.frontend.app.text_guide_view import TextGuideView
from dd_viewer.frontend.app.text_problems_view import TextProblemsView
from dd_viewer.frontend.app.text_translation_view import TextTranslationView
from dd_viewer.frontend.app.translation_panel import ROUTE as TRANSLATION_ROUTE
from dd_viewer.frontend.components.primitives import SegmentChoice

PARTS=("translation","glossary","colours","fonts","problems","guide","ai")


class TextView(QWidget):
    def __init__(self,shell,bridge,book,texts,colours,fonts,glossary,ask,desk):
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
        self.glossary=TextGlossaryView(shell,glossary,ask,self.show_text)
        self.translation=TextTranslationView(shell,bridge,book,texts,self.colours,self.glossary,desk)
        self.fonts=TextFontsView(shell,book,fonts,ask,self.show_text)
        self.problems=TextProblemsView(shell,bridge,book,desk,self.show_book)
        self.guide=TextGuideView(shell,desk)
        self.ai=TextAiView(shell,book,desk,self.translation.shown_rows)
        self.parts={part:getattr(self,part) for part in PARTS}
        for part in self.parts.values():
            root.addWidget(part,1)
        self.reload=False
        self.mode.currentIndexChanged.connect(lambda *_:self.show_mode())
        self.show_part("translation")

    def translate(self):
        for i,part in enumerate(PARTS):
            self.mode.setItemText(i,self.shell.ui("alpha.resource.text."+part))
        for view in self.parts.values():
            view.translate()

    def say(self,text):
        self.parts[self.mode.currentData()].status.setText(text)

    def show_mode(self,reload=False):
        """``reload``: the registered sources changed since the tables were read."""
        part=self.mode.currentData()
        self.show_part(part)
        if reload:
            self.translation.loaded=False
            self.colours.page=self.fonts.page=None
            self.problems.present(True)
        self.translation.show_route(TRANSLATION_ROUTE if part=="translation" else "")
        # One read at a time: the translation preview needs the colours too.
        (self.colours if part=="translation" else self.parts[part]).present(False)

    def show_part(self,part):
        for name,view in self.parts.items():
            if name!="translation":              # shown and hidden by its route
                view.setVisible(name==part)

    def show_text(self,key):
        self.translation.query.setText(key)
        self.translation.loaded=False
        self.mode.setCurrentIndex(self.mode.findData("translation"))

    def show_book(self,reference,target):
        """The translation table on the texts that stand in the open book."""
        self.translation.show_book(reference,target)
        self.mode.setCurrentIndex(self.mode.findData("translation"))
