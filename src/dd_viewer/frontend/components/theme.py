"""Program look: one set of semantic tokens drives stylesheet, palette, icons and banner.

"Console" look (2026-12-22, after the user's two admin-page references): a solid night-blue
top bar, a tree menu, white work panels with colored title strips, folder tabs and dialogs with
a colored title. Ember is the single highlight color. Screens never hard-code colors; they use
the tokens here or the widget properties the stylesheet understands (component, actionRole, tone).
"""
import re
from types import MappingProxyType
from PySide6.QtGui import QColor,QPalette
from dd_viewer.frontend.components import theme_images  # noqa: F401  registers :/dd_viewer/theme images

DARK=MappingProxyType({
    "bg_app":"#15171e","surface_panel":"#1f222c","surface_sidebar":"#1a1d26",
    "surface_raised":"#2c303d","surface_hover":"#383d4d","surface_input":"#191c24",
    "text_primary":"#e8eaf0","text_muted":"#a9b0c0","text_disabled":"#7b8294",
    "border_default":"#3c4254","border_divider":"#2b2f3c","border_focus":"#eaa95e",
    "brand":"#38436b","brand_deep":"#2c3557","on_brand":"#f3f5fb","on_brand_muted":"#c3cbe2",
    "flame":"#f2ad62","brand_soft":"#282d3f","brand_text":"#b7c3ec",
    "accent":"#eaa95e","accent_hover":"#f3bb79","accent_soft":"#3a3029","on_accent":"#23180b",
    "scroll_handle":"#4a5166",
    "warning":"#ecc27a","success":"#8fce9f","error":"#f59c90","info":"#a5c3ee",
    "selection_text":"#f8e3c8",
})
LIGHT=MappingProxyType({
    "bg_app":"#e9ecf2","surface_panel":"#ffffff","surface_sidebar":"#f8f9fb",
    "surface_raised":"#e9ecf3","surface_hover":"#dbe0eb","surface_input":"#ffffff",
    "text_primary":"#232936","text_muted":"#566074","text_disabled":"#8b93a4",
    "border_default":"#c5ccda","border_divider":"#dce1ea","border_focus":"#a15513",
    "brand":"#36426f","brand_deep":"#29335a","on_brand":"#ffffff","on_brand_muted":"#ced5ea",
    "flame":"#f2ad62","brand_soft":"#e7eaf5","brand_text":"#2f3b68",
    "accent":"#a15513","accent_hover":"#86450d","accent_soft":"#fbead7","on_accent":"#ffffff",
    "scroll_handle":"#b4bccb",
    "warning":"#7d5207","success":"#1f6a42","error":"#a22f2a","info":"#2a5a96",
    "selection_text":"#6b3506",
})
# Logical pixels.
SPACING=MappingProxyType({"xs":4,"s":8,"m":12,"l":16,"xl":24})
TYPE_SIZE=MappingProxyType({"caption":12,"body":13,"panel":15,"title":22})
RADIUS=MappingProxyType({"control":5,"card":8})
FONT_FAMILIES=("Pretendard","Noto Sans KR","Malgun Gothic","Segoe UI","Apple SD Gothic Neo","Noto Sans CJK KR")
# Chinese, Japanese and Korean draw the same character differently, so each starts with its own fonts.
# The rest of the list stays for the other languages' names. Fonts that are not installed are skipped.
_LATIN_FONTS=("Segoe UI","Helvetica Neue","Noto Sans")
_FONTS_FIRST=MappingProxyType({"ko":(),"ko-x-project":(),"ja":("Yu Gothic UI","Meiryo","Hiragino Sans","Noto Sans CJK JP"),
    "zh-CN":("Microsoft YaHei UI","Microsoft YaHei","PingFang SC","Noto Sans CJK SC"),
    "zh-TW":("Microsoft JhengHei UI","Microsoft JhengHei","PingFang TC","Noto Sans CJK TC")})


def font_families(language):
    """The fonts for this program language, best first."""
    return tuple(dict.fromkeys((*_FONTS_FIRST.get(language,_LATIN_FONTS),*FONT_FAMILIES)))


def _is_dark(theme,system_dark):
    if theme not in ("dark","light","system"):
        raise ValueError("unsupported theme")
    return theme=="dark" or (theme=="system" and system_dark)


_look=None       # AddonLook of the one look add-on in use, or None
_painted=None    # the tokens the program was last painted with


def set_look(look):
    """Change colors, text size and corners until the next call; None goes back to the program's own look."""
    global _look
    _look=look


def painted(widget):
    """Tokens for a window by its palette (brand colors are not palette roles)."""
    dark=widget.palette().window().color().lightness()<128
    if _painted is not None and dark==(QColor(_painted["bg_app"]).lightness()<128):
        return _painted
    return DARK if dark else LIGHT


def contrast(a,b):
    """WCAG contrast ratio of two #rrggbb colors."""
    def light(color):
        parts=[int(color[i:i+2],16)/255 for i in (1,3,5)]
        r,g,b=(v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4 for v in parts)
        return 0.2126*r+0.7152*g+0.0722*b
    high,low=sorted((light(a),light(b)),reverse=True)
    return (high+0.05)/(low+0.05)


# Text that must stay readable whatever a look changes: (text, background).
READABLE=(("text_primary","bg_app"),("text_primary","surface_panel"),("text_primary","surface_input"),
    ("text_primary","surface_sidebar"),("text_primary","surface_raised"),("text_muted","surface_sidebar"),
    ("text_muted","surface_panel"),("on_brand","brand"),("on_brand","brand_deep"),("on_accent","accent"),
    ("selection_text","accent_soft"),("brand_text","brand_soft"),("brand_text","surface_panel"))
MIN_CONTRAST=3.0


def look_problem(look):
    """"look_contrast" when a look would make some text unreadable, else None."""
    for base,changed in ((DARK,look.dark),(LIGHT,look.light)):
        colors={**base,**dict(changed)}
        if changed and any(contrast(colors[a],colors[b])<MIN_CONTRAST for a,b in READABLE):
            return "look_contrast"
    return None


def _mix(a,b,share):
    """``share`` of b in a."""
    parts=[(int(a[i:i+2],16),int(b[i:i+2],16)) for i in (1,3,5)]
    return "#"+"".join(f"{round(x+(y-x)*share):02x}" for x,y in parts)


def _on(color):
    return max(("#ffffff","#14161c"),key=lambda text:contrast(text,color))


def look_colors(dark,*,background=None,panel=None,text=None,brand=None,accent=None):
    """A full, matching token set from the few colors a person picks."""
    base=DARK if dark else LIGHT
    c={}
    if background or panel or text:
        back,area=background or base["bg_app"],panel or base["surface_panel"]
        ink=text or (base["text_primary"] if contrast(base["text_primary"],area)>=4.5 else _on(area))
        c.update(bg_app=back,surface_panel=area,surface_sidebar=_mix(area,back,0.35),surface_input=_mix(area,back,0.5) if dark else area,
            surface_raised=_mix(area,ink,0.08),surface_hover=_mix(area,ink,0.15),text_primary=ink,text_muted=_mix(ink,area,0.3),
            text_disabled=_mix(ink,area,0.5),border_default=_mix(area,ink,0.22),border_divider=_mix(area,ink,0.12),scroll_handle=_mix(area,ink,0.3))
    area,ink=c.get("surface_panel",base["surface_panel"]),c.get("text_primary",base["text_primary"])
    if brand or c:
        color=brand or base["brand"]
        c.update(brand=color,brand_deep=_mix(color,"#000000",0.2),on_brand=_on(color),on_brand_muted=_mix(_on(color),color,0.2),
            brand_soft=_mix(area,color,0.15),brand_text=_mix(ink,color,0.25))
    if accent or c:
        color=accent or base["accent"]
        c.update(accent=color,accent_hover=_mix(color,ink,0.2),accent_soft=_mix(area,color,0.18),on_accent=_on(color),
            border_focus=color,selection_text=_mix(ink,color,0.2))
    return c


def tokens(theme,*,system_dark):
    dark=_is_dark(theme,system_dark)
    base=DARK if dark else LIGHT
    changed=() if _look is None else (_look.dark if dark else _look.light)
    return MappingProxyType({**base,**dict(changed)}) if changed else base


def palette(theme,*,system_dark=True):
    """Same tokens for the parts Qt paints itself (scroll viewports, item views, links)."""
    global _painted
    c=_painted=tokens(theme,system_dark=system_dark)
    result=QPalette()
    role=QPalette.ColorRole
    for key,name in ((role.Window,"bg_app"),(role.WindowText,"text_primary"),(role.Base,"surface_input"),
            (role.AlternateBase,"surface_panel"),(role.Text,"text_primary"),(role.Button,"surface_raised"),
            (role.ButtonText,"text_primary"),(role.ToolTipBase,"surface_panel"),(role.ToolTipText,"text_primary"),
            (role.PlaceholderText,"text_disabled"),(role.Highlight,"accent"),(role.HighlightedText,"on_accent"),
            (role.Link,"accent"),(role.Mid,"border_default"),(role.Midlight,"border_divider"),
            (role.Light,"surface_hover"),(role.Dark,"border_default"),(role.BrightText,"error")):
        result.setColor(key,QColor(c[name]))
    for key in (role.WindowText,role.Text,role.ButtonText):
        result.setColor(QPalette.ColorGroup.Disabled,key,QColor(c["text_disabled"]))
    return result


def stylesheet(theme,*,system_dark=True,language="ko"):
    c=tokens(theme,system_dark=system_dark)
    image=":/dd_viewer/theme/"+("dark" if QColor(c["surface_input"]).lightness()<128 else "light")+"_"
    r,card=RADIUS["control"],RADIUS["card"]
    if _look is not None and _look.corner is not None:
        r,card=_look.corner,_look.corner and _look.corner+3
    fonts=",".join(f'"{name}"' for name in font_families(language))
    sheet=f"""
        QWidget {{ color:{c['text_primary']}; font-family:{fonts}; font-size:{TYPE_SIZE['body']}px; }}
        QMainWindow {{ background:{c['bg_app']}; }}
        QDialog,QWidget#quickLookupWindow {{ background:{c['surface_panel']}; }}
        QLabel,QCheckBox,QRadioButton {{ background:transparent; }}
        QScrollArea,QScrollArea > QWidget > QWidget {{ background:transparent; border:0; }}

        QFrame#toolbar {{ background:{c['brand']}; border:0; }}
        QFrame#pinnedBar {{ background:{c['surface_panel']}; border-bottom:1px solid {c['border_divider']}; }}
        QFrame#statusbar {{ background:{c['surface_panel']}; border-top:1px solid {c['border_default']}; }}
        QFrame#statusbar QLabel,QFrame#statusbar QToolButton {{ color:{c['text_muted']}; font-size:{TYPE_SIZE['caption']}px; }}
        QFrame#sidebar {{ background:{c['surface_sidebar']}; border-right:1px solid {c['border_default']}; }}
        QWidget[component="pagePanel"] {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; border-radius:{card}px; }}
        QFrame[component="summaryCard"] {{ background:{c['surface_panel']}; border:1px solid {c['border_divider']}; border-radius:{card}px; }}

        QToolButton,QPushButton {{ background:{c['surface_raised']}; border:1px solid {c['border_default']}; border-radius:{r}px; padding:6px 12px; }}
        QToolButton:hover,QPushButton:hover {{ background:{c['surface_hover']}; }}
        QToolButton:pressed,QPushButton:pressed {{ background:{c['accent_soft']}; }}
        QPushButton[actionRole="primary"]:enabled {{ background:{c['accent']}; color:{c['on_accent']}; font-weight:600; }}
        QPushButton[actionRole="primary"]:enabled:hover {{ background:{c['accent_hover']}; }}
        QPushButton[actionRole="secondary"]:enabled {{ border-color:{c['border_default']}; }}
        QPushButton[intentSelected="true"]:enabled {{ background:{c['brand']}; border-color:{c['brand']}; color:{c['on_brand']}; font-weight:600; }}
        QToolButton:focus,QPushButton:focus {{ border:1px solid {c['border_focus']}; }}
        QPushButton[actionRole="primary"]:focus,QPushButton[intentSelected="true"]:focus {{ border:2px solid {c['text_primary']}; }}
        QToolButton:disabled,QPushButton:disabled {{ background:transparent; border:1px solid {c['border_divider']}; color:{c['text_disabled']}; }}
        QToolButton::menu-indicator,QPushButton::menu-indicator {{ image:none; }}

        QFrame#toolbar QToolButton {{ background:transparent; border-color:transparent; color:{c['on_brand']}; padding:5px 8px; }}
        QFrame#toolbar QToolButton:hover {{ background:{c['brand_deep']}; }}
        QFrame#toolbar QToolButton:focus {{ border-color:{c['on_brand_muted']}; }}
        QFrame#toolbar QToolButton:disabled {{ border-color:transparent; color:{c['on_brand_muted']}; }}
        QFrame#toolbar QToolButton#brandButton {{ border-radius:0; font-size:15px; font-weight:600; text-align:left; padding:0 16px; }}
        QFrame#toolbar QToolButton#locationButton {{ font-size:15px; font-weight:600; text-align:left; }}
        QFrame#toolbar QFrame[component="separator"] {{ background:{c['on_brand_muted']}; border:0; }}
        QFrame#toolbar QLineEdit {{ background:{c['brand_deep']}; color:{c['on_brand']}; border:1px solid {c['on_brand_muted']}; padding:6px 12px; }}
        QFrame#toolbar QLineEdit:focus {{ border-color:{c['on_brand']}; }}
        QFrame#toolbar QLineEdit[joined="true"] {{ background:{c['surface_panel']}; color:{c['text_primary']}; border:1px solid {c['border_default']}; border-bottom-left-radius:0; border-bottom-right-radius:0; }}
        QFrame#toolbar QComboBox {{ background:transparent; color:{c['on_brand']}; border:1px solid {c['on_brand_muted']}; }}
        QFrame#toolbar QComboBox::down-arrow {{ image:url(:/dd_viewer/theme/brand_down.png); }}
        QFrame#toolbar QComboBox QAbstractItemView {{ color:{c['text_primary']}; }}

        QFrame#pinnedBar QToolButton {{ background:transparent; border-color:transparent; color:{c['brand_text']}; padding:4px 10px; }}
        QFrame#pinnedBar QToolButton:hover {{ background:{c['surface_hover']}; }}
        QFrame#pinnedBar QToolButton:focus {{ border-color:{c['border_focus']}; }}
        QFrame#pinnedBar QToolButton[activeRoute="true"] {{ background:{c['brand_soft']}; border-color:{c['brand']}; font-weight:600; }}
        QFrame#statusbar QToolButton {{ background:transparent; border-color:transparent; padding:3px 8px; }}
        QFrame#statusbar QToolButton:hover {{ background:{c['surface_hover']}; }}
        QFrame#statusbar QToolButton:focus {{ border-color:{c['border_focus']}; }}
        QFrame#statusbar QToolButton:disabled {{ border-color:transparent; }}

        QFrame#sidebar QFrame#menuGroup {{ background:transparent; border:0; border-bottom:1px solid {c['border_divider']}; }}
        QFrame#sidebar QToolButton {{ background:transparent; border-color:transparent; text-align:left; padding:4px 8px; }}
        QFrame#sidebar QToolButton:hover {{ background:{c['surface_hover']}; }}
        QFrame#sidebar QToolButton:focus {{ border-color:{c['border_focus']}; }}
        QFrame#sidebar QToolButton:disabled {{ border-color:transparent; }}
        QFrame#sidebar QToolButton[navLevel="group"] {{ color:{c['brand_text']}; font-size:14px; font-weight:600; }}
        QFrame#sidebar QToolButton[navLevel="group"][longName="true"] {{ font-size:12px; }}
        QFrame#sidebar QToolButton[navLevel="route"] {{ color:{c['text_muted']}; padding:3px 6px; }}
        QFrame#sidebar QToolButton[navLevel="route"]:disabled {{ color:{c['text_disabled']}; }}
        QFrame#sidebar QToolButton[navLevel="route"][activeRoute="true"] {{ background:{c['brand_soft']}; color:{c['brand_text']}; font-weight:700; }}

        QLabel#pageTitle {{ color:{c['brand_text']}; font-size:{TYPE_SIZE['title']}px; font-weight:700; }}
        QLabel#bannerTitle {{ color:#fbeedd; font-size:28px; font-weight:700; }}
        QLabel#bannerText {{ color:#dccfc6; }}
        QLabel#homePurposeHeading,QLabel#catalogTitle {{ color:{c['brand_text']}; font-size:18px; font-weight:700; }}
        QLabel#homePurposeTitle {{ background:{c['brand_soft']}; color:{c['brand_text']}; font-size:{TYPE_SIZE['panel']}px; font-weight:600; padding:9px 16px;
            border-bottom:1px solid {c['border_default']}; border-top-left-radius:{max(card-1,0)}px; border-top-right-radius:{max(card-1,0)}px; }}
        QToolButton[homeTile="true"] {{ background:{c['surface_panel']}; border:1px solid {c['border_divider']}; border-radius:{r}px; text-align:left; padding:8px 12px; }}
        QToolButton[homeTile="true"]:hover {{ background:{c['surface_hover']}; }}
        QToolButton[homeTile="true"]:focus {{ border-color:{c['border_focus']}; }}
        QToolButton[homeTile="true"][dropTarget="true"] {{ background:{c['accent_soft']}; border:1px solid {c['accent']}; }}
        QToolButton#homeRowButton {{ background:transparent; border-color:transparent; text-align:left; padding:2px 4px; }}
        QToolButton#homeRowButton:hover {{ background:{c['surface_hover']}; }}
        QToolButton#homeRowButton:focus {{ border-color:{c['border_focus']}; }}
        QToolButton#homeRowButton:disabled {{ border-color:transparent; }}
        QToolButton#homeArrange {{ background:transparent; border-color:transparent; color:{c['text_muted']}; padding:4px 8px; }}
        QToolButton#homeArrange:hover {{ background:{c['surface_hover']}; }}
        QToolButton#homeArrange:focus {{ border-color:{c['border_focus']}; }}
        QLabel#homeTotal {{ color:{c['text_primary']}; font-size:30px; font-weight:700; }}
        QFrame#homeDropArea {{ background:{c['surface_panel']}; border:2px dashed {c['border_default']}; border-radius:{card}px; }}
        QFrame#homeDropNote {{ background:{c['surface_panel']}; border:1px solid {c['success']}; border-radius:{r}px; }}
        QFrame#homeDropNote[refused="true"] {{ border-color:{c['error']}; }}
        QWidget#homeDropOverlay {{ background:{c['bg_app']}; }}
        QFrame#homeDropFrame {{ background:{c['surface_panel']}; border:3px dashed {c['accent']}; border-radius:{card}px; }}
        QFrame#homeDropFrame[refused="true"] {{ border-color:{c['error']}; }}
        QLabel#homeDropTitle {{ color:{c['text_primary']}; font-size:30px; font-weight:700; }}
        QLabel#homeDropTitle[refused="true"] {{ color:{c['error']}; }}
        QLabel[tone="muted"] {{ color:{c['text_muted']}; }}
        QLabel[tone="heading"] {{ color:{c['brand_text']}; font-size:{TYPE_SIZE['panel']}px; font-weight:600; }}
        QLabel#notice {{ background:{c['accent_soft']}; color:{c['warning']}; border-radius:{r}px; padding:8px 12px; }}

        QLineEdit,QComboBox,QSpinBox,QDoubleSpinBox {{ background:{c['surface_input']}; border:1px solid {c['border_default']}; border-radius:{r}px; padding:6px 10px; }}
        QPlainTextEdit,QTextEdit,QTextBrowser {{ background:{c['surface_input']}; border:1px solid {c['border_divider']}; border-radius:{r}px; padding:6px; }}
        QLineEdit,QPlainTextEdit,QTextEdit {{ selection-background-color:{c['accent']}; selection-color:{c['on_accent']}; }}
        QLineEdit:hover,QComboBox:hover,QSpinBox:hover {{ border-color:{c['scroll_handle']}; }}
        QLineEdit:focus,QComboBox:focus,QSpinBox:focus,QDoubleSpinBox:focus,QPlainTextEdit:focus,QTextEdit:focus {{ border:1px solid {c['border_focus']}; }}
        QLineEdit:disabled,QComboBox:disabled,QSpinBox:disabled,QCheckBox:disabled,QRadioButton:disabled {{ color:{c['text_disabled']}; }}
        QComboBox {{ combobox-popup:0; }}  /* plain list under the field; the menu-style pop-up paints white edges */
        QComboBox::drop-down {{ border:0; width:26px; }}
        QComboBox::down-arrow {{ image:url({image}down.png); width:12px; height:12px; }}
        QComboBox QAbstractItemView {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; border-radius:0; padding:4px; outline:0;
            selection-background-color:{c['accent_soft']}; selection-color:{c['selection_text']}; }}
        QComboBox QFrame {{ background:{c['surface_panel']}; border:0; border-radius:0; }}
        QFrame#searchOptions {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; border-radius:0; }}
        QListWidget#searchSuggestions {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; border-radius:0; border-bottom-left-radius:{r}px; border-bottom-right-radius:{r}px; padding:0; }}
        QComboBox QAbstractItemView::item {{ min-height:22px; padding:2px 8px; border:0; }}
        QSpinBox::up-button,QSpinBox::down-button,QDoubleSpinBox::up-button,QDoubleSpinBox::down-button {{ border:0; width:20px; background:transparent; }}
        QSpinBox::up-arrow,QDoubleSpinBox::up-arrow {{ image:url({image}up.png); width:10px; height:10px; }}
        QSpinBox::down-arrow,QDoubleSpinBox::down-arrow {{ image:url({image}down.png); width:10px; height:10px; }}

        QCheckBox,QRadioButton {{ spacing:8px; padding:2px; border:1px solid transparent; border-radius:4px; }}
        QCheckBox:focus,QRadioButton:focus {{ border-color:{c['border_focus']}; }}
        QCheckBox::indicator,QRadioButton::indicator {{ width:16px; height:16px; background:{c['surface_input']}; border:1px solid {c['scroll_handle']}; border-radius:5px; }}
        QRadioButton::indicator {{ border-radius:9px; }}
        QCheckBox::indicator:hover,QRadioButton::indicator:hover {{ border-color:{c['accent']}; }}
        QCheckBox::indicator:checked,QRadioButton::indicator:checked {{ background:{c['accent']}; border-color:{c['accent']}; }}
        QCheckBox::indicator:checked {{ image:url({image}check.png); }}
        QListWidget::indicator {{ width:16px; height:16px; background:{c['surface_input']}; border:1px solid {c['scroll_handle']}; border-radius:5px; }}
        QListWidget::indicator:hover {{ border-color:{c['accent']}; }}
        QListWidget::indicator:checked {{ background:{c['accent']}; border-color:{c['accent']}; image:url({image}check.png); }}
        QCheckBox::indicator:disabled,QRadioButton::indicator:disabled {{ background:{c['surface_raised']}; border-color:{c['border_default']}; }}

        QListWidget,QTreeWidget,QTableWidget,QListView,QTreeView,QTableView {{ background:{c['surface_panel']}; alternate-background-color:{c['surface_input']};
            border:1px solid {c['border_default']}; border-radius:{r}px; padding:2px; outline:0; gridline-color:{c['border_divider']}; }}
        QListWidget:focus,QTreeWidget:focus,QTableWidget:focus {{ border-color:{c['border_focus']}; }}
        QListWidget::item,QTreeWidget::item {{ padding:6px 8px; border-radius:6px; }}
        QTableWidget::item {{ padding:4px 8px; }}
        QListWidget::item:hover,QTreeWidget::item:hover,QTableWidget::item:hover {{ background:{c['surface_raised']}; }}
        QListWidget::item:selected,QTreeWidget::item:selected,QTableWidget::item:selected {{ background:{c['accent_soft']}; color:{c['selection_text']}; }}
        QHeaderView {{ background:transparent; border:0; }}
        QHeaderView::section {{ background:{c['brand_soft']}; color:{c['brand_text']}; border:0; border-bottom:1px solid {c['border_default']}; padding:7px 8px; font-weight:600; }}
        QTableCornerButton::section {{ background:{c['surface_panel']}; border:0; }}

        QTabWidget::pane {{ border:0; border-top:2px solid {c['brand']}; top:-2px; }}
        QTabBar {{ background:transparent; border:0; qproperty-drawBase:0; }}
        QTabBar::tab {{ background:{c['surface_raised']}; color:{c['text_muted']}; padding:7px 18px; margin:3px 3px 0 0; border:1px solid {c['border_default']};
            border-bottom:2px solid {c['brand']}; border-top-left-radius:{r}px; border-top-right-radius:{r}px; }}
        QTabBar::tab:hover {{ background:{c['surface_hover']}; }}
        QTabBar::tab:selected {{ background:{c['surface_panel']}; color:{c['brand_text']}; font-weight:600; margin-top:0; padding:8px 18px 9px 18px;
            border:2px solid {c['brand']}; border-bottom:2px solid {c['surface_panel']}; }}
        QTabBar::tab:focus {{ color:{c['accent']}; }}
        QTabBar::tab:disabled {{ color:{c['text_disabled']}; }}

        QGroupBox {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; border-radius:0; margin:0 0 8px 0; padding:44px 12px 12px 12px; }}
        QGroupBox::title {{ subcontrol-origin:border; subcontrol-position:top center; padding:8px 4000px; background:{c['brand']}; color:{c['on_brand']}; font-weight:600; }}
        QGroupBox QGroupBox::title {{ background:{c['brand_soft']}; color:{c['brand_text']}; }}

        QFrame#dialogHeader {{ background:{c['brand']}; border:0; }}
        QFrame#dialogHeader QLabel {{ color:{c['on_brand']}; font-size:16px; font-weight:600; }}
        QFrame#dialogHeader QToolButton {{ background:transparent; border-color:transparent; padding:4px; }}
        QFrame#dialogHeader QToolButton:hover {{ background:{c['brand_deep']}; }}

        QPushButton#hero_card_open {{ background:{c['surface_panel']}; border:1px solid {c['border_divider']}; border-radius:{card}px; padding:8px; }}
        QPushButton#hero_card_open:hover {{ background:{c['surface_raised']}; border-color:{c['scroll_handle']}; }}
        QLabel#hero_tile_name {{ font-weight:600; }}
        QPushButton#hero_card_name {{ background:transparent; border-color:transparent; font-size:16px; font-weight:400; padding:4px 18px; }}
        QPushButton#hero_card_name:hover {{ background:{c['surface_hover']}; }}
        QPushButton#hero_card_name[emphasized="true"] {{ color:{c['accent']}; font-size:26px; font-weight:700; }}
        QPushButton#hero_card_name:focus {{ border-color:{c['border_focus']}; }}
        QFrame#heroStatTable {{ background:{c['scroll_handle']}; border:0; }}
        QLabel[statCell="name"] {{ background:{c['brand_soft']}; color:{c['brand_text']}; padding:6px 4px; font-weight:600; }}
        QLabel[statCell="value"] {{ background:{c['surface_panel']}; padding:8px 4px; font-size:15px; }}
        QPushButton#hero_card_open:focus,QPushButton#hero_card_open[selected_record="true"] {{ border:1px solid {c['accent']}; }}

        QScrollBar:vertical {{ width:12px; background:transparent; margin:0; }}
        QScrollBar:horizontal {{ height:12px; background:transparent; margin:0; }}
        QScrollBar::handle {{ background:{c['scroll_handle']}; border-radius:4px; margin:2px; }}
        QScrollBar::handle:vertical {{ min-height:32px; }}
        QScrollBar::handle:horizontal {{ min-width:32px; }}
        QScrollBar::handle:hover {{ background:{c['accent']}; }}
        QScrollBar::add-line,QScrollBar::sub-line {{ width:0; height:0; }}
        QScrollBar::add-page,QScrollBar::sub-page {{ background:transparent; }}

        QMenu {{ background:{c['surface_panel']}; border:1px solid {c['border_default']}; padding:6px; }}
        QMenu::item {{ padding:7px 18px; border-radius:6px; }}
        QMenu::item:selected {{ background:{c['accent_soft']}; color:{c['selection_text']}; }}
        QMenu::item:disabled {{ color:{c['text_disabled']}; }}
        QMenu::separator {{ height:1px; background:{c['border_divider']}; margin:5px 8px; }}
        QToolTip {{ color:{c['text_primary']}; background:{c['surface_raised']}; border:1px solid {c['border_default']}; padding:5px 8px; }}
        QProgressBar {{ background:{c['surface_raised']}; border:0; border-radius:3px; max-height:6px; }}
        QProgressBar::chunk {{ background:{c['accent']}; border-radius:3px; }}
        QSlider::groove:horizontal {{ height:4px; background:{c['surface_hover']}; border-radius:2px; }}
        QSlider::sub-page:horizontal {{ background:{c['accent']}; border-radius:2px; }}
        QSlider::handle:horizontal {{ width:14px; height:14px; margin:-5px 0; border-radius:7px; background:{c['accent']}; }}
        QSplitter::handle {{ background:transparent; }}
        QSplitter::handle:hover {{ background:{c['accent_soft']}; }}

        QLabel[statusBadge="true"] {{ background:{c['surface_panel']}; border:1px solid {c['border_divider']}; border-radius:{r}px; padding:6px 10px; color:{c['text_muted']}; }}
        QLabel[dataState="ERROR"],QLabel[dataState="UNAVAILABLE"] {{ color:{c['error']}; }}
        QLabel[dataState="PARTIAL"],QLabel[dataState="STALE"],QLabel[dataState="UNSUPPORTED"] {{ color:{c['warning']}; }}
        QLabel[dataState="LOADING"] {{ color:{c['info']}; }}
        QLabel[dataState="READY"] {{ color:{c['success']}; }}
    """
    if _look is not None and _look.text_size is not None:
        scale=_look.text_size/TYPE_SIZE["body"]
        sheet=re.sub(r"font-size:(\d+)px",lambda m:f"font-size:{round(int(m[1])*scale)}px",sheet)
    return sheet
