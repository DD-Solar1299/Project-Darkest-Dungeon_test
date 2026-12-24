"""Internal app-local registration snapshot; never a public/MCP payload."""
from dataclasses import dataclass, field
from uuid import UUID
from dd_viewer.shared.models.identity import SourceType, require_uuid, require_revision
from dd_viewer.shared.models.source_scope import SourceScope

MAX_GAMES = 8


@dataclass(frozen=True, slots=True)
class RegistrationSnapshot:
    revision: int
    scopes: tuple[SourceScope, ...] = field(repr=False)
    retired_source_ids: tuple[UUID, ...] = ()
    schema_version: int = 1

    def __post_init__(self):
        require_revision(self.revision, "registration_revision")
        if type(self.schema_version) is not int or self.schema_version != 1:
            raise ValueError("unsupported registration schema")
        scopes = tuple(self.scopes)
        retired = tuple(self.retired_source_ids)
        if any(not isinstance(s, SourceScope) for s in scopes):
            raise TypeError("typed source scopes required")
        for sid in retired:
            require_uuid(sid, "retired_source_id")
        if len({s.ref.source_id for s in scopes}) != len(scopes) or len({s.ref.root_ref for s in scopes}) != len(scopes):
            raise ValueError("duplicate source or root identity")
        if len(set(retired)) != len(retired) or set(retired) & {s.ref.source_id for s in scopes}:
            raise ValueError("retired source cannot be active")
        # The first base game is the one in use (source_scope.used_scopes); the order is part of the snapshot.
        if sum(s.ref.source_type is SourceType.BASE_GAME for s in scopes) > MAX_GAMES:
            raise ValueError("too many base games")
        for i, a in enumerate(scopes):
            for b in scopes[i+1:]:
                if a.root_identity is not None and a.root_identity == b.root_identity:
                    raise ValueError("duplicate physical root candidate")
                if a.root == b.root or a.root.is_relative_to(b.root) or b.root.is_relative_to(a.root):
                    if not (a.may_hold(b) or b.may_hold(a)):
                        raise ValueError("overlapping registration")
        object.__setattr__(self, "scopes", scopes)
        object.__setattr__(self, "retired_source_ids", tuple(sorted(retired, key=str)))
