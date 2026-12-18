"""Static A06 Hero Viewer snapshot. No runtime or battle state."""
from dataclasses import dataclass
from dd_viewer.shared.models.viewer import ViewerDetail,RawPreview
from dd_viewer.shared.models.hero_projection import HeroFileProjection
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.hero_images import HeroImages
from dd_viewer.shared.models.hero_skill import StaticSkill
from dd_viewer.shared.models.hero_build import BuildSnapshot
from dd_viewer.shared.models.hero_mechanics import MechanicReport

@dataclass(frozen=True,slots=True)
class StaticHeroViewer:
    detail: ViewerDetail
    projection: HeroFileProjection|None
    art_status: str
    art_raw: RawPreview|None
    context_files: tuple[FileRef,...]
    inventory_complete: bool
    images: HeroImages|None=None
    runtime_status: str="BLOCKED_A03"
    range_status: str="RAW_ONLY_UNVERIFIED"
    skills: tuple[StaticSkill,...]=()
    build_snapshot: BuildSnapshot|None=None
    mechanics: MechanicReport|None=None
