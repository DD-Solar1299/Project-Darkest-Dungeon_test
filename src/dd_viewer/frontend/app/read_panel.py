"""P01 source/settings and search presentation. No direct filesystem or DB access."""
from dataclasses import dataclass
from pathlib import Path,PureWindowsPath
from PySide6.QtCore import Qt,QTimer,Signal
from PySide6.QtWidgets import (QAbstractItemView,QListView,QTreeView,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QLineEdit,QComboBox,QPushButton,
    QListWidget,QListWidgetItem,QMessageBox,QDialog,QDialogButtonBox,QCheckBox,QFileDialog,QPlainTextEdit)
from dd_viewer.frontend.components.primitives import ActionButton,TextField,SelectField,label as plain_label,CommittedSearchInput
from dd_viewer.frontend.components.collection import ProjectionList
from dd_viewer.frontend.components.dialogs import confirm as confirm_dialog,MultiSelectDialog
from dd_viewer.frontend.components.state import ViewStateLabel,Presentation,DataState,PermissionDisplay,from_result,count_text
from dd_viewer.shared.contracts.read_session import (ReadCommand,ReadOperation,MAX_PICKED,SOURCE_TYPES,SourceUpdate,CandidateView)
from dd_viewer.shared.contracts.query import Query,PageRequest
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceType,SourceStatus,RecordRef
from dd_viewer.shared.models.navigation import RouteSupport
from dd_viewer.shared.models.preferences import FavoriteTarget,FavoriteKind
from dd_viewer.frontend.app.viewer_preview import ViewerPreview
from dd_viewer.shared.models.viewer import ViewerDetail
from dd_viewer.shared.models.catalog import CATEGORY_BY_ENTITY
from dd_viewer.shared.models.localization import LocalizationFileList,LocalizationIntegrity,LocalizationStatus

TYPES={
    SourceType.BASE_GAME:("기본 게임","Base Game"),
    SourceType.LOCAL_MOD:("로컬 모드","Local Mods"),
    SourceType.STEAM_MOD:("스팀 모드","Steam Workshop Mods"),
    SourceType.USER_CUSTOM:("사용자 모드","User Custom Mods"),
}
ROUTES=dict(zip(("data.base","data.local","data.steam","data.custom"),SOURCE_TYPES))

SP="alpha.sourcepaths."
ASIDE=(ReadOperation.PREVIEW,ReadOperation.REGISTER)     # possible while a source is being read
CHANGES=(ReadOperation.REGISTER,ReadOperation.REFRESH,ReadOperation.REMOVE,ReadOperation.USE_GAME,ReadOperation.RELOCATE,ReadOperation.DEFAULTS)


@dataclass(frozen=True,slots=True)
class SearchReturnContext:
    text: str
    field: str
    match: str
    source_types: tuple[SourceType,...]
    language: str
    selected: RecordRef | None
    scroll: int


class ReadPanel(QWidget):
    suggestionsChanged=Signal()   # what the list under the search box shows may be different now
    searchEntered=Signal()        # the user asked for the full results on the page

    def __init__(self,shell,bridge):
        super().__init__()
        self.shell,self.bridge=shell,bridge
        self.rows=()                 # sources the screens read
        self.all_rows=()             # also games that are registered but not in use, with their mods
        self.rows_observed=False
        self.suggested={}            # source type -> usual folder of its mods
        self.picked=("",())          # (text shown in the path field, folders) of the last pick of several
        self.defaults=None           # ((type, folder), ...) the program found; None before it looked
        self.starting=False          # the program itself is reading what is not read yet
        self.look_defaults=False     # the default folders are looked for next
        self.closing=False
        self.filled=""               # path this screen put into the field itself
        self.relocating=None         # row waiting for the folder it was moved to
        self.outcome_ids=set()
        self.outcome=None            # (added, refused, extra text) of the last registration
        self._restore=None
        self.selected_types=SOURCE_TYPES
        self.candidate=None
        self.command=None
        self.query_epoch=0
        self.submitted_epoch=-1
        self.pending_search=False
        self.entered=""              # the text whose full results are on the page
        self.cursor=None
        self.current_page=None
        self.hit_items=[]
        self.last_state=""
        self.route="home"
        self.detail_epoch=0
        self.detail_request_epoch=-1
        self.layout_root=QVBoxLayout(self)
        self.layout_root.setContentsMargins(0,0,0,0)
        self.source_box=QWidget()
        source_layout=QVBoxLayout(self.source_box)
        source_layout.setContentsMargins(0,0,0,0)
        self.session_note=plain_label()
        self.session_note.setWordWrap(True)
        source_layout.addWidget(self.session_note)
        self.registration=QWidget()
        reg=QVBoxLayout(self.registration)
        reg.setContentsMargins(0,0,0,0)
        self.kind=SelectField()
        for kind in SOURCE_TYPES:
            self.kind.addItem(kind.value,kind.value)
        self.path=TextField()
        self.path.setMaxLength(32768)
        self.browse=ActionButton()
        self.browse.clicked.connect(self.browse_folder)
        self.browse_many=ActionButton()
        self.browse_many.clicked.connect(self.browse_folders)
        self.find_defaults=ActionButton()
        self.find_defaults.clicked.connect(self.add_defaults)
        path_row=QHBoxLayout()
        path_row.addWidget(self.path,1)
        path_row.addWidget(self.browse)
        path_row.addWidget(self.browse_many)
        path_row.addWidget(self.find_defaults)
        self.kind_hint=plain_label()
        self.kind_hint.setWordWrap(True)
        self.kind_hint.setProperty("tone","muted")
        self.preview=ActionButton(role="secondary")
        self.preview.clicked.connect(self.preview_source)
        self.register=ActionButton(role="primary")
        self.register.clicked.connect(self.register_source)
        self.preview_note=plain_label()
        self.preview_note.setWordWrap(True)
        self.preview_note.setTextFormat(Qt.TextFormat.PlainText)
        for w in (self.kind,):
            reg.addWidget(w)
        reg.addWidget(self.kind_hint)
        reg.addLayout(path_row)
        for w in (self.preview,self.preview_note,self.register):
            reg.addWidget(w)
        self.path.textChanged.connect(self.invalidate_candidate)
        self.kind.currentIndexChanged.connect(self.kind_changed)
        source_layout.addWidget(self.registration)
        self.source_list=ProjectionList()
        self.source_list.setMinimumHeight(120)
        self.source_list.currentItemChanged.connect(lambda *_:self.update_buttons())
        source_layout.addWidget(self.source_list)
        controls=QHBoxLayout()
        self.refresh=ActionButton()
        self.refresh.clicked.connect(self.refresh_source)
        self.remove=ActionButton()
        self.remove.clicked.connect(self.remove_source)
        self.settings_link=ActionButton()
        self.settings_link.clicked.connect(lambda:self.shell.open_route("settings"))
        self.cancel=ActionButton()
        self.cancel.clicked.connect(self.cancel_task)
        self.use_game=ActionButton()
        self.use_game.clicked.connect(self.use_selected_game)
        self.relocate=ActionButton()
        self.relocate.clicked.connect(self.relocate_source)
        self.open_overwrite=ActionButton()
        self.open_overwrite.clicked.connect(lambda:self.shell.open_address("dd1://tools.mod_builder?make=overwrite"))
        for w in (self.refresh,self.use_game,self.relocate,self.open_overwrite,self.remove,self.settings_link,self.cancel):
            controls.addWidget(w)
        source_layout.addLayout(controls)
        self.loc_box=QWidget()
        loc_layout=QVBoxLayout(self.loc_box)
        self.loc_list=None
        self.loc_report=None
        self.loc_message_key=None
        self._listed=None
        self._state_shown=None
        self.loc_reload_required=False
        self.loc_epoch=0
        self.loc_request_epoch=-1
        self.loc_load=ActionButton()
        self.loc_files=SelectField()
        self.loc_source=TextField()
        self.loc_target=TextField()
        self.loc_source.setMaxLength(64)
        self.loc_target.setMaxLength(64)
        self.loc_run=ActionButton()
        self.loc_summary=plain_label()
        self.loc_summary.setWordWrap(True)
        self.loc_summary.setTextFormat(Qt.TextFormat.PlainText)
        self.loc_result=QPlainTextEdit()
        self.loc_result.setReadOnly(True)
        self.loc_result.setMaximumHeight(180)
        loc_layout.addWidget(self.loc_load)
        loc_layout.addWidget(self.loc_files)
        languages=QHBoxLayout()
        languages.addWidget(self.loc_source)
        languages.addWidget(self.loc_target)
        languages.addWidget(self.loc_run)
        loc_layout.addLayout(languages)
        loc_layout.addWidget(self.loc_summary)
        loc_layout.addWidget(self.loc_result)
        source_layout.addWidget(self.loc_box)
        self.loc_load.clicked.connect(self.load_loc_files)
        self.loc_run.clicked.connect(self.run_loc_diagnosis)
        self.source_list.currentItemChanged.connect(self.invalidate_loc)
        self.loc_files.currentIndexChanged.connect(self.loc_choice_changed)
        self.loc_source.textChanged.connect(self.invalidate_loc_result)
        self.loc_target.textChanged.connect(self.invalidate_loc_result)
        self.layout_root.addWidget(self.source_box)

        self.search_box=QWidget()
        search_layout=QVBoxLayout(self.search_box)
        search_layout.setContentsMargins(0,0,0,0)
        self.search_options=QWidget(self)
        options=QVBoxLayout(self.search_options)
        self.field=SelectField()
        for value in ("all","data_id","raw"):
            self.field.addItem(value,value)
        self.match=SelectField()
        for value in ("contains","prefix","exact"):
            self.match.addItem(value,value)
        self.field.currentIndexChanged.connect(self.search_changed)
        self.match.currentIndexChanged.connect(self.search_changed)
        self.search_cancel=ActionButton()
        self.search_cancel.clicked.connect(self.cancel_task)
        for w in (self.field,self.match,self.search_cancel):
            options.addWidget(w)
        self.search_options.hide()
        self.search_status=ViewStateLabel(ui=shell.ui)
        self.search_status.setWordWrap(True)
        self.search_status.setTextFormat(Qt.TextFormat.PlainText)
        self.read_queue=[]           # registered sources still to be read after "read now"
        self.source_note=plain_label()
        self.source_note.setProperty("tone","muted")
        self.source_action=ActionButton(role="primary")
        self.source_action.clicked.connect(self.run_source_action)
        note_row=QHBoxLayout()
        note_row.addWidget(self.source_note,1)
        note_row.addWidget(self.source_action)
        self.menu_results=ProjectionList()
        self.menu_results.setMaximumHeight(100)
        self.menu_results.itemActivated.connect(lambda item:self.shell.open_route(item.data(Qt.ItemDataRole.UserRole)))
        self.results=ProjectionList()
        self.results.setMinimumHeight(220)
        self.results.currentRowChanged.connect(self.show_hit)
        self.results.itemActivated.connect(self.activate_hit)
        self.detail=plain_label()
        self.detail.setWordWrap(True)
        self.detail.setTextFormat(Qt.TextFormat.PlainText)
        self.record_favorite=ActionButton()
        self.record_favorite.clicked.connect(self.toggle_record_favorite)
        self.record_favorite.setVisible(shell.favorites is not None)
        self.open_hit=ActionButton(role="primary")
        self.open_hit.clicked.connect(self.open_selected_hit)
        self.open_record=ActionButton()
        self.open_record.clicked.connect(self.open_selected_record)
        self.next=ActionButton()
        self.next.clicked.connect(self.next_page)
        search_layout.addWidget(self.search_status)
        search_layout.addLayout(note_row)
        for w in (self.menu_results,self.results,self.detail):
            search_layout.addWidget(w)
        self.hit_buttons=QWidget()
        hit_row=QHBoxLayout(self.hit_buttons)
        hit_row.setContentsMargins(0,0,0,0)
        for w in (self.open_hit,self.open_record,self.record_favorite,self.next):
            hit_row.addWidget(w)
        hit_row.addStretch(1)
        search_layout.addWidget(self.hit_buttons)
        self.layout_root.addWidget(self.search_box)
        self.search_box.hide()
        self.viewer_preview=ViewerPreview(self)
        self.layout_root.addWidget(self.viewer_preview)
        self.viewer_preview.hide()
        self.task_status=plain_label()
        self.task_status.setWordWrap(True)
        self.task_status.setTextFormat(Qt.TextFormat.PlainText)
        self.layout_root.addWidget(self.task_status)
        self.timer=QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(300)
        self.timer.timeout.connect(self.run_search)
        shell.search.textChanged.connect(self.search_changed)
        shell.search.compositionChanged.connect(self.composition_changed)
        shell.search.returnPressed.connect(self.enter_search)
        bridge.completed.connect(self.completed)
        bridge.aside_completed.connect(self.completed_aside)
        bridge.event.connect(self.task_event)
        self.translate()
        self.show_route("home")

    def t(self,ko,en):
        return self.shell.tr_pair(ko,en)

    def label_type(self,kind):
        return self.shell.ui({SourceType.BASE_GAME:"menu.data.base",SourceType.LOCAL_MOD:"menu.data.local",SourceType.STEAM_MOD:"menu.data.steam",SourceType.USER_CUSTOM:"menu.data.custom"}[kind])

    def render_candidate(self):
        data=self.candidate
        if data is None:
            self.render_outcome()
            return
        ui=self.shell.ui
        status=data.status.value
        status_keys={"EMPTY":"status.empty","MISSING":"language.missing",
            **{code:"alpha.source."+code.lower() for code in ("CANDIDATE","VALID","INVALID","INACCESSIBLE","UNREGISTERED","CONFLICT")}}
        reason_keys={"empty":"status.empty","missing":"language.missing","inaccessible":"alpha.source.inaccessible",
            "missing game structure":"alpha.source.missing_structure","game folder; register as base game":"alpha.source.game_folder_as_mod","unsafe or unreadable structure":"alpha.source.unsafe_structure",
            "unrecognized structure":"alpha.source.unrecognized_structure","project.xml invalid or unsupported":"alpha.source.project_invalid",
            "PublishedFileId differs from folder":"alpha.source.published_folder_diff"}
        reasons=[]
        for reason in data.reasons:
            if reason in reason_keys:
                reasons.append(ui(reason_keys[reason]))
            elif reason in ("no mods in folder","too many folders","overwrite pack"):
                reasons.append(ui(SP+{"no mods in folder":"no_mods","too many folders":"too_many_folders","overwrite pack":"note.overwrite"}[reason]))
            elif reason.startswith(("structure:","binary_candidate:")):
                kind,raw=reason.split(":",1)
                reasons.append(ui("alpha.source."+kind).format(value=raw or "—"))
            elif reason in ("Title missing or ambiguous","PublishedFileId missing or ambiguous"):
                reasons.append(ui("alpha.source.metadata_missing_ambiguous").format(field=reason.split(" ",1)[0]))
            else:reasons.append(reason)  # Raw marker names and unknown evidence are never rewritten.
        details=status+" · "+ui(status_keys.get(status,status))+" · "+", ".join(reasons)
        lines=self.candidate_lines(data)
        if data.unusable:
            lines.append(ui(SP+"unusable").format(count=len(data.unusable),names=self.names(data.unusable)))
        self.preview_note.setText("\n".join(lines) if data.found or data.known else "\n".join((details,*lines)))
        self.preview_note.setToolTip(details if data.found or data.known else "")

    def names(self,items):
        shown=", ".join(items[:5])
        return shown+(self.shell.ui(SP+"more").format(count=len(items)-5) if len(items)>5 else "")

    def candidate_lines(self,data):
        """What registering this folder does, in plain words."""
        word=lambda key,**values:self.shell.ui(SP+key).format(**values)
        usable=data.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY)
        if not usable:
            return [word("advice.base_game" if data.source_type is SourceType.BASE_GAME else "advice.mod")]
        lines=[]
        if len(data.found)==1:
            lines.append(word("found_one",name=data.found[0][1],kind=self.label_type(data.found[0][0])))
        elif data.found:
            lines.append(word("found_many",count=len(data.found),names=self.names([name for _,name in data.found])))
        if data.found and data.known:
            lines.append(word("known",count=data.known))
        elif data.known:
            lines.append(word("all_known"))
        if data.moved is not None and data.moved[1]!=data.path:
            lines.append(word("was_at",path=data.moved[1]))
        kinds={kind for kind,_ in data.found}
        if kinds and kinds!={data.source_type}:
            lines.append(word("by_place",kind=", ".join(self.label_type(k) for k in SOURCE_TYPES if k in kinds)))
        if data.found and "overwrite pack" in data.reasons:
            lines.append(word("overwrite"))
        return lines

    def render_outcome(self):
        """The last registration stays readable while its files are read."""
        if self.outcome is None:
            return
        added,refused,extra=self.outcome
        word=lambda key,**values:self.shell.ui(SP+key).format(**values)
        left=len(self.read_queue)+(self.command is not None and self.command.operation is ReadOperation.REFRESH)
        unread=any(r.ref.source_id in self.outcome_ids and r.scan_state!="READY" for r in self.all_rows)
        lines=[word("reading",count=added,left=left) if left else word("stopped" if unread else "done",count=added)] if added else []
        if refused:
            lines.append(word("refused_some",count=len(refused),names=self.names([f"{name} ({self.shell.ui(key)})" for name,key in refused])))
        if extra is not None:
            lines.append(extra())
        self.preview_note.setToolTip("")
        self.preview_note.setText("\n".join(lines))

    def _listed_text(self):
        """The last status of the source list, in the program language of this moment."""
        self._listed=" · ".join(self.shell.ui(key) for key in self._status_keys)
        return self._listed

    def _state_text(self):
        """The state of the last task, in the program language of this moment."""
        self._state_shown=self.shell.ui("state.taskstate."+self.last_state.lower())
        return self._state_shown

    def translate(self):
        self.render_candidate()
        if self._listed is not None and self.task_status.text()==self._listed:
            self.task_status.setText(self._listed_text())
        elif self._state_shown is not None and self.task_status.text()==self._state_shown:
            self.task_status.setText(self._state_text())
        t=self.t
        self.session_note.setText(self.shell.ui(SP+"saved_note")
            if self.shell.app_data_root is not None else self.shell.ui("label.session_only_registration_cleared_on_exit_read_only_originals"))
        self.path.setPlaceholderText(self.shell.ui("hint.absolute_path_of_selected_source_folder"))
        self.path.setAccessibleName(self.shell.ui("hint.source_path"))
        self.kind.setAccessibleName(self.shell.ui("hint.source_type"))
        self.field.setAccessibleName(self.shell.ui("hint.search_field"))
        self.match.setAccessibleName(self.shell.ui("hint.match_mode"))
        self.results.setAccessibleName(self.shell.ui("hint.search_results"))
        self.source_list.setAccessibleName(self.shell.ui("hint.registered_sources"))
        for i,kind in enumerate(SOURCE_TYPES):
            self.kind.setItemText(i,self.label_type(kind))
        for i,key in enumerate(("label.id_raw_tokens",None,"label.raw_tokens")):
            self.field.setItemText(i,self.shell.ui(key) if key else "ID")
        for i,key in enumerate(("label.contains","label.prefix","label.exact")):
            self.match.setItemText(i,self.shell.ui(key))
        for widget,key in ((self.browse,"action.browse"),(self.browse_many,SP+"browse_many"),(self.find_defaults,SP+"find_defaults"),(self.preview,"action.preview"),
            (self.register,"action.register_and_refresh"),(self.refresh,"action.verify_refresh"),
            (self.use_game,SP+"use_game"),(self.relocate,SP+"relocate"),(self.open_overwrite,SP+"open_overwrite"),
            (self.remove,"action.remove_registration"),(self.settings_link,"label.path_settings"),
            (self.cancel,"action.request_cancel"),(self.search_cancel,"action.cancel_search"),(self.next,"action.next_page"),(self.open_record,"action.inspect_record"),(self.open_hit,"alpha.topbar.open_hit")):
            widget.setText(self.shell.ui(key))
            widget.setAccessibleName(self.shell.ui(key))
        self.render_kind_hint()
        self.loc_load.setText(self.shell.ui("alpha.loc.diagnostics_files"))
        self.loc_run.setText(self.shell.ui("alpha.loc.read_only_check"))
        self.loc_files.setAccessibleName(self.shell.ui("alpha.loc.file"))
        self.loc_source.setPlaceholderText(self.shell.ui("alpha.loc.source_language_id"))
        self.loc_target.setPlaceholderText(self.shell.ui("alpha.loc.target_language_id"))
        self.loc_result.setAccessibleName(self.shell.ui("alpha.loc.diagnostic_result"))
        self.render_sources()
        self.render_loc_summary()
        self.render_loc_result()
        self.update_buttons()
        self.update_record_favorite()
        self.search_status.translate_current()
        self.update_source_note()
        self.viewer_preview.translate()

    def show_route(self,route):
        self.route=route
        section=self.shell.preference_panel.section_id if self.shell.preference_panel is not None else "CFG-02"
        source_page=(route=="settings" and section=="CFG-02") or route=="data" or route in ROUTES
        self.source_box.setVisible(source_page)
        self.loc_box.setVisible(route=="data" or route in ROUTES)
        self.registration.setVisible(source_page)
        if route in ROUTES:
            index=self.kind.findData(ROUTES[route].value)
            if index!=self.kind.currentIndex():
                self.filled=self.path.text()   # a path typed for another kind does not follow to this one
                self.kind.setCurrentIndex(index)
        if source_page:
            self.fill_path()
        self.settings_link.setVisible(route!="settings")
        self.render_sources()
        self.update_buttons()

    def capture_return_context(self):
        target=self.record_target()
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        return SearchReturnContext(self.shell.search.text(),self.field.currentData(),self.match.currentData(),
            self.selected_types,language,target.record_ref if target is not None else None,self.results.verticalScrollBar().value())

    def restore_return_context(self,context):
        if not isinstance(context,SearchReturnContext) or not context.text.strip():
            return
        # Local search inputs may return; global preferences are not reverted.
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        self.field.setCurrentIndex(self.field.findData(context.field))
        self.match.setCurrentIndex(self.match.findData(context.match))
        self.shell.search.setText(context.text)
        if context.source_types==self.selected_types and context.language==language:
            self._restore=(self.query_epoch,context)
        self.enter_search()

    def current_kind(self):
        return SourceType(self.kind.currentData())

    def render_kind_hint(self):
        lines=[self.shell.ui(SP+"hint."+self.kind.currentData())]
        kind=self.current_kind()
        if self.defaults is not None and kind is not SourceType.USER_CUSTOM:
            folders=[path for k,path in self.defaults if k is kind]
            lines.append(self.shell.ui(SP+"default_path").format(path=" · ".join(folders)) if folders else self.shell.ui(SP+"no_default"))
        self.kind_hint.setText("\n".join(lines))

    def fill_path(self):
        """Offer the usual folder of the chosen kind; a path the person typed stays."""
        if self.path.text() not in ("",self.filled):
            return
        text=self.suggested.get(self.current_kind(),"")
        if any(row.path==text for row in self.all_rows):
            text=""
        self.filled=text
        if self.path.text()!=text:
            self.path.setText(text)

    def kind_changed(self,*_):
        self.outcome=None
        self.relocating=None
        self.invalidate_candidate()
        self.render_kind_hint()
        self.fill_path()

    def route_changed(self):
        self.outcome=None
        self.relocating=None
        self.invalidate_loc()
        self.invalidate_detail()
        self._restore=None
        self.shell.search.clear()
        self.invalidate_candidate()

    def invalidate_candidate(self,*_):
        self.candidate=None
        self.preview_note.clear()
        self.preview_note.setToolTip("")
        self.update_buttons()

    def browse_folder(self):
        if not self.can_register() or not self.browse.isEnabled():
            return
        path=QFileDialog.getExistingDirectory(self,self.shell.ui("label.select_source_folder"))
        if not path:
            return
        # QLineEdit truncates long strings; never submit a truncated source path.
        if len(path.encode("utf-16-le",errors="surrogatepass"))//2>self.path.maxLength():
            self.invalidate_candidate()
            self.preview_note.setText(self.shell.ui("error.code.invalid_input"))
            return
        self.path.setText(path)
        if self.can_register():
            self.preview_source()     # reading only; saves a step

    def browse_folders(self):
        """Several folders at once. The folder dialog of the system picks one only, so this is Qt's own."""
        if not self.can_register():
            return
        dialog=QFileDialog(self,self.shell.ui(SP+"browse_many_title"),self.start_folder())
        dialog.setFileMode(QFileDialog.FileMode.Directory)
        dialog.setOption(QFileDialog.Option.ShowDirsOnly,True)
        dialog.setOption(QFileDialog.Option.DontUseNativeDialog,True)
        dialog.setLabelText(QFileDialog.DialogLabel.LookIn,self.shell.ui("hint.source_path"))
        for name in ("fileTypeLabel","fileTypeCombo"):      # folders only; there is nothing to choose
            extra=dialog.findChild(QWidget,name)
            if extra is not None:
                extra.hide()
        for view in (*dialog.findChildren(QListView,"listView"),*dialog.findChildren(QTreeView)):
            view.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        if dialog.exec():
            self.pick_folders(dialog.selectedFiles())

    def start_folder(self):
        """Where picking several starts: the folder around the last registered source of this type."""
        kind=self.current_kind()
        row=next((r for r in reversed(self.all_rows) if r.ref.source_type is kind),None)
        return str(Path(row.path).parent) if row is not None else self.suggested.get(kind,"")

    def pick_folders(self,paths):
        paths=tuple(dict.fromkeys(paths))
        # The dialog also returns the folder it is in when a folder inside it was picked.
        paths=tuple(p for p in paths if not any(other!=p and Path(other).is_relative_to(p) for other in paths))
        if not paths:
            return
        text=paths[0] if len(paths)==1 else " | ".join(paths)     # "|" cannot be in a Windows folder name
        if len(paths)>MAX_PICKED or len(text.encode("utf-16-le",errors="surrogatepass"))//2>self.path.maxLength():
            self.invalidate_candidate()
            self.preview_note.setText(self.shell.ui(SP+"too_many_picked").format(count=MAX_PICKED))
            return
        self.picked=(text,paths if len(paths)>1 else ())
        self.path.setText(text)
        if self.can_register():
            self.preview_source()

    def can_register(self):
        """Folders can be looked at and registered when nothing runs, and also while a source is being read."""
        return self.bridge.accepting or self.bridge.accepting_aside

    def preview_source(self):
        if not self.can_register() or not self.path.text().strip():
            return
        self.outcome=None
        self.relocating=None
        self.invalidate_candidate()
        text,paths=self.picked
        self.submit(ReadCommand(ReadOperation.PREVIEW,path=self.path.text(),paths=paths if text==self.path.text() else (),
            source_type=SourceType(self.kind.currentData())))

    def register_source(self):
        candidate=self.candidate
        if candidate is None or not self.can_register():
            return
        message=self.shell.ui(SP+"ask_many").format(count=len(candidate.found)) if len(candidate.found)>1 else self.shell.ui("alpha.fa08.read_panel.7") if self.shell.app_data_root is not None else self.shell.ui("status.register_for_this_session_and_run_a_read_only_verification_refresh")
        if not self.confirm(message):
            return
        self.candidate=None
        self.submit(ReadCommand(ReadOperation.REGISTER,token=candidate.token,confirmed=True))

    def confirm(self,message):
        return confirm_dialog(self,self.shell.ui("common.confirm"),message)

    def selected_row(self):
        item=self.source_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item is not None else None

    def load_sources(self,*,defaults=False):
        """List the saved sources at start. ``defaults``: then register the installed games and their mods, and
        read what was never read, so that the program can be used without setting any path."""
        self.starting=defaults
        if self.bridge.accepting:
            self.submit(ReadCommand(ReadOperation.LIST))

    def add_defaults(self):
        """The button: also defaults that were removed before."""
        if self.bridge.accepting:
            self.submit(ReadCommand(ReadOperation.DEFAULTS,confirmed=True))

    def defaults_done(self,command,data):
        self.read_queue=[row.ref for row in self.rows if row.scan_state=="NOT_SCANNED" and row.observation is not SourceStatus.MISSING]
        if not command.confirmed:
            return
        self.starting=True               # screens take turns with this reading as well
        self.outcome_ids={ref.source_id for ref in (data.refresh_ref,*data.pending) if ref is not None}
        nothing=not data.added and not data.refused
        key="defaults_none" if not data.defaults else "defaults_known"
        self.outcome=(data.added,data.refused,(lambda:self.shell.ui(SP+key)) if nothing else None)
        self.render_outcome()

    def read_when_free(self):
        """Go on with the reading the program started itself. A screen that waits for its data goes first."""
        if self.starting:
            QTimer.singleShot(0,lambda:QTimer.singleShot(0,self.go_on))
        else:
            self.read_next_source()

    def go_on(self):
        if self.closing or not self.bridge.accepting:
            return                       # called again when the running task has ended
        if self.look_defaults:
            self.look_defaults=False
            self.submit(ReadCommand(ReadOperation.DEFAULTS))
        elif self.read_queue:
            self.read_next_source()
        else:
            self.starting=False

    def stop_starting(self,then):
        """The window is closing while the program reads on its own: stop, and call ``then`` when it has stopped.
        False when something the user started is running, or nothing is."""
        mine=self.starting and self.bridge.busy and self.command is not None and self.command.operation in (ReadOperation.REFRESH,ReadOperation.LIST,ReadOperation.DEFAULTS)
        if not mine:
            return False
        self.closing=True
        self.read_queue=[]
        def close(*_):
            self.starting=self.closing=False
            then()
        self.bridge.completed.connect(lambda *_:QTimer.singleShot(0,close),Qt.ConnectionType.SingleShotConnection)
        self.bridge.cancel()
        return True

    def refresh_source(self):
        row=self.selected_row()
        if row is not None and not self.bridge.busy and self.confirm(self.shell.ui("label.verify_the_selected_registered_source_using_full_fingerprints")):
            self.submit_refresh(row.ref)

    def submit_refresh(self,ref):
        self.submit(ReadCommand(ReadOperation.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True))

    def remove_source(self):
        row=self.selected_row()
        if row is not None and not self.bridge.busy and self.confirm(self.shell.ui("label.remove_registration_only_original_files_are_not_deleted")):
            self.submit(ReadCommand(ReadOperation.REMOVE,source_id=row.ref.source_id,source_revision=row.ref.source_revision,confirmed=True))

    def use_selected_game(self):
        row=self.selected_row()
        if row is not None and self.bridge.accepting:
            self.submit(ReadCommand(ReadOperation.USE_GAME,source_id=row.ref.source_id,source_revision=row.ref.source_revision,confirmed=True))

    def relocate_source(self):
        """Pick where a moved source is now; the preview decides whether it can be connected."""
        row=self.selected_row()
        if row is None or not self.bridge.accepting:
            return
        folder=QFileDialog.getExistingDirectory(self,self.shell.ui(SP+"relocate_pick").format(name=self.row_name(row)))
        if not folder or not self.bridge.accepting:
            return
        self.outcome=None
        self.invalidate_candidate()
        self.relocating=(row,folder)
        if not self.submit(ReadCommand(ReadOperation.PREVIEW,path=folder,source_type=row.ref.source_type)):
            self.relocating=None

    def finish_relocation(self,row,candidate):
        text=self.shell.ui(SP+"relocate_ask").format(name=self.row_name(row),old=row.path,new=candidate.path)
        if self.bridge.accepting and self.confirm(text):
            self.submit(ReadCommand(ReadOperation.RELOCATE,token=candidate.token,source_id=row.ref.source_id,
                source_revision=row.ref.source_revision,confirmed=True))

    @staticmethod
    def row_name(row):
        return PureWindowsPath(row.path).name       # splits both "\\" and "/"

    def row_text(self,row):
        ui=self.shell.ui
        head=self.label_type(row.ref.source_type)+" · "+self.row_name(row)
        if row.default:
            head+=" · "+ui(SP+"is_default")
        if row.note:
            head+=" ("+ui(SP+"note."+row.note)+")"
        games=sum(r.ref.source_type is SourceType.BASE_GAME for r in self.all_rows)
        if games>1 and (row.ref.source_type is SourceType.BASE_GAME or not row.in_use):
            head+=" · "+ui(SP+("in_use" if row.in_use else "resting"))
        if row.ref.source_type not in self.selected_types:
            head+=" · "+ui("label.excluded_from_common_scope")
        state="missing" if row.observation is SourceStatus.MISSING else row.scan_state.lower()
        return f"{head}\n{ui(SP+'state.'+state).format(count=count_text(row.committed_files))}\n{row.path}"

    def choose_scope(self):
        from PySide6.QtWidgets import QMenu,QWidgetAction
        menu=QMenu(self)
        box=QWidget(menu)
        layout=QVBoxLayout(box)
        checks=[]
        for kind in SOURCE_TYPES:
            check=QCheckBox(self.label_type(kind))
            check.setChecked(kind in self.selected_types)
            layout.addWidget(check)
            checks.append((kind,check))
        row=QHBoxLayout()
        apply=QPushButton(self.shell.ui('common.apply'))
        cancel=QPushButton(self.shell.ui('common.cancel'))
        row.addWidget(apply);row.addWidget(cancel);layout.addLayout(row)
        def commit():
            selected=tuple(kind for kind,check in checks if check.isChecked())
            if selected!=self.selected_types:
                self.selected_types=selected
                self.invalidate_loc();self.render_sources();self.search_changed()
                if self.shell.hero_list_panel is not None:self.shell.hero_list_panel.invalidate()
            menu.close()
        apply.clicked.connect(commit)
        cancel.clicked.connect(menu.close)
        action=QWidgetAction(menu);action.setDefaultWidget(box);menu.addAction(action)
        anchor=self.shell.scope_button
        # QMenu clamps to available screen geometry, including a bottom-edge anchor.
        menu.exec(anchor.mapToGlobal(anchor.rect().topLeft()))
        menu.deleteLater()

    def render_sources(self):
        rows=[]
        for row in self.all_rows:
            if self.route in ROUTES and row.ref.source_type!=ROUTES[self.route]:
                continue
            rows.append((self.row_text(row),row))
        self.source_list.replace_rows(rows,identity=lambda row:row.ref.source_id,select_first=True)
        self.update_source_note()
        if hasattr(self.shell,"scope_button"):
            ui,button,total=self.shell.ui,self.shell.scope_button,len(self.rows)
            selected=sum(row.ref.source_type in self.selected_types for row in self.rows)
            key="sources" if not total else "sources_all" if selected==total else "sources_some"
            button.setText(ui("alpha.topbar."+key).format(total=total,selected=selected)+" ▾")
            button.setAccessibleName(ui("hint.select_sources"))
            button.setToolTip(ui("alpha.topbar.sources_hint"))
            self.shell.update_home_sources()

    def update_buttons(self):
        busy=self.bridge.busy
        available=self.bridge.accepting
        registering=self.can_register()
        self.preview.setEnabled(registering and bool(self.path.text().strip()))
        for w in (self.path,self.kind,self.browse,self.browse_many):
            w.setEnabled(registering or not busy)
        self.find_defaults.setEnabled(available)
        self.register.setEnabled(registering and self.candidate is not None and self.candidate.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY)
            and bool(self.candidate.found or self.candidate.moved or not self.candidate.known))
        self.refresh.setEnabled(available and self.selected_row() is not None)
        self.remove.setEnabled(available and self.selected_row() is not None)
        picked=self.selected_row()
        self.relocate.setEnabled(available and picked is not None)
        self.use_game.setVisible(ROUTES.get(self.route,SourceType.BASE_GAME) is SourceType.BASE_GAME and sum(r.ref.source_type is SourceType.BASE_GAME for r in self.all_rows)>1)
        self.use_game.setEnabled(available and picked is not None and picked.ref.source_type is SourceType.BASE_GAME and not picked.in_use
            and picked.observation is not SourceStatus.MISSING)
        self.open_overwrite.setVisible(picked is not None and picked.note=="overwrite"
            and self.shell.state.service.resolve_menu("tools.mod_builder").supported)
        cancellable=self.bridge.cancellable and self.command is not None
        self.cancel.setEnabled(cancellable)
        self.search_cancel.setEnabled(cancellable and self.command.operation is ReadOperation.SEARCH)
        self.next.setEnabled(available and self.cursor is not None)
        self.open_record.setEnabled(available and self.record_target() is not None)
        self.open_hit.setEnabled(available and self.has_screen())
        self.source_action.setEnabled(available and not self.read_queue)
        self.viewer_preview.update_buttons()
        row=self.selected_row()
        eligible=(row is not None and row.scan_state=="READY" and row.ref.source_type in self.selected_types
            and (self.route=="data" or self.route in ROUTES))
        self.loc_load.setEnabled(available and eligible)
        choice=self.loc_files.currentData()
        self.loc_run.setEnabled(bool(available and eligible and self.loc_list is not None and choice is not None
            and self.loc_list.source_id==row.ref.source_id and choice.status is LocalizationStatus.OK
            and self.loc_source.text().strip() and self.loc_target.text().strip()
            and self.loc_source.text().strip().casefold()!=self.loc_target.text().strip().casefold()))
        for w in (self.loc_files,self.loc_source,self.loc_target):w.setEnabled(not busy)
        self.update_record_favorite()

    def invalidate_loc(self,*_):
        self.loc_epoch+=1
        self.loc_list=None
        self.loc_report=None
        self.loc_message_key=None
        self.loc_reload_required=False
        self.loc_files.blockSignals(True)
        self.loc_files.clear()
        self.loc_files.blockSignals(False)
        self.loc_summary.clear()
        self.loc_result.clear()
        if hasattr(self,"viewer_preview"):self.update_buttons()

    def invalidate_loc_result(self,*_):
        self.loc_epoch+=1
        self.loc_report=None
        self.loc_message_key=None
        self.loc_result.clear()
        self.update_buttons()

    def loc_choice_changed(self,*_):
        self.invalidate_loc_result()
        self.render_loc_result()

    def render_loc_summary(self):
        ui=self.shell.ui
        data=self.loc_list
        if self.loc_reload_required:
            self.loc_summary.setText("STALE — "+ui("alpha.loc.reload_files"))
        elif data is not None:
            self.loc_summary.setText(ui("alpha.loc.files_read_only")+" | "+ui("field.index_revision_value.4392014a").format(context_index_revision=data.index_revision)+" | "+ui("alpha.loc.file_count").format(count=len(data.items))
                +(" | STALE" if data.stale else "")+(" | TRUNCATED" if data.truncated else "")
                +(" | "+ui("alpha.loc.coverage_incomplete") if not data.coverage_complete else ""))

    def render_loc_result(self):
        ui=self.shell.ui
        data=self.loc_report
        if data is not None:
            def value(n):return "—" if n is None else str(n)
            lines=[ui("alpha.loc.not_approval"),data.file_ref.path,
                ui("common.source_id")+f": {data.file_ref.source_id} | SHA256: {data.file_ref.fingerprint.digest} | "+ui("field.index_revision_value.4392014a").format(context_index_revision=data.index_revision),
                f"{data.source_language} → {data.target_language} | {data.status}",
                ui("alpha.loc.entries").format(source=value(data.source_entries),target=value(data.target_entries),compared=data.compared_unique_keys),
                ui("alpha.loc.counts").format(missing=value(data.missing_occurrences),extra=value(data.extra_occurrences),issues=data.issue_count),
                ui("alpha.loc.coverage_status").format(complete=data.source_coverage_complete,truncated=data.truncated)]
            for issue in data.issues:
                lines.append(f"{issue.severity} | {issue.code} | {issue.key or '—'} | {value(issue.source_count)}/{value(issue.target_count)}"
                    +f" | {', '.join(issue.source_spans)} → {', '.join(issue.target_spans)}")
            self.loc_result.setPlainText("\n".join(lines))
        elif self.loc_message_key is not None:
            self.loc_result.setPlainText(ui(self.loc_message_key))
        else:
            choice=self.loc_files.currentData()
            if choice is not None:
                self.loc_result.setPlainText(choice.file_ref.path+" | "+choice.status.value+"\n"+ui("alpha.loc.observed_languages")+", ".join(choice.observed_languages))

    def load_loc_files(self):
        row=self.selected_row()
        if not self.loc_load.isEnabled() or row is None:return
        self.invalidate_loc()
        self.timer.stop()
        self.pending_search=False
        self.loc_request_epoch=self.loc_epoch
        self.submit(ReadCommand(ReadOperation.LOC_FILES,source_id=row.ref.source_id,source_types=(row.ref.source_type,)))

    def run_loc_diagnosis(self):
        row=self.selected_row()
        choice=self.loc_files.currentData()
        if not self.loc_run.isEnabled() or row is None or choice is None:return
        self.invalidate_loc_result()
        self.timer.stop()
        self.pending_search=False
        self.loc_request_epoch=self.loc_epoch
        self.submit(ReadCommand(ReadOperation.LOC_DIAGNOSE,source_id=row.ref.source_id,source_types=(row.ref.source_type,),
            loc_file=choice.file_ref,expected_index_revision=self.loc_list.index_revision,
            loc_source_language=self.loc_source.text().strip(),loc_target_language=self.loc_target.text().strip()))

    def complete_loc(self,command,result):
        row=self.selected_row()
        if (self.loc_request_epoch!=self.loc_epoch or row is None or row.ref.source_id!=command.source_id
            or row.ref.source_type not in self.selected_types or not (self.route=="data" or self.route in ROUTES)):
            return
        data=result.data
        if isinstance(data,LocalizationFileList) and command.operation is ReadOperation.LOC_FILES and data.source_id==command.source_id:
            self.loc_list=data
            self.loc_files.blockSignals(True)
            self.loc_files.clear()
            for choice in data.items:self.loc_files.addItem(choice.file_ref.path+" | "+choice.status.value,choice)
            self.loc_files.blockSignals(False)
            self.loc_reload_required=False
            self.render_loc_summary()
            self.loc_choice_changed()
        elif (isinstance(data,LocalizationIntegrity) and command.operation is ReadOperation.LOC_DIAGNOSE
            and data.file_ref==command.loc_file and self.loc_list is not None
            and data.source_language==command.loc_source_language.casefold() and data.target_language==command.loc_target_language.casefold()):
            if data.status=="STALE" or data.index_revision!=self.loc_list.index_revision:
                self.invalidate_loc()
                self.loc_reload_required=True
                self.render_loc_summary()
                return
            self.loc_report=data
            self.loc_message_key=None
            self.render_loc_result()
        else:
            self.loc_report=None
            self.loc_message_key=result.errors[0].message_key if result.errors else result.status.value
            self.render_loc_result()

    def submit(self,command):
        if command.operation in ASIDE and self.bridge.accepting_aside:
            self.bridge.submit_aside(command)          # answered by completed_aside; the reading goes on
            self.update_buttons()
            return True
        if not self.bridge.accepting:
            self.task_status.setText(self.shell.ui("status.worker_unavailable_or_busy"))
            return False
        self.command=command
        try:
            self.bridge.submit(command)
        except ValueError:
            self.command=None
            self.task_status.setText(self.shell.ui("status.task_request_rejected"))
            self.update_buttons()
            return False
        if command.operation in CHANGES:
            self.invalidate_loc()
            self.search_changed()
        self.update_buttons()
        return True

    def cancel_task(self):
        self.read_queue=[]
        if self.bridge.active is not None and self.bridge.cancel(self.bridge.active.operation_id):
            self.pending_search=False
            self.timer.stop()
            self.task_status.setText(self.shell.ui("status.cancel_requested_waiting_for_safe_boundary"))

    def task_event(self,event):
        self.last_state=event.task.state.value
        from dd_viewer.frontend.app.diagnostics_panel import STATE_LABELS
        self.task_status.setText(self._state_text())

    def composition_changed(self,active):
        self.search_changed()

    def search_changed(self,*_):
        row=self.selected_row()
        if row is None or row.ref.source_type not in self.selected_types:self.invalidate_loc()
        self.invalidate_detail()
        self.query_epoch+=1
        self._restore=None
        self.timer.stop()
        self.pending_search=False
        self.cursor=None
        self.current_page=None
        self.results.clear()
        self.menu_results.clear()
        self.results.hide()
        self.menu_results.hide()
        self.hit_buttons.hide()
        self.hit_items=[]
        self.detail.clear()
        text=self.shell.search.typed_text().strip()
        if text!=self.entered:
            self.entered=""
        self.search_box.setVisible(bool(self.entered))
        if self.bridge.busy and self.command and self.command.operation in (ReadOperation.SEARCH,ReadOperation.DETAIL):
            self.bridge.cancel()
        if text:
            auto=self.shell.applied_settings is None or self.shell.applied_settings.search_mode=="auto"
            self.search_status.present(Presentation(DataState.INITIAL,permission=PermissionDisplay.READ_ONLY),self.t,
                detail=self.shell.ui("label.search_pending") if auto else self.shell.ui("label.press_enter_to_search"),brief=True)
            if auto:
                self.timer.start()
        self.update_buttons()
        self.suggestionsChanged.emit()

    def enter_search(self):
        """Full results on the page. Typing alone only fills the list under the search box."""
        text=self.shell.search.text().strip()
        if text and not self.shell.search.composing:
            self.timer.stop()
            self.entered=text
            self.search_box.show()
            if hasattr(self.shell,"main_scroll"):
                self.shell.main_scroll.verticalScrollBar().setValue(0)   # results are at the top
            self.searchEntered.emit()
            self.run_search()

    def searching(self):
        """True until the current text has its answer."""
        return self.timer.isActive() or self.pending_search or (self.command is not None
            and self.command.operation is ReadOperation.SEARCH and self.submitted_epoch==self.query_epoch)

    def remember(self,text):
        if self.shell.settings_service is not None and text:
            result=self.shell.settings_service.remember_search(text)
            if result.status is not ResultStatus.OK:
                self.task_status.setText(self.shell.ui(result.errors[0].message_key))

    def run_search(self,cursor=None):
        text=self.shell.search.typed_text().strip()
        if not text:
            return
        if self.bridge.busy:
            if self.command is None or self.command.operation is not ReadOperation.SEARCH or self.submitted_epoch!=self.query_epoch:
                self.pending_search=True
            return
        self.invalidate_detail()
        self.pending_search=False
        self.submitted_epoch=self.query_epoch
        self.cursor=None
        self.search_status.present(Presentation(DataState.LOADING,permission=PermissionDisplay.READ_ONLY),self.t,
            detail=self.shell.ui("alpha.topbar.op.search"),brief=True)
        language=self.shell.applied_settings.game_language if self.shell.applied_settings else self.shell.language
        self.submit(ReadCommand(ReadOperation.SEARCH,query=Query("GLOBAL",language,text=text,
            filters={"field":self.field.currentData(),"match_mode":self.match.currentData()},
            page_request=PageRequest(50,cursor)),source_types=self.selected_types))

    def next_page(self):
        if self.cursor is not None and not self.bridge.busy:
            self.run_search(self.cursor)

    def menu_hits(self,text):
        """(route, label) of the menus whose name contains the text; not a second record search engine."""
        needle,found=text.strip().casefold(),[]
        if not needle:
            return found
        keys=["home","settings"]
        for group in self.shell.state.service.groups():
            keys.append(group.group_id)
            keys.extend(r.route_id for r in group.routes)
        keys.extend(self.shell.state.service.moved_routes())
        for key in keys:
            route=self.shell.state.service.route(key)
            label=self.shell.route_label(route) if route else ""
            if route and (needle in label.casefold() or needle in route.label(self.shell.language).casefold()):
                if route.support is not RouteSupport.READY:
                    label+=" — "+self.shell.reason(route.support)
                found.append((key,label))
        return found

    def menu_matches(self):
        self.menu_results.clear()
        for key,label in self.menu_hits(self.shell.search.text()):
            item=QListWidgetItem(self.shell.ui("label.menu")+label)
            item.setData(Qt.ItemDataRole.UserRole,key)
            self.menu_results.addItem(item)
        self.menu_results.setVisible(self.menu_results.count()>0)

    def completed(self,event,result):
        command=self.command
        self.command=None
        if command is None:
            self.update_buttons()
            if self.pending_search:
                self.pending_search=False
                QTimer.singleShot(0,self.run_search)
            if self.starting:
                self.read_when_free()
            return
        data=result.data
        if isinstance(data,SourceUpdate):
            self.all_rows=data.rows
            self.rows=tuple(row for row in data.rows if row.in_use)
            self.rows_observed=True
            if command.operation is not ReadOperation.REFRESH or data.suggested:
                self.suggested=dict(data.suggested)
            if data.defaults is not None:
                self.defaults=data.defaults
                self.render_kind_hint()
            self.render_sources()
            self._status_keys=(data.message_key,"state.taskstate."+event.task.state.value.lower())
            self.task_status.setText(self._listed_text())
            blocked=[w.safe_context for w in result.warnings if w.message_key in ("source.file_blocked","source.file_partial")]
            self.task_status.setToolTip("\n".join(f"{b.get('path')}: {b.get('reason')}" for b in blocked))
            if blocked:
                # Name the files that kept this source from appearing (hover shows all with reasons).
                self.task_status.setText(self.task_status.text()+" · "+self.shell.ui("alpha.source.blocked_files").format(count=len(blocked))+blocked[0].get("path",""))
            if command.operation in CHANGES:
                self.shell.sources_changed()
            if command.operation in (ReadOperation.REGISTER,ReadOperation.RELOCATE):
                self.registered(command,data)
            if command.operation is ReadOperation.DEFAULTS:
                self.fill_path()
                self.defaults_done(command,data)
            if command.operation is ReadOperation.LIST and self.starting:
                self.look_defaults=True
                self.read_when_free()
            if command.operation is ReadOperation.USE_GAME:      # a second game is read when it is shown first
                self.read_queue=[row.ref for row in self.rows if row.ref.source_type is SourceType.BASE_GAME and row.scan_state=="NOT_SCANNED"]
            if data.refresh_ref is not None and command.operation in (ReadOperation.REGISTER,ReadOperation.RELOCATE):
                self.read_queue=list(data.pending)
                self.submit_refresh(data.refresh_ref)
                self.render_outcome()
                return
        elif command.operation in (ReadOperation.LOC_FILES,ReadOperation.LOC_DIAGNOSE):
            self.complete_loc(command,result)
        elif command.operation is ReadOperation.DETAIL:
            if self.detail_request_epoch==self.detail_epoch:
                if isinstance(data,ViewerDetail) and data.record.ref==command.record_ref and result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                    self.viewer_preview.present(result)
                elif result.status is ResultStatus.ERROR:
                    self.viewer_preview.fail(result.errors[0].message_key,result=result)
                elif result.status is ResultStatus.CANCELLED:
                    self.viewer_preview.fail('viewer.cancelled',result=result)
        elif isinstance(data,CandidateView) and self.relocating is not None:
            row,folder=self.relocating
            self.relocating=None
            if folder==command.path:
                if data.status in (SourceStatus.CANDIDATE,SourceStatus.EMPTY):
                    QTimer.singleShot(0,lambda:self.finish_relocation(row,data))
                else:
                    self.candidate=data
                    self.render_candidate()
                    self.candidate=None
        elif isinstance(data,CandidateView):
            self.show_candidate(command,data)
        if command.operation is ReadOperation.SEARCH and self.submitted_epoch==self.query_epoch:
            if result.status in (ResultStatus.OK,ResultStatus.PARTIAL):
                self.current_page=data
                self.cursor=data.next_cursor
                self.hit_items=self.distinct_hits(data.items)
                rows=[(self.hit_label(hit),hit) for hit in self.hit_items]
                self.results.replace_rows(rows,identity=lambda hit:hit.record_ref,select_first=self._restore is None)
                self.results.setVisible(bool(rows))
                self.hit_buttons.setVisible(bool(rows))
                self.menu_matches()
                restore=self._restore
                self._restore=None
                restore_missing=False
                if restore is not None and restore[0]==self.query_epoch:
                    context=restore[1]
                    if context.selected is not None:
                        row=next((i for i,hit in enumerate(self.hit_items) if hit.record_ref==context.selected and not hit.stale),None)
                        if row is None:
                            self.results.setCurrentRow(-1)
                            restore_missing=True
                        else:
                            self.results.setCurrentRow(row)
                            self.results.verticalScrollBar().setValue(context.scroll)
                self.show_hit(self.results.currentRow())
                count,menus=len(self.hit_items),self.menu_results.count()
                key="found_more" if data.next_cursor is not None else "found" if count else "found_menus" if menus else "found_none"
                count=count or menus
                self.search_status.present(from_result(result,known_total=data.total,stale=any(hit.stale for hit in data.items)),self.t,
                    detail=self.shell.ui("alpha.topbar."+key).format(count=count)
                    + (" · "+self.shell.ui("label.previous_exact_reference_not_found_on_first_page") if restore_missing else ""),brief=True)
                self.update_source_note()
                if self.entered and command.query.page_request.cursor is None:
                    self.remember(command.query.text)     # not every half-typed word
            elif result.status is ResultStatus.ERROR:
                self._restore=None
                self.cursor=None
                self.current_page=None
                self.results.clear()
                self.hit_items=[]
                self.detail.clear()
                self.search_status.present(from_result(result),self.t,detail=result.errors[0].message_key)
            else:
                self._restore=None
                self.search_status.present(from_result(result),self.t,
                    detail=self.shell.ui("label.previous_page_may_remain_visible") if self.current_page is not None else "")
        elif result.status is ResultStatus.ERROR and result.errors:
            self.task_status.setText(self.shell.ui(result.errors[0].message_key))
            if command.operation in (ReadOperation.PREVIEW,ReadOperation.REGISTER,ReadOperation.RELOCATE):
                self.outcome=None
                self.preview_note.setText(self.shell.ui(result.errors[0].message_key))   # beside the button that was pressed
                self.relocating=None
        if command.operation in CHANGES:
            # A committed or failed refresh changes the coverage; discard old cursors/results.
            self.search_changed()
            self.read_when_free()
            self.render_candidate()
        self.update_buttons()
        if self.shell.preference_panel is not None:
            self.shell.preference_panel.render_favorites()
            self.shell.preference_panel.render_history()
        if self.shell.diagnostic_panel is not None:
            self.shell.diagnostic_panel.render()
            self.shell.update_diagnostics()
        if self.pending_search:
            self.pending_search=False
            self.run_search()
        self.suggestionsChanged.emit()

    def show_candidate(self,command,data):
        if self.registration.isVisible() and self.path.text()==command.path and SourceType(self.kind.currentData())==data.source_type:
            self.candidate=data
            self.render_candidate()
        else:
            self.invalidate_candidate()

    def completed_aside(self,command,result):
        """A folder was looked at or registered while another source is being read; new sources wait their turn."""
        data=result.data
        if isinstance(data,SourceUpdate):
            self.all_rows=data.rows
            self.rows=tuple(row for row in data.rows if row.in_use)
            self.suggested=dict(data.suggested)
            self.read_queue+=[ref for ref in (data.refresh_ref,*data.pending) if ref is not None]
            self.render_sources()
            self.shell.sources_changed()
            self.registered(command,data)
            self.read_next_source()          # when the reading ended in the meantime
        elif isinstance(data,CandidateView):
            self.show_candidate(command,data)
        elif result.status is ResultStatus.ERROR and result.errors:
            self.outcome=None
            self.preview_note.setText(self.shell.ui(result.errors[0].message_key))
        self.update_buttons()

    def registered(self,command,data):
        """Say what the registration did; the path field is ready for the next folder."""
        self.outcome_ids={ref.source_id for ref in (data.refresh_ref,*data.pending) if ref is not None}
        new=next((r for r in data.rows if r.ref.source_id in self.outcome_ids and not r.in_use and r.ref.source_type is SourceType.BASE_GAME),None)
        used=next((r for r in self.rows if r.ref.source_type is SourceType.BASE_GAME),None)
        extra=None
        if command.operation is ReadOperation.RELOCATE:
            key,count=("relocated_many" if data.added>1 else "relocated"),data.added
            extra=lambda:self.shell.ui(SP+key).format(count=count)
        elif new is not None and used is not None:
            name=self.row_name(used)
            extra=lambda:self.shell.ui(SP+"other_game_used").format(name=name)
        elif not data.added:
            extra=lambda:self.shell.ui(SP+"all_known")
        self.outcome=(data.added if command.operation is ReadOperation.REGISTER else 0,data.refused,extra)
        if command.operation is ReadOperation.REGISTER:
            self.path.clear()
            self.filled=""
            self.fill_path()
        self.render_outcome()

    # -- search results ------------------------------------------------
    @staticmethod
    def distinct_hits(items):
        """One row per thing: skill levels and the files of one dungeon share a screen."""
        found={}
        for hit in items:
            ref=hit.record_ref
            category=CATEGORY_BY_ENTITY.get(ref.entity_type)
            key=(ref.source_id,ref.data_id,category.category_id) if category else (ref.source_id,ref.data_id,ref.entity_type,hit.file_ref.path)
            found.setdefault(key,hit)
        # A drawing file (monster_art, skill_art, ...) is left out next to the thing it belongs to.
        things={(h.record_ref.source_id,h.record_ref.data_id) for h in found.values() if not h.record_ref.entity_type.endswith("_art")}
        return [h for h in found.values() if not h.record_ref.entity_type.endswith("_art")
            or (h.record_ref.source_id,h.record_ref.data_id) not in things]

    def hit_parts(self,hit):
        """(name, where it comes from)"""
        ref=hit.record_ref
        category=CATEGORY_BY_ENTITY.get(ref.entity_type)
        kind=(category.label(self.shell.language) if category else self.shell.ui("alpha.topbar.hero") if ref.entity_type=="hero_class"
            else self.shell.ui("alpha.topbar.hero_skill") if ref.entity_type=="combat_skill" else ref.entity_type)
        name=hit.display_name if hit.display_name==ref.data_id else f"{hit.display_name} ({ref.data_id})"
        return name,f"{kind} · {self.label_type(ref.source)}"+(" · STALE" if hit.stale else "")

    def hit_label(self,hit):
        return " · ".join(self.hit_parts(hit))

    def has_screen(self):
        row=self.results.currentRow()
        return (0<=row<len(self.hit_items) and self.hit_items[row].record_ref.entity_type in
            {"hero_class","combat_skill",*CATEGORY_BY_ENTITY})

    def open_selected_hit(self):
        """The screen made for this kind of data; the plain record view when there is none."""
        row=self.results.currentRow()
        if 0<=row<len(self.hit_items) and self.current_page is not None:
            opened=self.shell.open_search_hit(self.hit_items[row],self.current_page.index_revision)
            if opened is None or not opened.supported:
                self.open_selected_record()

    def open_hit_now(self,hit,index_revision):
        """The same for a result picked in the list under the search box."""
        opened=self.shell.open_search_hit(hit,index_revision)
        if opened is None or not opened.supported:
            self.request_detail(hit.record_ref,index_revision)

    # -- sources the search cannot see yet ----------------------------
    def unread_rows(self):
        return [row for row in self.rows if row.ref.source_type in self.selected_types and row.scan_state in ("NOT_SCANNED","CHANGED")]

    def source_message(self):
        """(what the search cannot see, name of the button that helps)"""
        ui,unread=self.shell.ui,self.unread_rows()
        text=action=""
        if self.read_queue:
            text=ui("alpha.topbar.reading").format(left=len(self.read_queue)+1)
        elif not self.rows:
            text,action=ui("alpha.topbar.no_source"),ui("alpha.topbar.add_source")
        elif not any(row.ref.source_type in self.selected_types for row in self.rows):
            text=ui("alpha.topbar.none_selected")
        elif unread:
            missing=sum(row.scan_state=="NOT_SCANNED" for row in unread)
            text=" ".join((*((ui("alpha.topbar.not_read").format(count=missing),) if missing else ()),
                *((ui(SP+"changed_sources").format(count=len(unread)-missing),) if len(unread)>missing else ())))
            action=ui("alpha.topbar.read_now")
        return text,action

    def update_source_note(self):
        if not hasattr(self,"source_note"):
            return
        text,action=self.source_message()
        self.source_note.setText(text)
        self.source_note.setVisible(bool(text))
        self.source_action.setText(action)
        self.source_action.setAccessibleName(action)
        self.source_action.setVisible(bool(action))
        self.suggestionsChanged.emit()

    def run_source_action(self):
        if not self.rows:
            self.shell.open_route("data.base")
        elif self.bridge.accepting:
            self.read_queue=[row.ref for row in self.unread_rows()]
            self.read_next_source()

    def read_next_source(self):
        """Read (never change) the queued sources one at a time."""
        if self.read_queue and self.bridge.accepting and not self.closing:
            self.submit_refresh(self.read_queue.pop(0))
            self.update_source_note()

    def show_hit(self,row):
        if 0<=row<len(self.hit_items):
            hit=self.hit_items[row]
            ref=hit.record_ref
            matches="\n".join(f"{m.field}: {m.text} [{m.span}]" for m in hit.matches)
            self.detail.setText(f"{hit.file_ref.path}\n{matches}")
            self.detail.setToolTip(f"{ref.data_id}\n{ref.record_id}\n{ref.source_id}")
            self.detail.show()
        else:
            self.detail.clear()
            self.detail.hide()
        self.update_record_favorite()
        if hasattr(self,'open_record'):
            self.open_record.setEnabled(self.bridge.accepting and self.record_target() is not None)
            self.open_hit.setEnabled(self.bridge.accepting and self.has_screen())

    def record_target(self):
        row=self.results.currentRow()
        if 0<=row<len(self.hit_items) and self.hit_items[row].record_ref is not None:
            return FavoriteTarget(FavoriteKind.RECORD,record_ref=self.hit_items[row].record_ref)
        return None

    def update_record_favorite(self):
        if not hasattr(self,"record_favorite"):
            return
        target=self.record_target()
        self.record_favorite.setEnabled(self.shell.favorites is not None and target is not None and not self.bridge.busy)
        self.record_favorite.setText(self.shell.ui("label.remove_record_favorite") if self.shell.is_favorite(target) else self.shell.ui("label.add_record_favorite"))

    def toggle_record_favorite(self):
        if not self.bridge.busy:
            self.shell.toggle_favorite(self.record_target())

    def invalidate_detail(self):
        self.detail_epoch+=1
        if hasattr(self,"viewer_preview"):
            self.viewer_preview.clear()

    def request_detail(self,ref,index_revision=None):
        if not self.bridge.accepting:
            self.task_status.setText(self.shell.ui("status.task_busy"))
            return False
        self.timer.stop()
        self.pending_search=False
        self.detail_epoch+=1
        self.detail_request_epoch=self.detail_epoch
        self.viewer_preview.loading(ref)
        accepted=self.submit(ReadCommand(ReadOperation.DETAIL,record_ref=ref,
            expected_index_revision=index_revision,source_types=self.selected_types))
        if not accepted:
            self.viewer_preview.fail("viewer.not_configured")
        return accepted

    def open_selected_record(self):
        target=self.record_target()
        if target is not None and self.current_page is not None:
            self.viewer_preview.clear()
            self.request_detail(target.record_ref,self.current_page.index_revision)

    def activate_hit(self,item):
        self.results.setCurrentItem(item)
        self.open_selected_hit()
