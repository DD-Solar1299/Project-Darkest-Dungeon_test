"""Provisional semantic theme mapping. Existing colors retained, not Figma approval."""
from types import MappingProxyType

DARK=MappingProxyType({
    "bg_app":"#20242b","surface_panel":"#292e36","surface_sidebar":"#242932",
    "surface_raised":"#39424f","text_primary":"#e0e4eb","text_disabled":"#a0a6b0",
    "border_default":"#525a66","border_divider":"#444b55","border_focus":"#87a9df",
    "warning":"#e0b978","success":"#83cba5","error":"#f3a4a4","info":"#a5c7f5",
    "selection_text":"#e0e4eb",
})
LIGHT=MappingProxyType({
    "bg_app":"#f7f8fa","surface_panel":"#e8edf3","surface_sidebar":"#eef1f5",
    "surface_raised":"#d7e1f0","text_primary":"#20242b","text_disabled":"#6d7581",
    "border_default":"#a7b1be","border_divider":"#b8c1cc","border_focus":"#3566a8",
    "warning":"#79500e","success":"#1e6944","error":"#972e34","info":"#285c9b",
    "selection_text":"#20242b",
})
# Existing logical dimensions; values remain visual candidates.
SPACING=MappingProxyType({"xs":4,"s":8,"m":12,"l":16,"xl":24})
TYPE_SIZE=MappingProxyType({"caption":12,"body":14,"panel":16,"title":20})


def tokens(theme,*,system_dark):
    if theme not in ("dark","light","system"):
        raise ValueError("unsupported theme")
    return DARK if theme=="dark" or (theme=="system" and system_dark) else LIGHT


def stylesheet(theme,*,system_dark=True):
    c=tokens(theme,system_dark=system_dark)
    return f"""
        QMainWindow,QWidget {{ background:{c['bg_app']}; color:{c['text_primary']}; }}
        QFrame#toolbar,QFrame#pinnedBar,QFrame#statusbar,QFrame[component="summaryCard"] {{ background:{c['surface_panel']}; }}
        QFrame#sidebar {{ background:{c['surface_sidebar']}; }}
        QToolButton,QPushButton {{ padding:5px 8px; border:1px solid {c['border_default']}; border-radius:3px; }}
        QFrame#sidebar QToolButton {{ text-align:left; border-color:transparent; }}
        QFrame#sidebar QToolButton[activeRoute="true"] {{ background:{c['surface_raised']}; border:1px solid {c['border_focus']}; font-weight:bold; }}
        QFrame#pinnedBar QToolButton[activeRoute="true"] {{ background:{c['surface_raised']}; border:1px solid {c['border_focus']}; }}
        QFrame#sidebar QScrollBar:vertical {{ width:5px; background:transparent; }}
        QFrame#sidebar QScrollBar::handle:vertical {{ background:{c['border_divider']}; min-height:24px; }}
        QFrame#sidebar QScrollBar::add-line:vertical,QFrame#sidebar QScrollBar::sub-line:vertical {{ height:0; }}
        QPushButton {{ border-color:{c['border_default']}; }}
        QPushButton[actionRole="primary"]:enabled {{ background:{c['surface_raised']}; border-color:{c['border_focus']}; font-weight:bold; }}
        QPushButton[actionRole="secondary"]:enabled {{ border-color:{c['border_default']}; }}
        QPushButton[intentSelected="true"]:enabled {{ background:{c['surface_raised']}; border-color:{c['border_focus']}; font-weight:bold; }}
        QPushButton[actionRole="primary"]:focus,QPushButton[intentSelected="true"]:focus {{ border:2px solid {c['border_focus']}; }}
        QDialog#shortcutDialog QToolButton {{ border-color:{c['border_default']}; border-radius:6px; padding:8px; }}
        QToolButton:hover,QPushButton:hover,QTabBar::tab:hover {{ background:{c['surface_raised']}; }}
        QToolButton:pressed,QPushButton:pressed {{ background:{c['surface_panel']}; border-color:{c['border_focus']}; }}
        QToolButton:focus,QPushButton:focus,QLineEdit:focus,QComboBox:focus,QPlainTextEdit:focus,
        QListWidget:focus,QTabBar::tab:focus,QCheckBox:focus {{ border:1px solid {c['border_focus']}; }}
        QToolButton:disabled,QPushButton:disabled,QLineEdit:disabled,QComboBox:disabled,QCheckBox:disabled {{
            color:{c['text_disabled']}; }}
        QLabel#pageTitle {{ font-size:{TYPE_SIZE['title']}px; font-weight:bold; }}
        QLabel#camp {{ background:{c['surface_panel']}; border:1px solid {c['border_divider']}; }}
        QLabel#notice {{ color:{c['warning']}; }}
        QLineEdit,QComboBox,QPlainTextEdit,QListWidget {{ border:1px solid {c['border_default']}; padding:4px; }}
        QListWidget::item:selected,QTabBar::tab:selected {{ background:{c['surface_raised']}; color:{c['selection_text']}; }}
        QLabel[statusBadge="true"] {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; padding:4px; }}
        QLabel[dataState="ERROR"],QLabel[dataState="UNAVAILABLE"] {{ color:{c['error']}; }}
        QLabel[dataState="PARTIAL"],QLabel[dataState="STALE"],QLabel[dataState="UNSUPPORTED"] {{ color:{c['warning']}; }}
        QLabel[dataState="LOADING"] {{ color:{c['info']}; }}
        QLabel[dataState="READY"] {{ color:{c['success']}; }}
        QToolTip {{ color:{c['text_primary']}; background:{c['surface_panel']}; border:1px solid {c['border_default']}; }}
    """
