"""Crop, resize, recolour and combine one PNG of a saved copy, with a preview of the exact result.

The dialog only prepares a checked change; the caller asks for approval and stores it. Every value
change is computed by the service in a worker thread, so the preview is what would be stored.
"""
from pathlib import Path
from PySide6.QtCore import QPoint,QRect,Qt,QThreadPool,QTimer,Signal
from PySide6.QtGui import QColor,QPainter,QPen
from PySide6.QtWidgets import (QColorDialog,QDialog,QDialogButtonBox,QFileDialog,QGridLayout,QHBoxLayout,QLabel,QMenu,QSlider,
    QSpinBox,QVBoxLayout,QWidget)
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,SelectField,label as plain_label
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.hero_images import MAX_DIMENSION
from dd_viewer.shared.models.image_edit import LAYER_MODES,MAX_LAYER_BYTES,ColourSwap,ImageEdit,ImageLayer
from dd_viewer.shared.models.saved_resources import REFUSALS

VIEW=(360,300)
MAX_MENU=40


class CropView(QWidget):
    """The original image; dragging marks the part to keep, in image pixels, a click picks a place."""
    picked=Signal(QRect)
    clicked=Signal(QPoint)                  # in the widget

    def __init__(self,pixmap,size):
        super().__init__()
        self.pixmap,self.image_size=pixmap,size
        self.crop=QRect(0,0,*size)
        self.start=self.pressed=None
        self.setFixedSize(pixmap.size())
        self.setCursor(Qt.CursorShape.CrossCursor)

    def to_image(self,point):
        w,h=self.image_size
        return (min(max(round(point.x()*w/self.width()),0),w),min(max(round(point.y()*h/self.height()),0),h))

    def show_crop(self,rect):
        self.crop=QRect(rect)
        self.update()

    def mousePressEvent(self,event):
        if event.button()==Qt.MouseButton.LeftButton:
            self.pressed=event.position().toPoint()
            self.start=self.to_image(self.pressed)

    def mouseMoveEvent(self,event):
        if self.start is None:
            return
        (x0,y0),(x1,y1)=self.start,self.to_image(event.position().toPoint())
        if x0!=x1 and y0!=y1:
            self.pressed=None
            self.show_crop(QRect(min(x0,x1),min(y0,y1),abs(x1-x0),abs(y1-y0)))
            self.picked.emit(self.crop)

    def mouseReleaseEvent(self,event):
        if self.pressed is not None and event.position().toPoint()==self.pressed:
            self.clicked.emit(self.pressed)
        self.start=self.pressed=None

    def paintEvent(self,_event):
        painter=QPainter(self)
        painter.drawPixmap(0,0,self.pixmap)
        w,h=self.image_size
        sx,sy=self.width()/w,self.height()/h
        c=self.crop
        if (c.width(),c.height())==(w,h):
            return
        box=QRect(round(c.x()*sx),round(c.y()*sy),max(1,round(c.width()*sx)),max(1,round(c.height()*sy)))
        painter.setPen(QPen(Qt.GlobalColor.black,3))
        painter.drawRect(box.adjusted(0,0,-1,-1))
        painter.setPen(QPen(Qt.GlobalColor.white,1))
        painter.drawRect(box.adjusted(0,0,-1,-1))


class ImageEditDialog(QDialog):
    _done=Signal(int,object,object)        # (request number, (change, image), error)

    def __init__(self,parent,shell,image,compute,*,colours_only=False,unchanged_ok=False,pictures=(),load=None):
        """``image``: HeroImage-shaped original. ``compute(edit)`` returns (ChangeCheck, preview image).

        ``colours_only``: one sample image of a whole skin; crop and size are not offered.
        ``unchanged_ok``: keeping the colours is a valid answer.
        ``pictures``: paths of other PNGs of the book to put on this one; ``load(path)`` gives their bytes.
        """
        super().__init__(parent)
        self.setObjectName("imageEditDialog")
        self.setModal(True)
        self.shell,self.compute=shell,compute
        self.unchanged_ok=unchanged_ok
        self.pictures,self.load=tuple(pictures)[:MAX_MENU],load
        self.swap_old=self.swap_new=self.layer=None
        self.original=image.dimensions
        self.change=None
        self.request=0
        self.running=False
        self.syncing=False
        self.pool=QThreadPool(self)
        self.pool.setMaxThreadCount(1)
        self._done.connect(self.finished_compute)
        self.delay=QTimer(self);self.delay.setSingleShot(True);self.delay.setInterval(180)
        self.delay.timeout.connect(self.start_compute)
        self.setWindowTitle(self.say("title_skin" if colours_only else "title"))
        root=QVBoxLayout(self)
        intro=plain_label(self.say("intro_skin" if colours_only else "intro"))
        intro.setWordWrap(True)
        root.addWidget(intro)
        images=QHBoxLayout()
        self.crop_view=CropView(preview(image,*VIEW),image.dimensions)
        self.crop_view.setAccessibleName(self.say("original"))
        self.result=QLabel();self.result.setObjectName("imageEditResult")
        self.result.setMinimumSize(*VIEW);self.result.setAlignment(Qt.AlignmentFlag.AlignCenter)
        for title,widget in ((self.say("original"),self.crop_view),(self.say("result"),self.result)):
            column=QVBoxLayout()
            column.addWidget(plain_label(title))
            column.addWidget(widget,0,Qt.AlignmentFlag.AlignTop)
            column.addStretch(1)
            images.addLayout(column)
        root.addLayout(images)
        grid=QGridLayout()
        w,h=self.original
        self.x,self.y=self.number(0,w-1,0),self.number(0,h-1,0)
        self.w,self.h=self.number(1,w,w),self.number(1,h,h)
        self.out_w,self.out_h=self.number(1,MAX_DIMENSION,w),self.number(1,MAX_DIMENSION,h)
        for column,(key,box) in enumerate((("x",self.x),("y",self.y),("width",self.w),("height",self.h))):
            self.place(grid,0,column,key,box)
        grid.addWidget(plain_label(self.say("crop")),0,0)
        self.place(grid,1,0,"width",self.out_w);self.place(grid,1,1,"height",self.out_h)
        grid.addWidget(plain_label(self.say("size")),1,0)
        self.keep=ChoiceField(self.say("keep_ratio"));self.keep.setChecked(True)
        grid.addWidget(self.keep,1,5,1,4)
        self.shape=QWidget();self.shape.setLayout(grid)      # crop and size
        self.shape.setVisible(not colours_only)
        self.crop_view.setEnabled(not colours_only)
        root.addWidget(self.shape)
        sliders=QGridLayout()
        self.values={}
        for row,(key,low,high,neutral) in enumerate((("hue",-180,180,0),("saturation",0,200,100),
                ("brightness",0,200,100),("opacity",0,100,100))):
            slider=QSlider(Qt.Orientation.Horizontal);slider.setRange(low,high);slider.setValue(neutral)
            box=self.number(low,high,neutral)
            box.setSuffix("°" if key=="hue" else " %")
            for widget in (slider,box):
                widget.setAccessibleName(self.say(key))
            slider.valueChanged.connect(box.setValue);box.valueChanged.connect(slider.setValue)
            sliders.addWidget(plain_label(self.say(key)),row,0);sliders.addWidget(slider,row,1);sliders.addWidget(box,row,2)
            self.values[key]=box
        sliders.setColumnStretch(1,1)
        root.addLayout(sliders)
        root.addLayout(self.swap_row())
        self.layer_box=QWidget();self.layer_box.setLayout(self.layer_row())
        self.layer_box.setVisible(not colours_only)
        root.addWidget(self.layer_box)
        self.status=plain_label();self.status.setObjectName("imageEditStatus")
        root.addWidget(self.status)
        self.buttons=QDialogButtonBox(QDialogButtonBox.StandardButton.Ok|QDialogButtonBox.StandardButton.Cancel)
        self.ok=self.buttons.button(QDialogButtonBox.StandardButton.Ok);self.ok.setText(self.say("apply"))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(self.say("cancel"))
        self.reset_button=ActionButton(self.say("reset"));self.reset_button.clicked.connect(self.reset)
        self.buttons.addButton(self.reset_button,QDialogButtonBox.ButtonRole.ResetRole)
        self.buttons.accepted.connect(self.accept);self.buttons.rejected.connect(self.reject)
        root.addWidget(self.buttons)
        self.crop_view.picked.connect(self.take_crop)
        self.crop_view.clicked.connect(self.take_colour)
        for box in (self.x,self.y,self.w,self.h):
            box.valueChanged.connect(self.crop_typed)
        self.out_w.valueChanged.connect(lambda v:self.size_typed(self.out_h,v,self.h,self.w))
        self.out_h.valueChanged.connect(lambda v:self.size_typed(self.out_w,v,self.w,self.h))
        for box in self.values.values():
            box.valueChanged.connect(self.changed)
        self.changed()
        dress(self)

    def say(self,key,**values):
        text=self.shell.ui("alpha.resource.image."+key)
        return text.format(**values) if values else text

    @staticmethod
    def number(low,high,value):
        box=QSpinBox();box.setRange(low,high);box.setValue(value)
        return box

    def place(self,grid,row,column,key,box):
        box.setAccessibleName(self.say(key))
        name=plain_label(self.say(key));name.setAlignment(Qt.AlignmentFlag.AlignRight|Qt.AlignmentFlag.AlignVCenter)
        grid.addWidget(name,row,1+column*2);grid.addWidget(box,row,2+column*2)

    # -- one colour for another -----------------------------------------
    def swap_row(self):
        row=QHBoxLayout()
        self.old_button,self.new_button=ActionButton(),ActionButton()
        self.old_button.setObjectName("imageSwapOld");self.new_button.setObjectName("imageSwapNew")
        self.old_button.clicked.connect(lambda *_:self.pick_colour("swap_old"))
        self.new_button.clicked.connect(lambda *_:self.pick_colour("swap_new"))
        self.reach=self.number(0,255,40);self.reach.setAccessibleName(self.say("swap_reach"))
        self.reach.valueChanged.connect(self.changed)
        for widget in (plain_label(self.say("swap")),self.old_button,plain_label("→"),self.new_button,
                plain_label(self.say("swap_reach")),self.reach):
            row.addWidget(widget)
        row.addStretch(1)
        self.show_swap()
        return row

    def show_swap(self):
        for button,colour,key in ((self.old_button,self.swap_old,"swap_old"),(self.new_button,self.swap_new,"swap_new")):
            button.setText("#{:02X}{:02X}{:02X}".format(*colour) if colour else self.say(key))
            button.setAccessibleName(self.say(key))
            button.setToolTip(self.say(key+"_help"))

    def pick_colour(self,which):
        now=getattr(self,which) or self.swap_old or (200,60,60)
        colour=QColorDialog.getColor(QColor(*now),self,self.say(which))
        if colour.isValid():
            self.set_colour(which,(colour.red(),colour.green(),colour.blue()))

    def set_colour(self,which,colour):
        setattr(self,which,colour)
        self.show_swap()
        self.changed()

    def take_colour(self,point):
        """A click on the original picks the colour to change."""
        colour=self.crop_view.pixmap.toImage().pixelColor(point)
        if colour.alpha():
            self.set_colour("swap_old",(colour.red(),colour.green(),colour.blue()))

    # -- another picture ------------------------------------------------
    def layer_row(self):
        row=QHBoxLayout()
        row.setContentsMargins(0,0,0,0)
        self.layer_button=ActionButton();self.layer_button.setObjectName("imageLayer")
        self.layer_button.clicked.connect(lambda *_:self.choose_layer())
        self.layer_clear=ActionButton(self.say("layer_clear"));self.layer_clear.clicked.connect(lambda *_:self.set_layer(None))
        self.layer_x,self.layer_y=self.number(-MAX_DIMENSION,MAX_DIMENSION,0),self.number(-MAX_DIMENSION,MAX_DIMENSION,0)
        self.layer_scale,self.layer_opacity=self.number(1,1000,100),self.number(0,100,100)
        self.layer_scale.setSuffix(" %");self.layer_opacity.setSuffix(" %")
        self.layer_mode=SelectField();self.layer_mode.setAccessibleName(self.say("layer_mode"))
        for mode in LAYER_MODES:
            self.layer_mode.addItem(self.say("layer_mode."+mode),mode)
        self.layer_mode.currentIndexChanged.connect(self.changed)
        self.layer_fields=[self.layer_clear,self.layer_mode]
        row.addWidget(plain_label(self.say("layer")));row.addWidget(self.layer_button);row.addWidget(self.layer_mode)
        for key,box in (("x",self.layer_x),("y",self.layer_y),("layer_scale",self.layer_scale),("opacity",self.layer_opacity)):
            box.setAccessibleName(self.say("layer")+" "+self.say(key))
            box.valueChanged.connect(self.changed)
            row.addWidget(plain_label(self.say(key)));row.addWidget(box)
            self.layer_fields.append(box)
        row.addWidget(self.layer_clear)
        row.addStretch(1)
        self.show_layer("")
        return row

    def show_layer(self,name):
        self.layer_button.setText(name[-24:] or self.say("layer_pick"))
        self.layer_button.setToolTip(name)
        for field in self.layer_fields:
            field.setEnabled(self.layer is not None)

    def choose_layer(self):
        menu=QMenu(self)
        menu.addAction(self.say("layer_pc")).triggered.connect(lambda *_:self.layer_from_pc())
        for path in self.pictures:
            menu.addAction(path).triggered.connect(lambda *_,p=path:self.layer_from_book(p))
        menu.exec(self.layer_button.mapToGlobal(self.layer_button.rect().bottomLeft()))

    def layer_from_pc(self):
        picked,_=QFileDialog.getOpenFileName(self,self.say("layer_pick"),"","PNG (*.png)")
        if picked:
            def read():
                if Path(picked).stat().st_size>MAX_LAYER_BYTES:
                    raise ValueError("picture too large")
                return Path(picked).read_bytes()
            self.take_layer(read,Path(picked).name)

    def layer_from_book(self,path):
        self.take_layer(lambda:self.load(path),path)

    def take_layer(self,read,name):
        try:
            raw=read()
            ImageLayer(raw)
        except (OSError,ValueError,RuntimeError):
            self.status.setText(self.say("layer_unreadable"))
            return
        self.set_layer(raw,name)

    def set_layer(self,raw,name=""):
        self.layer=raw
        self.show_layer(name)
        self.changed()

    # -- values ---------------------------------------------------------
    def take_crop(self,rect):
        self.syncing=True
        for box,value in ((self.x,rect.x()),(self.y,rect.y()),(self.w,rect.width()),(self.h,rect.height())):
            box.setValue(value)
        self.syncing=False
        self.crop_typed()

    def crop_typed(self,*_):
        if self.syncing:
            return
        self.syncing=True
        w,h=self.original
        self.w.setValue(min(self.w.value(),w-self.x.value()));self.h.setValue(min(self.h.value(),h-self.y.value()))
        self.out_w.setValue(self.w.value());self.out_h.setValue(self.h.value())    # a new cut starts at its own size
        self.syncing=False
        self.crop_view.show_crop(QRect(self.x.value(),self.y.value(),self.w.value(),self.h.value()))
        self.changed()

    def size_typed(self,other,value,numerator,denominator):
        if self.syncing:
            return
        if self.keep.isChecked():
            self.syncing=True
            other.setValue(max(1,round(value*numerator.value()/denominator.value())))
            self.syncing=False
        self.changed()

    def reset(self):
        self.take_crop(QRect(0,0,*self.original))
        for key,box in self.values.items():
            box.setValue(0 if key=="hue" else 100)
        self.swap_old=self.swap_new=None
        self.show_swap()
        self.reach.setValue(40)
        self.set_layer(None)

    def edit(self):
        crop=(self.x.value(),self.y.value(),self.w.value(),self.h.value())
        size=(self.out_w.value(),self.out_h.value())
        return ImageEdit(None if crop==(0,0,*self.original) else crop,None if size==crop[2:] else size,
            **{key:box.value() for key,box in self.values.items()},
            swap=ColourSwap(self.swap_old,self.swap_new,self.reach.value()) if self.swap_old and self.swap_new else None,
            layer=ImageLayer(self.layer,self.layer_x.value(),self.layer_y.value(),self.layer_scale.value(),
                self.layer_opacity.value(),self.layer_mode.currentData()) if self.layer is not None else None)

    # -- preview --------------------------------------------------------
    def changed(self,*_):
        self.request+=1
        self.change=None
        self.ok.setEnabled(False)
        self.delay.start()

    def start_compute(self):
        if self.running:
            return                          # finished_compute starts the newest request
        edit,number=self.edit(),self.request
        if edit==ImageEdit():
            self.result.setPixmap(self.crop_view.pixmap)
            self.status.setText(self.say("unchanged",width=self.original[0],height=self.original[1]))
            self.ok.setEnabled(self.unchanged_ok)
            return
        self.running=True
        self.status.setText(self.say("working"))
        def work():
            try:
                result,error=self.compute(edit),None
            except Exception as problem:   # shown below; the worker thread must not die silently
                result,error=None,problem
            self._done.emit(number,result,error)
        self.pool.start(work)

    def finished_compute(self,number,result,error):
        self.running=False
        if number!=self.request:
            self.start_compute()
            return
        if error is not None:
            reason=getattr(error,"reason",None)
            self.result.clear()
            self.status.setText(self.shell.ui("alpha.resource.saved.refused."+(reason if reason in REFUSALS else "bad_edit"))
                .format(detail=getattr(error,"detail","")))
            return
        self.change,image=result
        pixmap=preview(image,*VIEW)
        self.result.setPixmap(pixmap) if pixmap is not None else self.result.setText(self.shell.ui("alpha.resource.preview_limit"))
        w,h=self.change.after.dimensions
        text=self.say("result_size",width=w,height=h)
        if "SIZE_DIFFERS" in self.change.warnings:
            text+="\n"+self.shell.ui("alpha.resource.saved.warning.size_differs")
        self.status.setText(text)
        self.ok.setEnabled(True)

    def done(self,code):
        self.delay.stop()
        self.request+=1
        self.pool.waitForDone(5000)         # the worker reads ``compute``; let it end before the dialog goes
        super().done(code)

    def choose(self):
        """The change to approve, or None."""
        accepted=self.exec()==QDialog.DialogCode.Accepted
        return self.change if accepted else None

    def choose_edit(self):
        """The ImageEdit itself, or None when cancelled; for a change that covers more than this image."""
        return self.edit() if self.exec()==QDialog.DialogCode.Accepted else None
