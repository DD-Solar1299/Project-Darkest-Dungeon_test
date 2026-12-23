"""Local Qt PNG preview only. No path-based reads, cache or renderer."""
from PySide6.QtCore import QByteArray,QBuffer,QIODevice,QSize,Qt
from PySide6.QtGui import QImageReader,QPixmap,QIcon
from PySide6.QtWidgets import QLabel,QStyle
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

def set_standing(button,asset,*,stale=False):
    pixmap=preview(asset,120,105) if not stale else None
    if pixmap is None:
        button.setIcon(button.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon))
        button.setIconSize(QSize(48,48))
    else:
        button.setIcon(QIcon(pixmap))
        button.setIconSize(QSize(120,105))
    return pixmap is not None

def standing_label(asset,default_text):
    label=QLabel()
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    pixmap=preview(asset,160,150)
    if pixmap is None:
        label.setPixmap(label.style().standardIcon(QStyle.StandardPixmap.SP_FileIcon).pixmap(48,48))
        label.setToolTip(default_text)
    else:
        label.setPixmap(pixmap)
    return label

def header_label(asset,default_text):
    label=QLabel()
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setTextFormat(Qt.TextFormat.PlainText)
    pixmap=preview(asset,600,180)
    if pixmap is None:
        label.setText(default_text)
        label.setMinimumHeight(42)
        label.setStyleSheet("background: palette(alternate-base);")
    else:
        label.setPixmap(pixmap)
    return label
