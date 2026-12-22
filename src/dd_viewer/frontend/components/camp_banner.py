"""Home banner: a night camp without heroes, painted from code (no game or external image)."""
from PySide6.QtCore import QPointF,QRectF,Qt
from PySide6.QtGui import QColor,QLinearGradient,QPainter,QPainterPath,QPen,QPixmap,QRadialGradient
from PySide6.QtWidgets import QFrame,QVBoxLayout

RADIUS=14
STARS=((.05,.18),(.12,.38),(.19,.12),(.28,.27),(.35,.10),(.44,.22),(.52,.09),(.58,.30),(.66,.14),(.90,.12),(.96,.30),(.84,.24))


class CampBanner(QFrame):
    def __init__(self,*widgets):
        super().__init__()
        self.setObjectName("camp")
        self.setMinimumHeight(208)
        self._cache=None
        layout=QVBoxLayout(self)
        layout.setContentsMargins(28,24,28,24)
        layout.setSpacing(6)
        layout.addStretch(1)
        for widget in widgets:
            layout.addWidget(widget)

    def paintEvent(self,event):
        ratio=self.devicePixelRatioF()
        size=(self.width(),self.height(),ratio)
        if self._cache is None or self._cache[0]!=size:
            pix=QPixmap(round(self.width()*ratio),round(self.height()*ratio))
            pix.setDevicePixelRatio(ratio)
            pix.fill(Qt.GlobalColor.transparent)
            painter=QPainter(pix)
            painter.setRenderHint(QPainter.RenderHint.Antialiasing)
            self._scene(painter,float(self.width()),float(self.height()))
            painter.end()
            self._cache=(size,pix)
        painter=QPainter(self)
        painter.drawPixmap(0,0,self._cache[1])
        painter.end()

    @staticmethod
    def _ridge(w,h,points):
        path=QPainterPath(QPointF(0,h))
        for x,y in points:
            path.lineTo(x*w,y*h)
        path.lineTo(w,h)
        path.closeSubpath()
        return path

    def _scene(self,p,w,h):
        clip=QPainterPath()
        clip.addRoundedRect(QRectF(0,0,w,h),RADIUS,RADIUS)
        p.setClipPath(clip)
        sky=QLinearGradient(0,0,0,h)
        sky.setColorAt(0,QColor("#1d1a2b"))
        sky.setColorAt(.65,QColor("#3a2836"))
        sky.setColorAt(1,QColor("#573436"))
        p.fillRect(QRectF(0,0,w,h),sky)
        p.setPen(Qt.PenStyle.NoPen)
        for i,(x,y) in enumerate(STARS):
            p.setBrush(QColor(255,240,220,90+(i*37)%110))
            r=.8+(i%3)*.35
            p.drawEllipse(QPointF(x*w,y*h),r,r)
        p.setBrush(QColor("#2b2130"))
        p.drawPath(self._ridge(w,h,((0,.62),(.10,.50),(.18,.58),(.31,.40),(.42,.57),(.55,.46),(.66,.58),(.80,.38),(.91,.53),(1,.44))))
        p.setBrush(QColor("#211a26"))
        p.drawPath(self._ridge(w,h,((0,.74),(.16,.68),(.34,.76),(.52,.70),(.70,.77),(.86,.69),(1,.74))))
        # Pine silhouettes frame the camp on the right.
        p.setBrush(QColor("#19141d"))
        ground=h*.86
        for offset,tall in ((-300,.44),(-268,.32),(-34,.60),(-4,.46),(-72,.36)):
            x=w+offset
            t=h*tall
            for layer in range(3):
                top=ground-t+layer*t*.24
                half=t*(.13+.06*layer)
                tree=QPainterPath(QPointF(x,top))
                tree.lineTo(x+half,top+t*.42)
                tree.lineTo(x-half,top+t*.42)
                tree.closeSubpath()
                p.drawPath(tree)
        p.drawRect(QRectF(0,ground-1,w,h-ground+1))
        fire=QPointF(w-160,ground)
        glow=QRadialGradient(fire+QPointF(0,-14),h*1.05)
        glow.setColorAt(0,QColor(255,170,80,150))
        glow.setColorAt(.35,QColor(240,120,50,60))
        glow.setColorAt(1,QColor(240,110,50,0))
        p.fillRect(QRectF(0,0,w,h),glow)
        # Tent.
        tent=QPainterPath(QPointF(fire.x()-112,ground))
        tent.lineTo(fire.x()-72,ground-52)
        tent.lineTo(fire.x()-32,ground)
        tent.closeSubpath()
        side=QLinearGradient(fire.x()-112,0,fire.x()-32,0)
        side.setColorAt(0,QColor("#6b4a3c"))
        side.setColorAt(1,QColor("#d08a52"))
        p.setBrush(side)
        p.drawPath(tent)
        flap=QPainterPath(QPointF(fire.x()-72,ground-52))
        flap.lineTo(fire.x()-60,ground)
        flap.lineTo(fire.x()-82,ground)
        flap.closeSubpath()
        p.setBrush(QColor("#1d1519"))
        p.drawPath(flap)
        p.setPen(QPen(QColor("#5a3826"),5,Qt.PenStyle.SolidLine,Qt.PenCapStyle.RoundCap))
        p.drawLine(fire+QPointF(-17,3),fire+QPointF(15,-4))
        p.drawLine(fire+QPointF(17,3),fire+QPointF(-15,-4))
        p.setPen(Qt.PenStyle.NoPen)
        for color,k in (("#e0672c",1.0),("#f3a043",.68),("#fbe0a0",.36)):
            flame=QPainterPath(fire+QPointF(0,-46*k))
            flame.cubicTo(fire+QPointF(5*k,-30*k),fire+QPointF(19*k,-22*k),fire+QPointF(15*k,-6*k))
            flame.cubicTo(fire+QPointF(11*k,3*k),fire+QPointF(-11*k,3*k),fire+QPointF(-15*k,-6*k))
            flame.cubicTo(fire+QPointF(-19*k,-20*k),fire+QPointF(-4*k,-26*k),fire+QPointF(0,-46*k))
            p.setBrush(QColor(color))
            p.drawPath(flame)
        p.setBrush(QColor(255,190,110,190))
        for x,y in ((-10,-62),(9,-74),(-3,-92),(16,-56)):
            p.drawEllipse(fire+QPointF(x,y),1.4,1.4)
        # Keep overlaid text readable at any width.
        shade=QLinearGradient(0,0,min(w,620),0)
        shade.setColorAt(0,QColor(18,14,20,170))
        shade.setColorAt(1,QColor(18,14,20,0))
        p.fillRect(QRectF(0,0,w,h),shade)
