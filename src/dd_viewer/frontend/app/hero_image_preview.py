"""Local Qt PNG preview only. No path-based reads, cache or renderer."""
from PySide6.QtCore import QByteArray,QBuffer,QIODevice,QSize,Qt
from PySide6.QtGui import QColor,QImageReader,QPainter,QPixmap
from PySide6.QtWidgets import QLabel,QWidget
from dd_viewer.frontend.components.icons import icon
from dd_viewer.shared.models.hero_images import MAX_IMAGE_BYTES,MAX_DIMENSION,MAX_PIXELS

def preview(asset,width,height):
    image=preview_image(asset,width,height)
    return None if image is None else QPixmap.fromImage(image)

def preview_image(asset,width,height):
    """The scaled picture as QImage, which a worker thread may make; None when it cannot be shown."""
    if asset is None or asset.status!="PNG_READY" or asset.png is None or asset.dimensions is None:
        return None
    w,h=asset.dimensions
    if len(asset.png)>MAX_IMAGE_BYTES or min(w,h)<1 or max(w,h)>MAX_DIMENSION or w*h>MAX_PIXELS:
        return None
    data=QByteArray(asset.png)
    device=QBuffer(data)
    if not device.open(QIODevice.OpenModeFlag.ReadOnly):
        return None
    reader=QImageReader(device,b"png")
    size=reader.size()
    if (size.width(),size.height())!=(w,h):
        return None
    reader.setScaledSize(size.scaled(QSize(width,height),Qt.AspectRatioMode.KeepAspectRatio))
    image=reader.read()
    return None if image.isNull() else image

def standing_label(asset,default_text,*,width=160,height=150,stale=False):
    """Centered hero picture; a quiet outline figure, not a broken-file icon, when there is none."""
    label=QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    pixmap=None if stale else preview(asset,width,height)
    label.setProperty("pictureReady",pixmap is not None)
    if pixmap is None:
        label.setPixmap(icon("shield",label.palette().placeholderText().color().name()).pixmap(48,48))
        label.setToolTip(default_text)
    else:
        label.setPixmap(pixmap)
    return label

class HeroStage(QWidget):
    """The hero standing on the ground line; ``set_background`` puts the guild picture behind."""
    HEIGHT=300

    def __init__(self,standing,header,default_text):
        super().__init__()
        # A small roster portrait stands in when no picture could be made: do not blow it up into a blur.
        limit=2*max(standing.dimensions) if standing is not None and standing.dimensions else self.HEIGHT
        self.standing=preview(standing,520,min(limit,self.HEIGHT-16))
        self.header=preview(header,1400,1400)
        self.background_shown=False
        self.setFixedHeight(self.HEIGHT)
        if self.standing is None:
            self.setToolTip(default_text)

    def set_background(self,shown):
        self.background_shown=bool(shown)
        self.update()

    def paintEvent(self,event):
        painter=QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        middle=self.width()//2
        if self.background_shown:
            painter.fillRect(self.rect(),QColor("#000000"))     # the guild picture itself fades to black
            if self.header is not None:
                # The game shows it as wide as the page with the head at the top.
                picture=self.header.scaledToWidth(min(self.width(),self.HEIGHT*5//2),Qt.TransformationMode.SmoothTransformation)
                painter.drawPixmap(0,0,picture)
                middle=max(middle,self.width()-(self.standing.width() if self.standing is not None else 0)*3//4)
        if self.standing is not None:
            painter.drawPixmap(middle-self.standing.width()//2,self.HEIGHT-8-self.standing.height(),self.standing)
        else:
            missing=icon("shield",self.palette().placeholderText().color().name()).pixmap(64,64)
            painter.drawPixmap(middle-32,self.HEIGHT//2-32,missing)
