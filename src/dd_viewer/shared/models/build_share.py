"""Hero build share file ``.ddbuild.json`` (HB-U03): the choices of one build, without anything local.

The app's own references (record and source numbers) mean nothing on another computer, so the file
names each part by kind, game ID, level and the source it came from. It holds no paths, no computed
values and no game text.
"""
from dataclasses import dataclass
import json
from dd_viewer.shared.models.build_library import BuildDraft, label
from dd_viewer.shared.models.hero_build import StatOverride
from dd_viewer.shared.models.identity import RecordRef
from dd_viewer.shared.models.preferences import SOURCE_TYPES

SUFFIX = ".ddbuild.json"
FORMAT = "ddbuild"
SCHEMA = 1
MAX_BYTES = 256 * 1024
MATCH_SCOPE = "build_share.match"
SLOTS = {"weapon": ("weapon",), "armour": ("armour",), "skill": ("combat_skill", "combat_move_skill", "riposte_skill"),
    "extra_skill": ("combat_skill", "combat_move_skill", "riposte_skill"),
    "modifier": ("trinket", "quirk", "disease", "effect", "buff"), "mode": ("hero_mode",)}
MANY = {"extra_skill": 127, "modifier": 128}
_SOURCES = {s.value: s for s in SOURCE_TYPES}


class ShareError(ValueError):
    """``reason``: not_a_build | newer | broken."""
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class SharedPart:
    slot: str                       # "hero" or a key of SLOTS
    kind: str
    data_id: str
    source: str                     # base_game, local_mod, ...
    mod_id: str | None = None
    level: int | None = None        # skill level, or the number of a weapon or armour

    def __post_init__(self):
        if self.kind not in (("hero_class",) if self.slot == "hero" else SLOTS.get(self.slot, ())) or self.source not in _SOURCES:
            raise ValueError("known part required")
        label(self.data_id, 256)
        if self.mod_id is not None:
            label(self.mod_id, 256)
        if self.level is not None and (type(self.level) is not int or not 0 <= self.level <= 999):
            raise ValueError("bounded level required")


@dataclass(frozen=True, slots=True)
class SharedBuild:
    name: str
    hero: SharedPart
    parts: tuple[SharedPart, ...] = ()
    resolve_level: int | None = None
    direct_mode: bool = False
    overrides: tuple[StatOverride, ...] = ()

    def __post_init__(self):
        label(self.name, 120)
        if self.hero.slot != "hero" or any(p.slot == "hero" for p in self.parts):
            raise ValueError("one hero required")
        for slot in SLOTS:
            if sum(p.slot == slot for p in self.parts) > MANY.get(slot, 1):
                raise ValueError("too many parts")
        if self.resolve_level is not None and (type(self.resolve_level) is not int or not 0 <= self.resolve_level <= 999999):
            raise ValueError("bounded resolve level required")
        if type(self.direct_mode) is not bool or (self.overrides and not self.direct_mode) \
                or len({o.name for o in self.overrides}) != len(self.overrides):
            raise ValueError("separate direct inputs required")


@dataclass(frozen=True, slots=True)
class MissingPart:
    part: SharedPart
    reason: str                     # "missing" | "several"


@dataclass(frozen=True, slots=True)
class SharedBuildMatch:
    """``draft`` is None when the hero itself was not found. ``elsewhere``: found, but in another source."""
    build: SharedBuild
    draft: BuildDraft | None
    missing: tuple[MissingPart, ...] = ()
    elsewhere: tuple[SharedPart, ...] = ()


def _part(slot, ref: RecordRef, level=None):
    return SharedPart(slot, ref.entity_type, ref.data_id, ref.source.value, ref.source_mod_id, level)


def share(snapshot, name):
    """The build now shown in Hero Build as a portable value."""
    chosen = snapshot.selection
    levels = {o.ref: o.name_suffix for o in snapshot.equipment}
    levels.update((l.record_ref, l.level) for s in snapshot.skills for l in s.levels if l.record_ref is not None)
    found = [(slot, ref) for slot, ref in (("weapon", chosen.weapon), ("armour", chosen.armour), ("skill", chosen.skill),
        ("mode", chosen.mechanic_mode)) if ref is not None]
    found += [("extra_skill", r) for r in chosen.extra_skills] + [("modifier", r) for r in chosen.modifiers]
    return SharedBuild(name, _part("hero", snapshot.hero_ref), tuple(_part(slot, r, levels.get(r)) for slot, r in found),
        chosen.resolve_level, chosen.direct_mode, chosen.overrides)


def to_text(build):
    def plain(part):
        out = {"slot": part.slot, "type": part.kind, "id": part.data_id, "source": part.source}
        if part.mod_id is not None:
            out["mod"] = part.mod_id
        if part.level is not None:
            out["level"] = part.level
        return out
    return json.dumps({"format": FORMAT, "schema_version": SCHEMA, "name": build.name, "hero": plain(build.hero),
        "resolve_level": build.resolve_level, "direct_mode": build.direct_mode,
        "direct_values": {o.name: list(o.values) for o in build.overrides}, "parts": [plain(p) for p in build.parts]},
        ensure_ascii=False, indent=2) + "\n"


def from_text(text):
    """Raises ShareError. Unknown extra keys are ignored; anything that is not understood is refused."""
    try:
        data = json.loads(text)
    except (ValueError, RecursionError) as error:
        raise ShareError("not_a_build") from error
    if not isinstance(data, dict) or data.get("format") != FORMAT or type(data.get("schema_version")) is not int:
        raise ShareError("not_a_build")
    if data["schema_version"] != SCHEMA:
        raise ShareError("newer")
    try:
        def part(value):
            return SharedPart(value["slot"], value["type"], value["id"], value["source"], value.get("mod"), value.get("level"))
        return SharedBuild(data["name"], part(data["hero"]), tuple(part(p) for p in data["parts"]), data.get("resolve_level"),
            data.get("direct_mode", False), tuple(StatOverride(k, tuple(v)) for k, v in data.get("direct_values", {}).items()))
    except (KeyError, TypeError, ValueError, AttributeError) as error:
        raise ShareError("broken") from error
