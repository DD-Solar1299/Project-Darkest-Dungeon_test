"""Performance screen (Analysis & Research > analysis.performance).

Left: which sources and what to measure. Right: the observed numbers, whether the results stayed
the same, and the difference from a saved run made under the same conditions. Nothing is applied,
changed or deleted from here.
"""
from PySide6.QtCore import Qt,QTimer
from PySide6.QtWidgets import (QWidget,QVBoxLayout,QHBoxLayout,QListWidget,QListWidgetItem,QSplitter,QComboBox,QSpinBox,QTreeWidget,
    QTreeWidgetItem,QHeaderView,QLineEdit,QCheckBox)
from dd_viewer.frontend.components.primitives import ActionButton,label as plain_label
from dd_viewer.modules import app_context,load
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation,SOURCE_TYPES
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_performance import (MAX_REPEATS,ROUTE,SCOPE_RUN,SCOPE_SOURCES,Group,MeasureState,Part,PerformanceReport,
    PerformanceSources,Unit,compare)

PREFIX="alpha.analysis_performance."
STORAGE="dd_viewer.backend.settings.performance_history_storage:PerformanceHistoryStorage"
KEY=Qt.ItemDataRole.UserRole
COLUMNS=("item","value","change","range","detail")


def saved_body(report):
    """The part of a run that is kept: numbers and conditions, no path and no file name."""
    return {"environment":dict(report.environment),"conditions":dict(report.conditions),
        "data":[[label,files,size,digest] for _,label,files,size,digest in report.data],
        "measures":{m.key:list(m.values) for m in report.measures if m.values},
        "checks":[[c.name,c.matched,c.detail] for c in report.checks]}


class AnalysisPerformancePanel(QWidget):
    routes=(ROUTE,)

    def __init__(self,shell,bridge):
        super().__init__()
        self.setObjectName("analysisPerformancePanel")
        self.shell,self.bridge=shell,bridge
        self.task_id=self.queued=self.sources=self.report=self.message=None
        self.measuring=False
        self.storage=load(STORAGE)(app_context().app_root)
        self.results=()
        root=QVBoxLayout(self)
        root.setContentsMargins(0,0,0,0)
        self.intro=plain_label()
        root.addWidget(self.intro)
        self.status=plain_label()
        self.status.setObjectName("performanceStatus")
        root.addWidget(self.status)
        split=QSplitter(Qt.Orientation.Horizontal)
        split.addWidget(self._build_left())
        split.addWidget(self._build_right())
        split.setStretchFactor(1,3)
        split.setMinimumHeight(600)
        root.addWidget(split,1)
        if bridge is not None:
            bridge.completed.connect(self.completed)
        self.hide()
        self._load_results()
        self.translate()

    # -- layout ------------------------------------------------------------
    def _button(self,name,slot,layout,role=None):
        button=ActionButton(role=role) if role else ActionButton()
        button.setObjectName("performance"+name)
        button.clicked.connect(lambda *_:slot())
        layout.addWidget(button)
        return button

    def _build_left(self):
        left=QWidget()
        side=QVBoxLayout(left)
        side.setContentsMargins(0,0,0,0)
        self.source_title=plain_label()
        side.addWidget(self.source_title)
        self.source_list=QListWidget()
        self.source_list.setObjectName("performanceSources")
        self.source_list.setWordWrap(True)
        side.addWidget(self.source_list,1)
        self.part_title=plain_label()
        side.addWidget(self.part_title)
        self.part_boxes={}
        for part in Part:
            box=self.part_boxes[part]=QCheckBox()
            box.setObjectName("performancePart_"+part.value)
            box.setChecked(True)
            side.addWidget(box)
        row=QHBoxLayout()
        self.repeat_label=plain_label(wrap=False)
        self.repeat_box=QSpinBox()
        self.repeat_box.setObjectName("performanceRepeats")
        self.repeat_box.setRange(1,MAX_REPEATS)
        self.repeat_box.setValue(3)
        row.addWidget(self.repeat_label)
        row.addWidget(self.repeat_box)
        row.addStretch(1)
        side.addLayout(row)
        row=QHBoxLayout()
        self.run_button=self._button("Run",self.run,row,"primary")
        self.stop_button=self._button("Stop",self.stop,row)
        row.addStretch(1)
        side.addLayout(row)
        return left

    def _build_right(self):
        right=QWidget()
        side=QVBoxLayout(right)
        side.setContentsMargins(0,0,0,0)
        row=QHBoxLayout()
        self.result_box=QComboBox()
        self.result_box.setObjectName("performanceResults")
        self.result_box.currentIndexChanged.connect(lambda _:self._render())
        self.name_edit=QLineEdit()
        self.name_edit.setObjectName("performanceName")
        self.name_edit.setMaxLength(80)
        row.addWidget(self.result_box,1)
        row.addWidget(self.name_edit,1)
        self.save_button=self._button("Save",self.save_result,row)
        side.addLayout(row)
        self.summary=plain_label()
        self.summary.setObjectName("performanceSummary")
        side.addWidget(self.summary)
        self.table=QTreeWidget()
        self.table.setObjectName("performanceTable")
        self.table.setColumnCount(len(COLUMNS))
        self.table.setWordWrap(True)
        side.addWidget(self.table,1)
        return right

    # -- text ----------------------------------------------------------------
    def text(self,key,**values):
        value=self.shell.ui(PREFIX+key).removeprefix(PREFIX)        # an unknown key comes back as the key
        return value.format(**values) if values else value

    def translate(self):
        self.intro.setText(self.text("intro"))
        self.source_title.setText(self.text("sources"))
        self.source_list.setAccessibleName(self.text("sources"))
        self.part_title.setText(self.text("parts"))
        for part,box in self.part_boxes.items():
            box.setText(self.text("part."+part.value))
        self.repeat_label.setText(self.text("repeats"))
        self.repeat_box.setAccessibleName(self.text("repeats"))
        for button,key in ((self.run_button,"run"),(self.stop_button,"stop"),(self.save_button,"save")):
            button.setText(self.text(key))
            button.setAccessibleName(self.text(key))
        self.name_edit.setPlaceholderText(self.text("result.name"))
        self.name_edit.setAccessibleName(self.text("result.name"))
        self.result_box.setAccessibleName(self.text("result.none"))
        self.table.setHeaderLabels([self.text("column."+c) for c in COLUMNS])
        self._fill_sources()
        self._fill_results()
        self._say(self.message)

    def _say(self,key):
        self.message=key
        lines=[self.text(key)] if key else []
        if self.sources is not None and not self.sources.sources:
            lines.append(self.text("no_sources"))
        self.status.setText("\n".join(lines))
        self.status.setVisible(bool(lines))
        self.run_button.setEnabled(not self.measuring)
        self.stop_button.setEnabled(self.measuring)

    # -- requests ------------------------------------------------------------
    def show_route(self,route):
        self.setVisible(route==ROUTE)
        if route==ROUTE and not self.measuring:
            self._submit(Query(SCOPE_SOURCES,self._language()))     # sources may have changed on another screen

    def _language(self):
        settings=self.shell.applied_settings
        return settings.game_language if settings is not None else self.shell.language

    def _submit(self,query):
        if self.bridge is None:
            self._say("no_data")
            return
        self.measuring=query.scope==SCOPE_RUN
        if not self.bridge.accepting:
            self.queued=query                   # only the newest request matters
            self._say("waiting")
            return
        panel=self.shell.read_panel
        types=(tuple(panel.selected_types) if panel is not None else ()) or tuple(SOURCE_TYPES)
        try:
            self.task_id=self.bridge.submit(ReadCommand(ReadOperation.MODULE_READ,query=query,source_types=types)).operation_id
        except ValueError:
            self.measuring=False
            self._say("rejected")
            return
        self._say("measuring" if self.measuring else "loading")

    def completed(self,event,result):
        if event.task.operation_id!=self.task_id:
            if self.queued is not None:
                QTimer.singleShot(0,self._send_queued)
            return
        self.task_id=None
        self.measuring=self.queued is not None and self.queued.scope==SCOPE_RUN
        if result.status is ResultStatus.CANCELLED:
            self._say("cancelled")
        elif result.status is ResultStatus.ERROR or result.data is None:
            key=result.errors[0].message_key if result.errors else PREFIX+"no_data"
            self._say(key.removeprefix(PREFIX) if key.startswith(PREFIX) else "rejected")
        elif isinstance(result.data,PerformanceSources):
            self.sources=result.data
            self._fill_sources()
            self._say(None)
        elif isinstance(result.data,PerformanceReport):
            self.report=result.data
            self._render()
            self._say(None)
        if self.queued is not None:
            QTimer.singleShot(0,self._send_queued)

    def _send_queued(self):
        query,self.queued=self.queued,None
        if query is not None:
            self._submit(query)

    def run(self):
        sources=tuple(self.source_list.item(i).data(KEY) for i in range(self.source_list.count())
            if self.source_list.item(i).checkState()==Qt.CheckState.Checked)
        parts=tuple(p.value for p,box in self.part_boxes.items() if box.isChecked())
        if not sources or not parts:
            self._say("error.empty")
            return
        self._submit(Query(SCOPE_RUN,self._language(),filters={"sources":sources,"parts":parts,"repeats":self.repeat_box.value()}))

    def stop(self):
        """Stops at the next safe point; a stopped run leaves no result."""
        if self.task_id is None:
            self.queued,self.measuring=None,False
            self._say("cancelled")
        elif self.bridge.cancel(self.task_id):
            self._say("stopping")

    # -- sources and saved results ----------------------------------------------
    def _fill_sources(self):
        if self.sources is None:
            return
        off={self.source_list.item(i).data(KEY) for i in range(self.source_list.count()) if self.source_list.item(i).checkState()!=Qt.CheckState.Checked}
        self.source_list.clear()
        for s in self.sources.sources:
            state=self.text("source.line",files=s.files,size=self._number(s.size,Unit.BYTES)) if s.ready else self.text("source.not_loaded")
            item=QListWidgetItem(f"{s.label}\n{state}")
            item.setData(KEY,s.source_id)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked if s.source_id in off else Qt.CheckState.Checked)
            self.source_list.addItem(item)

    def _load_results(self):
        try:
            self.results=self.storage.list()
        except OSError:
            self.results=()

    def _fill_results(self):
        held=self.result_box.currentData()
        self.result_box.blockSignals(True)
        self.result_box.clear()
        self.result_box.addItem(self.text("result.none"),None)
        for r in self.results:
            self.result_box.addItem(self.text("result.line",name=r["name"],date=r["saved_at"][:16].replace("T"," ")),r["result_id"])
        self.result_box.setCurrentIndex(max(0,self.result_box.findData(held)))
        self.result_box.blockSignals(False)
        self._render()

    def save_result(self):
        if self.report is None:
            self._say("result.nothing")
            return
        if not self.name_edit.text().strip():
            self._say("result.need_name")
            return
        try:
            self.storage.save(self.name_edit.text(),saved_body(self.report))
        except (OSError,ValueError):
            self._say("result.failed")
            return
        self._load_results()
        self._fill_results()
        self._say("result.done" if self.storage.persistent else "result.memory")

    # -- result --------------------------------------------------------------
    @staticmethod
    def _number(value,unit):
        if unit is Unit.SECONDS:
            return f"{value*1000:,.3g} ms" if value<1 else f"{value:,.2f} s"
        if unit is Unit.BYTES:
            sign,value="-" if value<0 else "",abs(value)
            for name,size in (("GB",1<<30),("MB",1<<20),("KB",1<<10)):
                if value>=size:
                    return f"{sign}{value/size:,.1f} {name}"
            return f"{sign}{value:,.0f} B"
        return f"{value*100:,.1f}%" if unit is Unit.RATIO else f"{value:,.0f}"

    def _detail(self,m):
        counts=dict(m.counts)
        parts=[self.text("count."+k,value=self._number(v,Unit.BYTES) if k=="bytes" else f"{v:,}") for k,v in m.counts]
        if m.unit is Unit.SECONDS and m.middle and "bytes" in counts:
            parts.append(self.text("rate",files=f"{counts['files']/m.middle:,.0f}",size=self._number(counts["bytes"]/m.middle,Unit.BYTES)))
        return " · ".join(parts)

    def _slowest(self):
        """The stage that took most of a full index run. A place to look, not a verdict."""
        sums={}
        for m in self.report.measures:
            stage={(Group.SCAN,"scan"):"scan",(Group.PARSE,"parse"):"parse",(Group.INDEX,"rest"):"rest"}.get((m.group,m.name))
            if stage and m.middle is not None:
                sums[stage]=sums.get(stage,0)+m.middle
        if len(sums)<3 or not sum(sums.values()):
            return None
        stage=max(sums,key=sums.get)
        return self.text("slowest",stage=self.text("stage."+stage),share=f"{sums[stage]/sum(sums.values())*100:.0f}")

    def _memory(self):
        """What memory did over the repeats; a rise is only something to look at."""
        held=next((m.values for m in self.report.measures if (m.group,m.name)==(Group.MEMORY,"released")),())
        if len(held)<3:
            return None
        rising=all(b>a for a,b in zip(held,held[1:]))
        return self.text("memory.rising" if rising else "memory.steady",change=self._number(held[-1]-held[0],Unit.BYTES))

    def _render(self):
        self.table.clear()
        self.summary.setVisible(True)
        if self.report is None:
            self.summary.setText(self.text("hint"))
            return
        lines=[self.text("note")]
        lines+=[line for line in (self._slowest(),self._memory()) if line]
        baseline=next((r for r in self.results if r["result_id"]==self.result_box.currentData()),None)
        changes={}
        if baseline is not None:
            blocked,found=compare(baseline,saved_body(self.report))
            if blocked:
                lines.append(self.text("compare.blocked",names=", ".join(self.text("env."+k) for k in blocked)))
            else:
                changes={d.key:d for d in found}
                old,new=baseline["environment"],dict(self.report.environment)
                other=[self.text("env."+k)+f" {old.get(k)} / {new[k]}" for k in ("program","parser","classifier") if old.get(k)!=new[k]]
                lines.append(self.text("compare.same",name=baseline["name"])+(" "+self.text("compare.versions",names=", ".join(other)) if other else ""))
        self.summary.setText("\n".join(lines))
        bad=[c for c in self.report.checks if c.matched is False]
        group=self._group("checks")
        for check in self.report.checks:
            key="check.unknown" if check.matched is None else "check.yes" if check.matched else "check.no"
            QTreeWidgetItem(group,[self.text("check."+check.name),self.text(key),"","",check.detail])
        group.setText(1,self.text("check.no") if bad else "")
        groups={}
        for m in self.report.measures:
            parent=groups.get(m.group) or groups.setdefault(m.group,self._group(m.group.value))
            name=self.text(f"{m.group.value}.{m.name}")
            subject=self.text("kind."+m.subject) if m.group is Group.PARSE else m.label
            many=len(set(m.values))>1
            change=changes.get(m.key)
            row=QTreeWidgetItem(parent,[f"{name} · {subject}" if subject else name,
                self._number(m.middle,m.unit) if m.values else self.text("state."+m.state.value if m.name!="other" else "state.not_parsed"),
                self._change(change) if change else "",
                f"{self._number(min(m.values),m.unit)} ~ {self._number(max(m.values),m.unit)}" if many else "",self._detail(m)])
            for column in (0,4):
                row.setToolTip(column,row.text(column))
        group=self._group("environment")
        for key,value in self.report.environment:
            if key=="memory" and value:
                value=self._number(int(value),Unit.BYTES)
            QTreeWidgetItem(group,[self.text("env."+key),value or self.text("state.unknown")])
        self.table.setColumnHidden(2,not changes)
        self.table.expandAll()
        for name in (Group.STORAGE.value,"environment"):
            for i in range(self.table.topLevelItemCount()):
                if self.table.topLevelItem(i).data(0,KEY)==name:
                    self.table.topLevelItem(i).setExpanded(False)
        header=self.table.header()
        for i in range(len(COLUMNS)):
            header.setSectionResizeMode(i,QHeaderView.ResizeMode.Interactive)
        for i,width in enumerate((290,100,170,150,420)):
            self.table.setColumnWidth(i,width)

    def _group(self,key):
        item=QTreeWidgetItem(self.table,[self.text("group."+key)])
        item.setData(0,KEY,key)
        return item

    def _change(self,change):
        if change.ratio is None:
            return self.text("change.none")
        text=f"{change.ratio*100:+,.1f}%"
        return self.text("change.overlap",value=text) if change.overlap else text
