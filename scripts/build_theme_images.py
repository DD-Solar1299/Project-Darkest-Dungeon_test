"""Regenerate frontend/components/theme_images.py (arrows and check mark used by the stylesheet).

Qt stylesheets accept images only by path, so the small shapes drawn here are embedded as a Qt
resource. Run again after changing the colors in theme.py:  python scripts/build_theme_images.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path
from PySide6.QtCore import QPointF,Qt
from PySide6.QtGui import QColor,QImage,QPainter,QPen,QPolygonF
import PySide6

ROOT=Path(__file__).resolve().parent.parent
TARGET=ROOT/"src/dd_viewer/frontend/components/theme_images.py"
SHAPES={"down":((3,4.5),(6,7.5),(9,4.5)),"up":((3,7.5),(6,4.5),(9,7.5)),"check":((2.5,6.2),(5,8.7),(9.5,3.6))}


def main():
    TARGET.touch()  # theme.py imports the generated module
    sys.path.insert(0,str(ROOT/"src"))
    from dd_viewer.frontend.components.theme import DARK,LIGHT
    with tempfile.TemporaryDirectory() as folder:
        folder=Path(folder)
        names=[]
        for theme,colors in (("dark",DARK),("light",LIGHT),("brand",{key:DARK["on_brand"] for key in DARK})):
            for shape,points in SHAPES.items():
                for scale in (1,2,3):
                    image=QImage(12*scale,12*scale,QImage.Format.Format_ARGB32_Premultiplied)
                    image.fill(0)
                    painter=QPainter(image)
                    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
                    painter.scale(scale,scale)
                    color=QColor(colors["on_accent" if shape=="check" else "text_muted"])
                    painter.setPen(QPen(color,1.8 if shape=="check" else 1.5,Qt.PenStyle.SolidLine,
                        Qt.PenCapStyle.RoundCap,Qt.PenJoinStyle.RoundJoin))
                    painter.drawPolyline(QPolygonF([QPointF(x,y) for x,y in points]))
                    painter.end()
                    name=f"{theme}_{shape}"+("" if scale==1 else f"@{scale}x")+".png"
                    image.save(str(folder/name))
                    names.append(name)
        files="".join(f"<file>{name}</file>" for name in names)
        (folder/"theme.qrc").write_text(f'<RCC><qresource prefix="/dd_viewer/theme">{files}</qresource></RCC>',encoding="utf-8")
        rcc=Path(PySide6.__file__).parent/("rcc.exe" if sys.platform=="win32" else "Qt/libexec/rcc")
        subprocess.run([str(rcc),"-g","python","--no-compress",str(folder/"theme.qrc"),"-o",str(TARGET)],check=True)


if __name__=="__main__":
    main()
