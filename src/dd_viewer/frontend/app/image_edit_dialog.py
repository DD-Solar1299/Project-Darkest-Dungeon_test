"""Crop, resize and recolour one PNG of a saved copy, with a preview of the exact result.

The dialog only prepares a checked change; the caller asks for approval and stores it. Every value
change is computed by the service in a worker thread, so the preview is what would be stored.
"""
from PySide6.QtCore import QRect,Qt,QThreadPool,QTimer,Signal
from PySide6.QtGui import QPainter,QPen
from PySide6.QtWidgets import (QDialog,QDialogButtonBox,QGridLayout,QHBoxLayout,QLabel,QSlider,QSpinBox,
    QVBoxLayout,QWidget)
from dd_viewer.frontend.app.hero_image_preview import preview
from dd_viewer.frontend.components.primitives import ActionButton,ChoiceField,label as plain_label
from dd_viewer.frontend.components.window_frame import dress
from dd_viewer.shared.models.hero_images import MAX_DIMENSION
from dd_viewer.shared.models.image_edit import ImageEdit
from dd_viewer.shared.models.saved_resources import REFUSALS

VIEW=(360,300)


class CropView(QWidget):
    """The original image; dragging marks the part to keep, in image pixels."""
    picked=Signal(QRect)

    def __init__(self,pixmap,size):
        super().__init__()
        self.pixmap,self.image_size=pixmap,size
        self.crop=QRect(0,0,*size)
        self.start=None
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
            self.start=self.to_image(event.position().toPoint())

    def mouseMoveEvent(self,event):
        if self.start is None:
            return
        (x0,y0),(x1,y1)=self.start,self.to_image(event.position().toPoint())
        if x0!=x1 and y0!=y1:
            self.show_crop(QRect(min(x0,x1),min(y0,y1),abs(x1-x0),abs(y1-y0)))
            self.picked.emit(self.crop)

    def mouseReleaseEvent(self,_event):
        self.start=None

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

    def __init__(self,parent,shell,image,compute,*,colours_only=False,unchanged_ok=False):
        """``image``: HeroImage-shaped original. ``compute(edit)`` returns (ChangeCheck, preview image).

        ``colours_only``: one sample image of a whole skin; crop and size are not offered.
        ``unchanged_ok``: keeping the colours is a valid answer.
        """
        super().__init__(parent)
        self.setObjectName("imageEditDialog")
        self.setModal(True)
        self.shell,self.compute=shell,compute
        self.unchanged_ok=unchanged_ok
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

    def edit(self):
        crop=(self.x.value(),self.y.value(),self.w.value(),self.h.value())
        size=(self.out_w.value(),self.out_h.value())
        return ImageEdit(None if crop==(0,0,*self.original) else crop,None if size==crop[2:] else size,
            **{key:box.value() for key,box in self.values.items()})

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
