"""Minimal environment smoke entrypoint; no game data access."""
import sys
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QWidget


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    smoke = "--smoke" in args
    app = QApplication([sys.argv[0]])
    window = QWidget()
    window.setWindowTitle("DD Viewer — Environment Check")
    window.resize(800, 500)
    window.show()
    if smoke:
        QTimer.singleShot(0, app.quit)
    return app.exec()
