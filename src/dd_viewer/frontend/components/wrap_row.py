"""A row of controls that continues on the next line when a language's words are too long for one line."""
from PySide6.QtCore import QPoint,QRect,QSize,Qt
from PySide6.QtWidgets import QCheckBox,QLayout,QSizePolicy,QSpacerItem,QWidgetItem


class WrapRow(QLayout):
    """Used like QHBoxLayout. While everything fits it looks like one; otherwise it wraps instead of widening the page."""

    def __init__(self,parent=None):
        super().__init__(parent)
        self._items=[]
        self._stretch=[]

    def addWidget(self,widget,stretch=0):
        self.addChildWidget(widget)
        self._items.append(QWidgetItem(widget))
        self._stretch.append(stretch)
        self.invalidate()

    def insertWidget(self,index,widget,stretch=0):
        self.addWidget(widget,stretch)
        if 0<=index<len(self._items)-1:
            self._items.insert(index,self._items.pop())
            self._stretch.insert(index,self._stretch.pop())

    def addLayout(self,layout,stretch=0):
        self.addChildLayout(layout)
        self.addItem(layout)
        self._stretch[-1]=stretch

    def addItem(self,item):
        self._items.append(item)
        self._stretch.append(0)
        self.invalidate()

    def addStretch(self,stretch=0):
        self.addItem(QSpacerItem(0,0,QSizePolicy.Policy.Expanding,QSizePolicy.Policy.Minimum))
        self._stretch[-1]=max(1,stretch)

    def count(self):
        return len(self._items)

    def itemAt(self,index):
        return self._items[index] if 0<=index<len(self._items) else None

    def takeAt(self,index):
        if not 0<=index<len(self._items):
            return None
        self._stretch.pop(index)
        item=self._items.pop(index)
        self.invalidate()
        return item

    def expandingDirections(self):
        return Qt.Orientation.Horizontal

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self,width):
        return self._arrange(QRect(0,0,width,0),False)

    def minimumSize(self):
        size=QSize(0,0)
        for item in self._items:
            if self._shown(item):
                size=size.expandedTo(item.minimumSize())
        margins=self.contentsMargins()
        return size+QSize(margins.left()+margins.right(),margins.top()+margins.bottom())

    def sizeHint(self):
        shown=[item for item in self._items if self._shown(item)]
        margins=self.contentsMargins()
        width=sum(item.sizeHint().width() for item in shown)+self._gap()*max(0,len(shown)-1)
        height=max((item.sizeHint().height() for item in shown),default=0)
        return QSize(width+margins.left()+margins.right(),height+margins.top()+margins.bottom())

    def setGeometry(self,rect):
        super().setGeometry(rect)
        self._arrange(rect,True)

    def _gap(self):
        gap=self.spacing()
        return gap if gap>=0 else 6

    @staticmethod
    def _shown(item):
        return item.spacerItem() is not None or not item.isEmpty()

    def _lines(self,width):
        lines,line,used=[],[],0
        for item,stretch in zip(self._items,self._stretch):
            if not self._shown(item):
                continue
            need=item.minimumSize().width()
            if line and used+self._gap()+need>width:
                lines.append(line)
                line,used=[],0
            used+=need+(self._gap() if line else 0)
            line.append((item,stretch))
        if line:
            lines.append(line)
        return [line for line in lines if any(item.spacerItem() is None for item,_ in line)]

    def _widths(self,line,width):
        widths=[item.minimumSize().width() for item,_ in line]
        spare=width-sum(widths)-self._gap()*(len(line)-1)
        wish=[max(0,item.sizeHint().width()-w) for (item,_),w in zip(line,widths)]
        if spare>0 and sum(wish):
            share=min(1,spare/sum(wish))
            for i,value in enumerate(wish):
                widths[i]+=int(value*share)
            spare=width-sum(widths)-self._gap()*(len(line)-1)
        weights=[stretch for _,stretch in line]
        if not any(weights):
            weights=[int(bool(item.expandingDirections()&Qt.Orientation.Horizontal)) for item,_ in line]
        if not any(weights):
            weights=[1]*len(line)
        if spare>0:
            for i,weight in enumerate(weights):
                widths[i]+=int(spare*weight/sum(weights))
        return [min(w,max(1,item.maximumSize().width())) for (item,_),w in zip(line,widths)]

    def _arrange(self,rect,place):
        margins=self.contentsMargins()
        area=rect.marginsRemoved(margins)
        y=area.y()
        for number,line in enumerate(self._lines(area.width())):
            if number:
                y+=self._gap()
            widths=self._widths(line,area.width())
            heights=[max(item.sizeHint().height(),item.heightForWidth(w) if item.hasHeightForWidth() else 0)
                for (item,_),w in zip(line,widths)]
            height=max(heights)
            if place:
                x=area.x()
                for (item,_),w in zip(line,widths):
                    h=min(height,item.maximumSize().height())
                    item.setGeometry(QRect(QPoint(x,y+(height-h)//2),QSize(w,h)))
                    x+=w+self._gap()
            y+=height
        return y-rect.y()+margins.bottom()


class LongCheckBox(QCheckBox):
    """A check box whose sentence is drawn on several lines; text() still returns the sentence as given."""
    LINE=360

    def __init__(self,text="",parent=None):
        super().__init__(parent)
        self._words=""
        self.setText(text)

    def text(self):
        return self._words

    def setText(self,text):
        self._words=text
        lines,line=[],""
        for word in text.split(" "):
            longer=(line+" "+word).strip()
            if line and self.fontMetrics().horizontalAdvance(longer)>self.LINE:
                lines.append(line)
                longer=word
            line=longer
        super().setText("\n".join([*lines,line]))
