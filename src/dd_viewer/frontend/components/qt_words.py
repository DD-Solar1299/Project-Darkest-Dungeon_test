"""Qt's own words, such as the buttons of a question or the color dialog, in the program language."""
from PySide6.QtCore import QCoreApplication,QLibraryInfo,QTranslator

_FILES={"ko":"ko","ko-x-project":"ko","ja":"ja","zh-CN":"zh_CN","zh-TW":"zh_TW","fr":"fr","de":"de","es-ES":"es",
    "it":"it","ru":"ru","pl":"pl","cs":"cs","pt-BR":"pt_BR"}
_translator=None     # the one in use; Qt does not keep it alive
_language=None


def use_qt_words(language):
    """Switch Qt's words to this language; English, or a missing file, gives Qt's English. True when a file is in use."""
    global _translator,_language
    app=QCoreApplication.instance()
    if app is None or language==_language and (_translator is None or _translator.parent() is app):
        return _translator is not None
    if _translator is not None:
        QCoreApplication.removeTranslator(_translator)
    _translator,_language=None,language
    name=_FILES.get(language)
    if name is None:
        return False
    translator=QTranslator(app)
    if translator.load("qtbase_"+name,QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)):
        QCoreApplication.installTranslator(translator)
        _translator=translator
    return _translator is not None
