"""Source-bound static hero image projection, no runtime playback claim."""
from dataclasses import dataclass,field
from dd_viewer.shared.models.file_ref import FileRef

# Provisional local preview bounds; not product performance acceptance.
MAX_IMAGE_BYTES=4*1024*1024
MAX_PAGE_BYTES=16*1024*1024
# A list page holds up to 96 heroes with a guild background of about 0.3 MB each.
MAX_LIST_BYTES=48*1024*1024
# Real prop sheets reach 3777x1710 (com_standingstone).
MAX_DIMENSION=4096
MAX_PIXELS=8*1024*1024


def observed_roster_default(hero_id,palettes,complete):
    """Shared provisional Viewer/Skin default; never engine default."""
    values=sorted(set(palettes))
    return hero_id+"_"+values[0] if complete and values else None

@dataclass(frozen=True,slots=True)
class HeroImage:
    role: str
    status: str
    ref: FileRef|None=None
    dimensions: tuple[int,int]|None=None
    png: bytes|None=field(default=None,repr=False)
    reason: str=""
    palette: str|None=None

@dataclass(frozen=True,slots=True)
class HeroImages:
    standing: HeroImage
    guild_header: HeroImage
    roster: tuple[HeroImage,...]=()
    roster_complete: bool=False
    render_status: str="BLOCKED_A03"
    default_skin_id: str|None=None
    default_reason: str="UNKNOWN"
