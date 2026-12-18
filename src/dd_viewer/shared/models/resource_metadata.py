"""Static file observations only; no resource-set compatibility or playback claims."""
from dataclasses import dataclass, field
from enum import Enum
from collections.abc import Mapping
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.snapshot import freeze


class MetadataStatus(str, Enum):
    READY = "READY"
    UNSUPPORTED = "UNSUPPORTED"
    INVALID = "INVALID"
    UNKNOWN = "UNKNOWN"
    STALE = "STALE"


@dataclass(frozen=True, slots=True)
class ResourceFileObservation:
    ref: FileRef
    status: MetadataStatus
    metadata: Mapping = field(default_factory=dict)
    diagnostics: tuple[str, ...] = ()

    def __post_init__(self):
        self.ref.require_exact()
        if not isinstance(self.status, MetadataStatus) or not isinstance(self.metadata, Mapping):
            raise TypeError("typed resource metadata required")
        object.__setattr__(self, "metadata", freeze(self.metadata))
        object.__setattr__(self, "diagnostics", tuple(self.diagnostics))
