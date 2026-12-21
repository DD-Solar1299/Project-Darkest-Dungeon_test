"""SCN-RESUME read-only "continue playing" summary (CR-UX-SCN-001 SCN-RESUME-001~006).

Every value is either read from a named Save file or ``None`` ("확인 불가"); nothing is
estimated. ``SaveFileInfo`` records where and when each value came from.
"""
from dataclasses import dataclass, field

SAVE_FILES = ("persist.roster.json", "persist.estate.json", "persist.campaign_log.json")
MAX_NOTE = 4000
MAX_HERO_NOTE = 1000
MAX_HERO_NOTES = 200
MAX_FOLDER = 1024
DEFAULT_STRESS_THRESHOLD = 60


@dataclass(frozen=True, slots=True)
class SaveFileInfo:
    name: str
    state: str  # "read" | "missing" | "unreadable"
    modified: str | None = None  # ISO-8601 UTC of the file's last write
    reason: str | None = None


@dataclass(frozen=True, slots=True)
class ResumeQuirk:
    quirk_id: str
    locked: bool | None


@dataclass(frozen=True, slots=True)
class ResumeHero:
    roster_id: int
    name: str | None
    hero_class: str | None      # known class id when its hash matched exactly, else None
    class_hash: int | None
    status: str | None          # available | squad | staffed | dead | underway
    hp: float | None
    stress: float | None
    resolve_xp: int | None
    quirks: tuple[ResumeQuirk, ...] | None
    in_last_party: bool = False


@dataclass(frozen=True, slots=True)
class ResumeMission:
    dungeon: str | None
    dungeon_hash: int | None
    difficulty: int | None
    length: int | None
    success: bool | None
    heroes: tuple[tuple[str, bool], ...]  # (name, died)


@dataclass(frozen=True, slots=True)
class ResumeSummary:
    files: tuple[SaveFileInfo, ...]
    heroes: tuple[ResumeHero, ...] | None
    resources: tuple[tuple[str, int], ...] | None
    weeks: int | None
    last_mission: ResumeMission | None

    def file(self, name):
        return next((f for f in self.files if f.name == name), None)


@dataclass(frozen=True, slots=True)
class ResumeNotes:
    """User-owned notes kept in app data. Never written into the Save."""
    save_folder: str | None = None
    stress_threshold: int = DEFAULT_STRESS_THRESHOLD
    note: str = ""
    hero_notes: tuple[tuple[int, str], ...] = field(default_factory=tuple)

    def __post_init__(self):
        if self.save_folder is not None and (not isinstance(self.save_folder, str) or not self.save_folder
                                             or len(self.save_folder) > MAX_FOLDER):
            raise ValueError("save_folder")
        if type(self.stress_threshold) is not int or not 0 <= self.stress_threshold <= 200:
            raise ValueError("stress_threshold")
        if not isinstance(self.note, str) or len(self.note) > MAX_NOTE:
            raise ValueError("note")
        notes = self.hero_notes
        if (not isinstance(notes, tuple) or len(notes) > MAX_HERO_NOTES
                or len({k for k, _ in notes}) != len(notes)
                or not all(type(k) is int and isinstance(v, str) and v and len(v) <= MAX_HERO_NOTE for k, v in notes)):
            raise ValueError("hero_notes")

    def hero_note(self, roster_id):
        return next((v for k, v in self.hero_notes if k == roster_id), "")

    def with_hero_note(self, roster_id, text):
        rest = tuple((k, v) for k, v in self.hero_notes if k != roster_id)
        return rest + (((roster_id, text),) if text else ())

    def to_json(self):
        return {"schema_version": 1, "save_folder": self.save_folder, "stress_threshold": self.stress_threshold,
                "note": self.note, "hero_notes": [[k, v] for k, v in self.hero_notes]}

    @classmethod
    def from_json(cls, data):
        if not isinstance(data, dict) or data.get("schema_version") != 1:
            raise ValueError("schema_version")
        return cls(data["save_folder"], data["stress_threshold"], data["note"],
                   tuple((k, v) for k, v in data["hero_notes"]))
