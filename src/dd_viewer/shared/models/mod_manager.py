"""Mod manager projections and the internal mod plan (REQ-MOD-001, SDD-V2-MM-001). Pure.

A plan is this program's own list (on/off and order, top wins). It never changes the game, its
Save or the official mod manager; the screen says so.
"""
from dataclasses import dataclass, field, replace
from uuid import UUID
from dd_viewer.shared.models.identity import SourceRef, SourceType

MOD_SOURCE_TYPES = (SourceType.LOCAL_MOD, SourceType.STEAM_MOD, SourceType.USER_CUSTOM)
MAX_PLACES = 200          # items kept per finding; ``count`` is always the full number
DEFAULT_PROFILE = "default"  # shown with a translated name
MAX_PROFILES = 20
MAX_ENTRIES = 1000
MAX_NAME = 60
MAX_LABEL = 256


@dataclass(frozen=True, slots=True)
class ModInfo:
    source_id: UUID
    source_type: SourceType
    folder: str
    title: str | None = None
    version: str | None = None
    language: str | None = None
    tags: tuple[str, ...] = ()
    published_id: str | None = None
    ready: bool = False                              # folder could be opened; otherwise only its name is known
    files: int = 0
    data_files: int = 0
    contents: tuple[tuple[str, int], ...] = ()       # (kind, files): hero, monster, dungeon, text, image
    game_name: str | None = None                     # Title with its original spaces, as the game writes it

    @property
    def name(self):
        return self.title or self.folder


@dataclass(frozen=True, slots=True)
class ModList:
    mods: tuple[ModInfo, ...]
    base_ready: bool                                 # an original game folder is registered and readable
    roots: tuple[str, ...] = field(default=(), repr=False)   # registered folders, never written to


@dataclass(frozen=True, slots=True)
class ModFinding:
    """One rule result for one mod (and the mods it meets), with every file or ID it covers."""
    rule_id: str
    mod_id: UUID                                     # the mod to look at; the winner for conflicts
    others: tuple[UUID, ...] = ()
    places: tuple[tuple[str, str], ...] = ()         # (file, detail)
    count: int = 0


@dataclass(frozen=True, slots=True)
class ModCheckReport:
    order: tuple[UUID, ...]                          # checked mods, top first
    names: tuple[tuple[UUID, str], ...]
    findings: tuple[ModFinding, ...]                 # most severe first
    counts: tuple[tuple[int, int], ...]              # severity -> findings
    skipped: tuple[UUID, ...]                        # on, but the folder could not be opened
    unreadable: tuple[tuple[UUID, int], ...]         # files that could not be read, per mod
    base_ready: bool

    def name_of(self, source_id):
        return dict(self.names).get(source_id, str(source_id)[:8])


@dataclass(frozen=True, slots=True)
class ModFolderView:
    """Mods found in one container folder (``mods`` or the Workshop folder ``262060``)."""
    path: str = field(repr=False)
    new: tuple[str, ...]                             # names that can be registered, or were just now
    known: int                                       # already registered
    rejected: tuple[str, ...]                        # not recognized as a mod or refused
    registered: bool = False


@dataclass(frozen=True, slots=True)
class ModDropView:
    """What became of one folder or file dropped on the main page."""
    added: tuple[tuple[SourceRef, str], ...] = ()    # registered just now, not read yet
    known: tuple[str, ...] = ()                      # registered before
    rejected: tuple[tuple[str, str], ...] = ()       # (name, reason key)


@dataclass(frozen=True, slots=True)
class PlanEntry:
    source_id: UUID
    label: str                                       # remembered name, shown when the mod is gone
    enabled: bool = True

    def __post_init__(self):
        if not isinstance(self.source_id, UUID) or self.source_id.int == 0:
            raise ValueError("source_id")
        if not isinstance(self.label, str) or not self.label.strip() or len(self.label) > MAX_LABEL:
            raise ValueError("label")
        if type(self.enabled) is not bool:
            raise ValueError("enabled")


@dataclass(frozen=True, slots=True)
class ModProfile:
    name: str
    entries: tuple[PlanEntry, ...] = ()              # top first; the top mod wins

    def __post_init__(self):
        if (not isinstance(self.name, str) or self.name != self.name.strip() or not self.name
                or len(self.name) > MAX_NAME or not self.name.isprintable()):
            raise ValueError("profile name")
        if (not isinstance(self.entries, tuple) or len(self.entries) > MAX_ENTRIES
                or not all(isinstance(e, PlanEntry) for e in self.entries)
                or len({e.source_id for e in self.entries}) != len(self.entries)):
            raise ValueError("profile entries")

    @property
    def enabled(self):
        return tuple(e.source_id for e in self.entries if e.enabled)

    def index(self, source_id):
        return next((i for i, e in enumerate(self.entries) if e.source_id == source_id), None)

    def moved(self, source_id, position):
        entry = self.entries[self.index(source_id)]
        rest = [e for e in self.entries if e.source_id != source_id]
        rest.insert(max(0, min(len(rest), position)), entry)
        return replace(self, entries=tuple(rest))

    def switched(self, ids, enabled):
        ids = set(ids)
        return replace(self, entries=tuple(replace(e, enabled=enabled) if e.source_id in ids else e for e in self.entries))

    def merged(self, mods):
        """Add registered mods this profile does not know yet: at the bottom, and on only while
        the profile is still empty. Known mods keep their place; labels follow the current names."""
        names = {m.source_id: m.name[:MAX_LABEL] for m in mods}
        kept = tuple(replace(e, label=names.get(e.source_id, e.label)) for e in self.entries)
        known = {e.source_id for e in kept}
        fresh = not self.entries
        added = tuple(PlanEntry(m.source_id, names[m.source_id], fresh) for m in mods if m.source_id not in known)
        return replace(self, entries=(kept + added)[:MAX_ENTRIES])


@dataclass(frozen=True, slots=True)
class ModPlans:
    profiles: tuple[ModProfile, ...] = (ModProfile(DEFAULT_PROFILE),)
    active: str = DEFAULT_PROFILE

    def __post_init__(self):
        if (not isinstance(self.profiles, tuple) or not 1 <= len(self.profiles) <= MAX_PROFILES
                or not all(isinstance(p, ModProfile) for p in self.profiles)
                or len({p.name.casefold() for p in self.profiles}) != len(self.profiles)):
            raise ValueError("profiles")
        if self.active not in {p.name for p in self.profiles}:
            raise ValueError("active profile")

    @property
    def current(self):
        return next(p for p in self.profiles if p.name == self.active)

    def to_json(self):
        return {"schema_version": 1, "active": self.active, "profiles": [
            {"name": p.name, "entries": [[str(e.source_id), e.label, e.enabled] for e in p.entries]} for p in self.profiles]}

    @classmethod
    def from_json(cls, data):
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("schema_version")
        return cls(tuple(ModProfile(p["name"], tuple(PlanEntry(UUID(i), label, on) for i, label, on in p["entries"]))
                         for p in data["profiles"]), data["active"])


@dataclass(frozen=True, slots=True)
class SaveModOrder:
    """Mod list read from a Save profile, matched to registered mods."""
    matched: tuple[UUID, ...]                        # top first
    missing: tuple[str, ...]                         # in the Save, not registered here


@dataclass(frozen=True, slots=True)
class OrderRow:
    """One mod the way a Save and launch_options.json name it."""
    name: str                                        # Workshop id or Title
    source: str                                      # "Steam" or "mod_local_source"
    label: str


@dataclass(frozen=True, slots=True)
class ModOrderExport:
    folder: str = field(repr=False)
    launch_file: str = field(repr=False)
    profile_file: str = field(repr=False)
    rows: tuple[OrderRow, ...]                       # top first
    skipped: tuple[tuple[str, str], ...]             # (label, reason)


@dataclass(frozen=True, slots=True)
class LogLine:
    rule_id: str | None                              # None: no rule for this message yet
    count: int
    samples: tuple[str, ...] = field(default=())


@dataclass(frozen=True, slots=True)
class ModLogReport:
    file_name: str
    problems: int                                    # warning and error lines
    linked: int
    lines: tuple[LogLine, ...]
