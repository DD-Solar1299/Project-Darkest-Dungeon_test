"""What the main page says about the user's own mods: made by merging, made new, or an edited copy. Pure."""
from dataclasses import dataclass
from uuid import UUID

MERGED, CREATED, EDITED = "merged", "created", "edited"
WORK_KINDS = (MERGED, CREATED, EDITED)


@dataclass(frozen=True, slots=True)
class WorkItem:
    workspace_id: UUID
    title: str                       # "" when the mod has no name yet
    kind: str
    saved_at: str                    # ISO time, UTC
    exported_at: str | None = None   # the last successful export; None = still in progress

    def __post_init__(self):
        if self.kind not in WORK_KINDS:
            raise ValueError("work kind")

    @property
    def finished(self):
        """A mod counts as finished from its first successful export on, also when it is changed later."""
        return self.exported_at is not None

    @property
    def changed_after_export(self):
        return self.exported_at is not None and self.saved_at > self.exported_at


@dataclass(frozen=True, slots=True)
class WorkOverview:
    items: tuple[WorkItem, ...] = ()   # latest first
    unreadable: int = 0                # saved files that could not be read: never counted as zero work

    def counts(self, kind):
        """(finished, in progress) of one kind."""
        mine = [i for i in self.items if i.kind == kind]
        done = sum(i.finished for i in mine)
        return done, len(mine) - done
