"""P02 read-only registered relation graph (HD-U04).

Projection uses precisely the existing lookup items, not an inferred graph.
A scrollable fan-out layout keeps one selectable edge label per relation ID.
"""
from PySide6.QtCore import Qt,Signal,QRectF
from PySide6.QtGui import QPen,QBrush,QColor,QFontMetrics,QPainter
from PySide6.QtWidgets import QGraphicsView,QGraphicsScene,QGraphicsItem
from dd_viewer.frontend.app.registered_relation_editor import ref_label,relation_text
from dd_viewer.frontend.ui_language import ui_text

class RegisteredRelationGraph(QGraphicsView):
    relation_selected=Signal(object)

    def __init__(self,ui=None):
        super().__init__()
        self.ui=ui or (lambda key:ui_text('en',key))
        self._scene=QGraphicsScene(self)
        self.setScene(self._scene)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setAlignment(Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignTop)
        self._labels={}
        self._targets=()
        self._scene.selectionChanged.connect(self._changed)
        self.setMinimumHeight(180)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)

    @property
    def relation_ids(self):
        return tuple(self._labels)

    @property
    def target_refs(self):
        return self._targets

    def _changed(self):
        for item in self._scene.selectedItems():
            rid=item.data(0)
            if rid in self._labels:
                self.relation_selected.emit(rid)
                return

    def select_id(self,rid):
        old=self._scene.blockSignals(True)
        try:
            self._scene.clearSelection()
            item=self._labels.get(rid)
            if item is not None:
                item.setSelected(True)
                self.ensureVisible(item)
        finally:self._scene.blockSignals(old)

    def keyPressEvent(self,event):
        if self.isEnabled() and self._labels and event.key() in (Qt.Key.Key_Up,Qt.Key.Key_Down,Qt.Key.Key_Home,Qt.Key.Key_End):
            ids=self.relation_ids
            current=next((rid for rid,item in self._labels.items() if item.isSelected()),None)
            index=ids.index(current) if current is not None else -1
            if event.key()==Qt.Key.Key_Home:target=0
            elif event.key()==Qt.Key.Key_End:target=len(ids)-1
            elif event.key()==Qt.Key.Key_Up:target=max(0,index-1)
            else:target=min(len(ids)-1,index+1)
            self.select_id(ids[target])
            self.relation_selected.emit(ids[target])
            event.accept()
            return
        super().keyPressEvent(event)

    def _box(self,x,y,w,h,title,subtitle,tip,*,rid=None,stale=False):
        palette=self.palette()
        border=QColor("#b7791f") if stale else palette.color(palette.ColorRole.Mid)
        fill=palette.color(palette.ColorRole.Base)
        box=self._scene.addRect(x,y,w,h,QPen(border,1.5),QBrush(fill))
        box.setToolTip(tip)
        box.setZValue(2)
        if rid is not None:
            box.setData(0,rid)
            box.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable,True)
        for offset,value in ((4,title),(24,subtitle)):
            text=self._scene.addSimpleText(QFontMetrics(self.font()).elidedText(value,Qt.TextElideMode.ElideRight,int(w-16)),self.font())
            text.setBrush(QBrush(palette.color(palette.ColorRole.Text)))
            text.setPos(x+8,y+offset)
            text.setZValue(3)
            text.setToolTip(tip)
            text.setAcceptedMouseButtons(Qt.MouseButton.NoButton)
        return box

    def present(self,lookup):
        old=self._scene.blockSignals(True)
        try:
            self._labels={}
            self._targets=()
            self._scene.clear()
            if lookup is None or not lookup.items:
                self._scene.setSceneRect(QRectF(0,0,1,1))
                return
            groups={}
            for item in lookup.items:
                groups.setdefault(item.other_endpoint,[]).append(item)
            self._targets=tuple(groups)
            self._box(10,10,190,52,lookup.hero_ref.data_id,self.ui("label.selected_hero")+lookup.hero_ref.source.value,
                ref_label(lookup.hero_ref))
            pen=QPen(self.palette().color(self.palette().ColorRole.Mid),1.5)
            # Shared vertical trunk is layout only; each horizontal branch
            # corresponds to exactly one existing relation ID.
            y=90
            end_y=90
            for ref,entries in groups.items():
                first_y=y
                for item in entries:
                    row=item.record
                    stale=item.selected_revision_status!="EXACT_SELECTED_REVISION"
                    cy=y+26
                    line=QPen(pen)
                    if stale:line.setStyle(Qt.PenStyle.DashLine)
                    self._scene.addLine(220,cy,730,cy,line)
                    label=self._box(250,y,340,52,row.draft.name,
                        row.draft.kind.value+" | "+self.ui("status.revision_mismatch" if stale else "status.user_registered_unverified"),
                        relation_text(item,self.ui),rid=row.relation_id,stale=stale)
                    self._labels[row.relation_id]=label
                    end_y=cy
                    y+=62
                height=max(52,y-first_y-10)
                # Target rectangle spans parallel relation branches; never
                # coalesce targets by name or by data_id alone.
                self._box(730,first_y,220,height,ref.data_id,ref.source.value+" | "+str(ref.source_id)[:8],
                    ref_label(ref))
                y+=12
            self._scene.addLine(200,36,220,36,pen)
            self._scene.addLine(220,36,220,end_y,pen)
            self._scene.setSceneRect(QRectF(0,0,970,y+8))
        finally:self._scene.blockSignals(old)
