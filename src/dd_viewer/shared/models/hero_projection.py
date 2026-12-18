"""Unpublished, explicit file-pair projection. No invented game hero ID."""
from dataclasses import dataclass
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.parsed import Node, Field


@dataclass(frozen=True, slots=True)
class HeroFieldObservation:
    """All occurrences with raw token spans; no rank mapping or stat arithmetic."""
    name: str
    fields: tuple[Field, ...]
    status: str


@dataclass(frozen=True, slots=True)
class HeroComponent:
    kind: str
    data_id: str
    info_nodes: tuple[Node, ...]
    art_nodes: tuple[Node, ...]
    status: str
    info_values: tuple[HeroFieldObservation, ...] = ()


@dataclass(frozen=True, slots=True)
class HeroFileProjection:
    info_ref: FileRef
    art_ref: FileRef | None
    components: tuple[HeroComponent, ...]
    info_nodes: tuple[Node, ...]
    art_nodes: tuple[Node, ...]
    complete: bool
    diagnostics: tuple[str, ...]
    resistances: tuple[HeroFieldObservation, ...] = ()
