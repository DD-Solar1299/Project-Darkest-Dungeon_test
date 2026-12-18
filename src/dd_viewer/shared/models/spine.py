"""Spine resource descriptors and bone overlay minimum fields."""

from __future__ import annotations

from dataclasses import dataclass, field

from dd_viewer.shared.models.file_ref import FileRef


@dataclass
class SpineResourceSet:
    """Returned by get_spine_resources. Paths only; no invented files."""

    skel: FileRef | None = None
    atlas: FileRef | None = None
    texture: FileRef | None = None
    fx_skel: FileRef | None = None
    fx_atlas: FileRef | None = None
    fx_texture: FileRef | None = None
    animation_names: list[str] = field(default_factory=list)
    spine_version: str | None = None  # expect "2.1.25" or "2.1.27"


@dataclass
class BoneInfo:
    """Minimum bone overlay fields (Notion 05.07 STEP 6)."""

    name: str
    wx: float
    wy: float
    length: float
    world_rotation: float
