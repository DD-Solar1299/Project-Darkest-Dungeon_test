"""HS-19-11: compare supplied prior-pack inventory with copy requests.

No scan, native manifest trust, materialization proof, deletion, replacement
or Export authority. Missing inventory is not an empty prior pack.
"""
from dataclasses import dataclass
from uuid import UUID
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.identity import Fingerprint, require_uuid
from dd_viewer.shared.models.workspace import WorkspaceOrigin, _digest
from dd_viewer.shared.models.skin_pack_staging import StagingReview, review_staging


def _path_conflicts(paths):
    files = {}
    dirs = {}
    conflicts = set()
    for path in paths:
        folded = path.casefold()
        if folded in files and files[folded] != path:
            conflicts.add(folded)
        files[folded] = path
        parts = path.split("/")
        for i in range(1, len(parts)):
            parent = "/".join(parts[:i])
            key = parent.casefold()
            if key in dirs and dirs[key] != parent:
                conflicts.add(key)
            dirs[key] = parent
    return tuple(sorted(conflicts | (files.keys() & dirs.keys())))


@dataclass(frozen=True, slots=True)
class PriorPackFile:
    path: str
    fingerprint: Fingerprint | None
    origin: WorkspaceOrigin | None = None

    def __post_init__(self):
        if not _relative_path(self.path):
            raise ValueError("canonical pack-relative path required")
        if self.fingerprint is not None and not isinstance(self.fingerprint, Fingerprint):
            raise TypeError("typed observed fingerprint required")
        if self.origin is not None and not isinstance(self.origin, WorkspaceOrigin):
            raise TypeError("typed origin evidence required")


@dataclass(frozen=True, slots=True)
class PriorPackInventory:
    """Supplied observations only; IDs do not attest to managed output."""
    observation_id: UUID
    workspace_id: UUID
    plan_id: UUID
    files: tuple[PriorPackFile, ...]

    def __post_init__(self):
        for name in ("observation_id", "workspace_id", "plan_id"):
            require_uuid(getattr(self, name), name)
        if type(self.files) is not tuple or any(not isinstance(f, PriorPackFile) for f in self.files):
            raise TypeError("immutable prior file observations required")
        paths = tuple(f.path for f in self.files)
        if len(set(paths)) != len(paths) or _path_conflicts(paths):
            raise ValueError("ambiguous prior pack paths")
        object.__setattr__(self, "files", tuple(sorted(self.files, key=lambda f: f.path)))

    @property
    def fingerprint(self):
        return _digest(["HS19_PRIOR_INVENTORY_V1", str(self.observation_id),
            str(self.workspace_id), str(self.plan_id),
            [[f.path, None if f.fingerprint is None else f.fingerprint.digest,
              None if f.origin is None else [f.origin.canonical(), f.origin.source_ref.status.value]]
             for f in self.files]])


@dataclass(frozen=True, slots=True)
class PackDifference:
    prior_path: str | None
    requested_path: str | None
    prior_fingerprint: Fingerprint | None
    requested_fingerprint: Fingerprint | None
    content_status: str
    origin_status: str


@dataclass(frozen=True, slots=True)
class PriorPackComparison:
    review: StagingReview
    prior_fingerprint: Fingerprint | None
    differences: tuple[PackDifference, ...]
    path_conflicts: tuple[str, ...]
    blockers: tuple[str, ...]
    status: str

    @property
    def replacement_allowed(self):
        return False

    @property
    def export_allowed(self):
        return False


def compare_prior_pack(review, prior, *, expected_prior_fingerprint,
                       current_workspace, current_index_revision):
    """Compare only the requested unchanged-copy subset.

    Unobserved paths are not confirmed absent; prior-only paths are never
    removal instructions. Supplied fingerprints are observations, not freshness
    or physical safety authority.
    """
    if not isinstance(review, StagingReview) or review_staging(
            review.preview, current_workspace, current_index_revision) != review:
        raise ValueError("stale or tampered staging review")
    blockers = list(review.blockers)
    blockers.extend(("PRIOR_PACK_AUTHORITY_UNVERIFIED", "PRIOR_PACK_COMPLETENESS_UNVERIFIED",
                     "FINAL_COPY_MEMBERSHIP_UNVERIFIED", "GENERATED_METADATA_NOT_COMPARED"))
    if prior is None:
        if expected_prior_fingerprint is not None:
            raise ValueError("prior inventory missing")
        blockers.append("PRIOR_PACK_INVENTORY_UNAVAILABLE")
        return PriorPackComparison(review, None, (), (), tuple(dict.fromkeys(blockers)), "UNAVAILABLE")
    if not isinstance(prior, PriorPackInventory) or not isinstance(expected_prior_fingerprint, Fingerprint):
        raise TypeError("exact prior inventory and selected fingerprint required")
    if prior.fingerprint != expected_prior_fingerprint:
        raise ValueError("prior inventory changed")
    config = review.preview.metadata.file_plan.preparation.config
    if (review.review_fingerprint is None or config is None
            or prior.workspace_id != config.workspace_id or prior.plan_id != config.plan_id):
        raise ValueError("unbound or unrelated prior pack observation")
    paths = tuple(r.path for r in review.expected_copies)
    if len(set(paths)) != len(paths) or _path_conflicts(paths):
        raise ValueError("ambiguous requested copy paths")
    before = {f.path.casefold(): f for f in prior.files}
    after = {f.path.casefold(): f for f in review.expected_copies}
    conflicts = _path_conflicts(tuple(f.path for f in prior.files) + paths)
    if conflicts:
        blockers.append("PRIOR_REQUEST_PATH_CONFLICT")
    rows = []
    for key in sorted(before.keys() | after.keys()):
        a, b = before.get(key), after.get(key)
        if a is None:
            status = "REQUEST_ONLY_NOT_OBSERVED"
        elif b is None:
            status = "PRIOR_ONLY_NOT_IN_REQUEST_SET"
        elif a.path != b.path:
            status = "CASE_PATH_DIFFERENCE"
        elif a.fingerprint is None:
            status = "CONTENT_UNKNOWN"
        else:
            status = "SAME_CONTENT" if a.fingerprint == b.fingerprint else "CONTENT_CHANGE_CANDIDATE"
        origin = ("NOT_COMPARABLE" if a is None or b is None else
                  "ORIGIN_UNKNOWN" if a.origin is None else
                  "SAME_ORIGIN" if a.origin == b.origin else "ORIGIN_CHANGE_CANDIDATE")
        rows.append(PackDifference(a.path if a else None, b.path if b else None,
            a.fingerprint if a else None, b.fingerprint if b else None, status, origin))
    return PriorPackComparison(review, prior.fingerprint, tuple(rows), conflicts,
        tuple(dict.fromkeys(blockers)), "PARTIAL_REQUEST_COMPARISON")
