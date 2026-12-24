"""App-only preference snapshots, separate from game/index/workspace state."""
from dataclasses import dataclass
from enum import Enum
from dd_viewer.shared.models.languages import GAME_LANGUAGE_VALUES
from dd_viewer.shared.models.identity import RecordRef,SourceType,require_text,require_revision

SOURCE_TYPES=(SourceType.BASE_GAME,SourceType.LOCAL_MOD,SourceType.STEAM_MOD,SourceType.USER_CUSTOM)


class FavoriteKind(str,Enum):
    MENU_ROUTE="MENU_ROUTE"
    RECORD="RECORD"


@dataclass(frozen=True,slots=True)
class FavoriteTarget:
    kind: FavoriteKind
    route_id: str | None = None
    record_ref: RecordRef | None = None

    def __post_init__(self):
        if self.kind is FavoriteKind.MENU_ROUTE:
            require_text(self.route_id,"route_id")
            if self.record_ref is not None:
                raise ValueError("menu target cannot include record")
        elif self.kind is FavoriteKind.RECORD:
            if self.route_id is not None or not isinstance(self.record_ref,RecordRef) or self.record_ref.source not in SOURCE_TYPES:
                raise ValueError("exact original record target required")
        else:
            raise ValueError("invalid favorite kind")

    @property
    def key(self):
        if self.kind is FavoriteKind.MENU_ROUTE:
            return (self.kind,self.route_id)
        return (self.kind,self.record_ref.source_id,self.record_ref.record_id)


@dataclass(frozen=True,slots=True)
class FavoriteEntry:
    target: FavoriteTarget
    created_at: str

    def __post_init__(self):
        if not isinstance(self.target,FavoriteTarget):
            raise ValueError("typed favorite target required")
        require_text(self.created_at,"created_at")


@dataclass(frozen=True,slots=True)
class Pin:
    view: str
    record_ref: RecordRef

    def __post_init__(self):
        require_text(self.view,"view")
        if not isinstance(self.record_ref,RecordRef) or self.record_ref.source not in SOURCE_TYPES:
            raise ValueError("exact original record required")

    @property
    def key(self):
        return (self.view,self.record_ref.source_id,self.record_ref.record_id)


@dataclass(frozen=True,slots=True)
class FavoriteSnapshot:
    revision: int = 0
    entries: tuple[FavoriteEntry,...] = ()
    pins: tuple[Pin,...] = ()

    def __post_init__(self):
        require_revision(self.revision,"favorite revision")
        if not isinstance(self.entries,tuple) or any(not isinstance(e,FavoriteEntry) for e in self.entries):
            raise ValueError("typed favorite entries required")
        if not isinstance(self.pins,tuple) or any(not isinstance(p,Pin) for p in self.pins):
            raise ValueError("typed pins required")
        if len({e.target.key for e in self.entries})!=len(self.entries) or len({p.key for p in self.pins})!=len(self.pins):
            raise ValueError("duplicate preference identity")


UI_LANGUAGE_OPTIONS=(("koreana","한국어"),("english","English"),("ja","日本語"),("zh-CN","简体中文"),("zh-TW","繁體中文"),("fr","Français"),("de","Deutsch"),("es-ES","Español"),("it","Italiano"),("ru","Русский"),("pl","Polski"),("cs","Čeština"),("pt-BR","Português (Brasil)"),("ko-x-project","한국어 (프로젝트)"))
UI_LANGUAGE_VALUES=tuple(value for value,_ in UI_LANGUAGE_OPTIONS)

SETTINGS_SECTIONS=(
    ("CFG-01","일반","General"),("CFG-02","경로","Paths"),("CFG-03","언어","Language"),
    ("CFG-04","검색","Search"),("CFG-05","단축키","Shortcuts"),("CFG-06","Workspace","Workspace"),
    ("CFG-07","로그 및 정보","Logs and information"),("CFG-08","메인 페이지","Main page"),("CFG-09","AI 연동","AI integration"),
)
# Only currently wired controls. Not a representation of all approved CFG fields.
SETTINGS_FIELDS={
    "CFG-01":("theme",),
    "CFG-03":("ui_language","game_language"),
    "CFG-04":("search_mode","history_enabled"),
}


@dataclass(frozen=True,slots=True)
class SettingsSnapshot:
    revision: int = 0
    theme: str = "dark"
    ui_language: str = "english"
    game_language: str = "english"
    search_mode: str = "auto"
    history_enabled: bool = True

    def __post_init__(self):
        require_revision(self.revision,"settings revision")
        if self.theme not in ("dark","light","system") or self.ui_language not in UI_LANGUAGE_VALUES or self.game_language not in GAME_LANGUAGE_VALUES:
            raise ValueError("unsupported appearance or language")
        if self.search_mode not in ("auto","enter") or type(self.history_enabled) is not bool:
            raise ValueError("invalid search preference")


@dataclass(frozen=True,slots=True)
class SettingsPatch:
    expected_revision: int
    changes: tuple[tuple[str,object],...]

    def __post_init__(self):
        require_revision(self.expected_revision,"settings revision")
        if not isinstance(self.changes,tuple) or any(not isinstance(p,tuple) or len(p)!=2 or type(p[0]) is not str or type(p[1]) not in (str,bool) for p in self.changes):
            raise ValueError("typed immutable patch required")
        if len({k for k,_ in self.changes})!=len(self.changes):
            raise ValueError("duplicate setting")
