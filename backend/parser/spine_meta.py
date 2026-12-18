"""STEP 2 / 5 — Spine .skel meta inspection only (not full runtime pose).

[REF] DDTools spine21.py — structural inspect for 2.1.25 / 2.1.27.
Extract: version, animation_names[], bone presence (names if needed).
Do not generate/patch/install any skeleton data.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class SpineMeta:
    path: str
    spine_version: str | None = None
    animation_names: list[str] = field(default_factory=list)
    bone_names: list[str] = field(default_factory=list)
    width: float | None = None
    height: float | None = None
    error: str | None = None


class SpineMetaParser:
    SUPPORTED = ("2.1.25", "2.1.27")

    def inspect(self, path: Path) -> SpineMeta:
        """
        [TODO] Port essential parts of spine21.inspect().
        Raise / return error for unsupported versions.
        """
        raise NotImplementedError("skel meta parser not yet implemented — port from DDTools spine21.py")
