"""Original line icons drawn from code; no font glyphs, extracted game art or external assets.

Colors come from the theme tokens, so AppShell re-tints every button after a theme change.
"""
from math import cos,pi,sin
from PySide6.QtCore import QPointF,QRectF,QSize,Qt
from PySide6.QtGui import QBrush,QColor,QIcon,QPainter,QPainterPath,QPen,QPixmap,QPolygonF

GRID=24
SCALE=4  # drawn large once; QIcon scales down for the screen's pixel ratio


def _star():
    return [(12+(9.3 if i%2==0 else 4.1)*sin(i*pi/5),12.6-(9.3 if i%2==0 else 4.1)*cos(i*pi/5)) for i in range(11)]


def _flame():
    path=QPainterPath(QPointF(12.6,2.5))
    path.cubicTo(13.5,7,19,9.2,19,14.8)
    path.cubicTo(19,18.9,16,21.5,12,21.5)
    path.cubicTo(8,21.5,5,18.9,5,14.9)
    path.cubicTo(5,12,6.6,10.4,7.6,8.6)
    path.cubicTo(8.2,10,8.8,10.8,9.8,11.2)
    path.cubicTo(9.6,7.6,10.6,4.6,12.6,2.5)
    path.closeSubpath()
    return path


# Each icon: polylines, plus circles as (cx,cy,r).
LINES={
    "folder":[[(3,19),(3,5),(10,5),(12,8),(21,8),(21,19),(3,19)]],
    "star":[_star()],
    "star_filled":[_star()],
    "shield":[[(4,5),(12,2.5),(20,5),(20,13),(16.5,18.5),(12,21.5),(7.5,18.5),(4,13),(4,5)]],
    "skull":[[(8,17),(8,21),(16,21),(16,17)],[(12,18),(12,21)]],
    "box":[[(3,7),(12,3),(21,7),(21,17),(12,21),(3,17),(3,7),(12,11),(21,7)],[(12,11),(12,21)]],
    "map":[[(3,5),(9,3),(15,6),(21,4),(21,19),(15,21),(9,18),(3,20),(3,5)],[(9,3),(9,18)],[(15,6),(15,21)]],
    "home":[[(2.5,11),(12,3),(21.5,11)],[(5,9.5),(5,21),(19,21),(19,9.5)],[(10,21),(10,15),(14,15),(14,21)]],
    "book":[[(3,4),(9,4),(12,7),(15,4),(21,4),(21,19),(15,19),(12,21.5),(9,19),(3,19),(3,4)],[(12,7),(12,21)]],
    "wrench":[[(4,21),(2,19),(12,9),(12,5),(17,2),(16,7),(21,6),(18,11),(14,12),(4,21)]],
    "plus":[[(12,5),(12,19)],[(5,12),(19,12)]],
    "bolt":[[(13,2.5),(5,13.5),(11.5,13.5),(10.5,21.5),(19,10),(12.5,10),(13,2.5)]],
    "search":[[(15.5,15.5),(20.5,20.5)]],
    "options":[[(3,7),(12,7)],[(18,7),(21,7)],[(3,17),(6,17)],[(12,17),(21,17)]],
    "history":[[(12,7),(12,12.5),(15.5,14.5)]],
    "settings":[[(12+r*cos(a),12+r*sin(a)) for r in (7,10)] for a in [i*pi/4 for i in range(8)]],
    "close":[[(6,6),(18,18)],[(18,6),(6,18)]],
    "menu":[[(4,7),(20,7)],[(4,12),(20,12)],[(4,17),(20,17)]],
    "back":[[(20,12),(4,12)],[(10.5,5.5),(4,12),(10.5,18.5)]],
    "forward":[[(4,12),(20,12)],[(13.5,5.5),(20,12),(13.5,18.5)]],
    "chevron_up":[[(6.5,14.5),(12,9),(17.5,14.5)]],
    "chevron_down":[[(6.5,9.5),(12,15),(17.5,9.5)]],
}
CIRCLES={"skull":[(12,10.5,8),(9,11,1.6),(15,11,1.6)],"search":[(10.5,10.5,6.5)],
    "options":[(15,7,2.8),(9,17,2.8)],"history":[(12,12,9)],"settings":[(12,12,6.6),(12,12,2.6)]}
FILLED=frozenset({"star_filled","flame"})
KEYS=frozenset(LINES)|{"flame","blank"}


def _pixmap(key,color,gap=0,disc=None):
    pix=QPixmap(round((GRID+gap)*SCALE),GRID*SCALE)
    pix.fill(Qt.GlobalColor.transparent)
    painter=QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(SCALE,SCALE)
    if disc is not None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(disc))
        painter.drawEllipse(QRectF(0,0,GRID,GRID))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.translate(GRID*.21,GRID*.21)
        painter.scale(.58,.58)
    painter.setPen(QPen(QColor(color),1.8,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
    if key in FILLED:
        painter.setBrush(QBrush(QColor(color)))
    if key=="flame":
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawPath(_flame())
    for points in LINES.get(key,()):
        polygon=QPolygonF([QPointF(x,y) for x,y in points])
        painter.drawPolygon(polygon) if key in FILLED else painter.drawPolyline(polygon)
    for x,y,r in CIRCLES.get(key,()):
        painter.drawEllipse(QRectF(x-r,y-r,2*r,2*r))
    painter.end()
    return pix


def icon(key,color,disabled=None,gap=0,disc=None):
    # Unknown keys keep the neutral tool symbol, so a new menu group is never blank.
    key=key if key in KEYS else "wrench"
    result=QIcon(_pixmap(key,color,gap,disc))
    if disabled is not None:
        result.addPixmap(_pixmap(key,disabled,gap,disc),QIcon.Mode.Disabled)
    return result


def set_icon(button,key,*,tone="text_muted",size=20,only=True,disc=None):
    """Remember the icon on the button. Its text stays for accessibility and for callers."""
    gap=0 if only else 6  # empty space between icon and text; Qt has no setting for it
    button.setProperty("iconGap",gap*GRID/size)
    button.setProperty("iconKey",key)
    button.setProperty("iconTone",tone)
    button.setProperty("iconDisc",disc)
    button.setIconSize(QSize(size+gap,size))
    button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonIconOnly if only else Qt.ToolButtonStyle.ToolButtonTextBesideIcon)


def tint(button,colors):
    key=button.property("iconKey")
    if key:
        tone,disc=button.property("iconTone"),button.property("iconDisc")
        disabled="on_brand_muted" if tone=="on_brand" else "text_disabled"
        button.setIcon(icon(key,colors[tone],colors[disabled],button.property("iconGap") or 0,colors[disc] if disc else None))
