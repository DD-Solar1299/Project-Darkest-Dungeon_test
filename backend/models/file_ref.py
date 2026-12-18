"""Read-only file reference. Never invent paths that do not exist."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from .data_record import SourceType


class FileType(str, Enum):
    INFO_DARKEST = "info_darkest"
    ART_DARKEST = "art_darkest"
    SKEL = "skel"
    ATLAS = "atlas"
    TEXTURE_PNG = "texture_png"
    PORTRAIT = "portrait"
    ABILITY_ICON = "ability_icon"
    FX_SKEL = "fx_skel"
    FX_ATLAS = "fx_atlas"
    FX_TEXTURE = "fx_texture"
    OTHER = "other"


@dataclass
class FileRef:
    path: str  # relative to source root when possible
    absolute_path: str | None = None
    file_type: FileType = FileType.OTHER
    source: SourceType = SourceType.BASE_GAME
    exists: bool = False
