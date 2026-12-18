"""Unpublished, explicit file-pair projection. No invented game hero ID."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import Node


@dataclass(frozen=True, slots=True)
class HeroComponent:
    kind: str
    data_id: str
    info_nodes: tuple[Node, ...]
    art_nodes: tuple[Node, ...]
    status: str


@dataclass(frozen=True, slots=True)
class HeroFileProjection:
    info_ref: FileRef
    art_ref: FileRef | None
    components: tuple[HeroComponent, ...]
    info_nodes: tuple[Node, ...]
    art_nodes: tuple[Node, ...]
    complete: bool
    diagnostics: tuple[str, ...]
