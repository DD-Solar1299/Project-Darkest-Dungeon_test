"""Bounded presentation of an already supplied page, not a data/search service."""
from PySide6.QtCore import Qt,QSignalBlocker
from PySide6.QtWidgets import QListWidget,QListWidgetItem

class ProjectionList(QListWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.setWordWrap(True)
        self.setUniformItemSizes(False)

    def selected_payload(self):
        item=self.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def replace_rows(self,rows,*,identity=None,select_first=False):
        """Preserve exact selection only if supplied identity survives.
        Labels are never identifiers. No cross-page or global reorder.
        Callers update dependent details after this synchronous operation.
        """
        prior=self.selected_payload()
        previous_key=identity(prior) if identity is not None and prior is not None else None
        prior_scroll=self.verticalScrollBar().value()
        blocker=QSignalBlocker(self)
        self.clear()
        for text,payload in rows:
            item=QListWidgetItem(text)
            item.setData(Qt.ItemDataRole.UserRole,payload)
            self.addItem(item)
            if previous_key is not None and identity(payload)==previous_key:
                self.setCurrentItem(item)
        if select_first and self.count() and self.currentRow()<0:
            self.setCurrentRow(0)
        if previous_key is not None and self.currentRow()>=0 and identity(self.selected_payload())==previous_key:
            self.verticalScrollBar().setValue(prior_scroll)
        del blocker
