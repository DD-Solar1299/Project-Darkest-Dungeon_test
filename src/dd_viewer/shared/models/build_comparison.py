"""Immutable A06 comparison of authored/selected/direct evidence, not combat results."""
from dataclasses import dataclass
from dd_viewer.shared.models.hero_build import BuildSelection,BuildSnapshot
from dd_viewer.shared.models.identity import RecordRef,require_revision

@dataclass(frozen=True,slots=True)
class BuildComparisonRequest:
    left: BuildSelection|None
    right: BuildSelection|None

    def __post_init__(self):
        if self.left is None and self.right is None:raise ValueError("select at least one user configuration")
        if any(x is not None and not isinstance(x,BuildSelection) for x in (self.left,self.right)):
            raise ValueError("typed build selections required")

@dataclass(frozen=True,slots=True)
class BuildDifference:
    category: str
    label: str
    left: str
    right: str
    status: str

@dataclass(frozen=True,slots=True)
class BuildComparison:
    hero_ref: RecordRef
    index_revision: int
    request: BuildComparisonRequest
    left: BuildSnapshot
    right: BuildSnapshot
    rows: tuple[BuildDifference,...]
    execution_allowed: bool=False
