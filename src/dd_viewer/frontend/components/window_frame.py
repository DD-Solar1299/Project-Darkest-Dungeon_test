"""Colored window titles, so dialogs look like part of the program.

dress() gives our own dialogs a title strip (drag to move, close button, border).
TitleBarColors colors the Windows 11 title bar of everything else (main window, message boxes);
other systems keep their normal title bar.
"""
import sys
from PySide6.QtCore import QEvent,QObject,Qt
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import QFrame,QHBoxLayout,QLabel,QToolButton
from dd_viewer.frontend.components.icons import icon
from dd_viewer.frontend.components.theme import DARK,LIGHT


def _colors(widget):
    # The window palette carries the active theme; brand colors are not palette roles.
    return DARK if widget.palette().window().color().lightness()<128 else LIGHT


class DialogHeader(QFrame):
    def __init__(self,dialog):
        super().__init__(dialog)
        self.dialog=dialog
        self.setObjectName("dialogHeader")
        self.setFixedHeight(44)
        row=QHBoxLayout(self)
        row.setContentsMargins(16,0,8,0)
        self.title=QLabel(dialog.windowTitle())
        self.title.setTextFormat(Qt.TextFormat.PlainText)
        row.addWidget(self.title,1)
        self.close_button=QToolButton()
        self.close_button.setObjectName("dialogClose")
        self.close_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.close_button.setIcon(icon("close",DARK["on_brand"]))
        self.close_button.setFixedSize(30,30)
        self.close_button.clicked.connect(dialog.close)
        row.addWidget(self.close_button)
        dialog.installEventFilter(self)

    def mousePressEvent(self,event):
        handle=self.window().windowHandle()
        if event.button()==Qt.MouseButton.LeftButton and handle is not None:
            handle.startSystemMove()
            event.accept()

    def eventFilter(self,watched,event):
        if watched is self.dialog:
            if event.type()==QEvent.Type.WindowTitleChange:
                self.title.setText(self.dialog.windowTitle())
            elif event.type()==QEvent.Type.Paint:
                painter=QPainter(self.dialog)
                painter.setPen(QPen(QColor(_colors(self.dialog)["brand"]),2))
                painter.drawRect(self.dialog.rect().adjusted(1,1,-1,-1))
                painter.end()
        return False


def dress(dialog):
    """Call once after the dialog has its layout and before it is shown."""
    dialog.setWindowFlag(Qt.WindowType.FramelessWindowHint,True)
    dialog.setSizeGripEnabled(True)
    dialog.layout().setContentsMargins(18,16,18,16)
    header=DialogHeader(dialog)
    dialog.layout().setMenuBar(header)
    dialog.dialog_header=header
    return header


class TitleBarColors(QObject):
    """Application event filter. Uses only the documented DWM caption attributes of Windows 11."""
    CAPTION,TEXT=35,36

    def eventFilter(self,watched,event):
        if event.type()==QEvent.Type.Show and watched.isWidgetType() and watched.isWindow():
            self.apply(watched)
        return False

    def apply(self,window):
        if sys.platform!="win32" or window.windowFlags()&Qt.WindowType.FramelessWindowHint:
            return
        import ctypes
        colors=_colors(window)
        for attribute,name in ((self.CAPTION,"brand"),(self.TEXT,"on_brand")):
            color=QColor(colors[name])
            value=ctypes.c_int(color.red()|color.green()<<8|color.blue()<<16)
            # Older Windows answers with an error code and keeps its own title bar.
            ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(window.winId())),attribute,ctypes.byref(value),4)
