"""HS-19-09 staging review foundation; never an execution grant.

A16 may prepare a request, but A13/I08 own actual staging, and A14 owns
validation. Current preview artifacts and isolated Workspace are not a
materializable frozen plan. No filesystem, callbacks, or effect API here.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import Fingerprint, require_revision
from dd_viewer.shared.models.workspace import (
    WorkspaceDraft, WorkspaceFile, WorkspaceOrigin, validated_files, _digest,
)
from dd_viewer.shared.models.skin_pack_artifacts import (
    PackArtifactPreview, require_artifact_preview,
)


@dataclass(frozen=True, slots=True)
class ExpectedStagedCopy:
    path: str
    origin: WorkspaceOrigin
    fingerprint: Fingerprint


@dataclass(frozen=True, slots=True)
class StagingReview:
    preview: PackArtifactPreview
    current_workspace: WorkspaceDraft | None
    current_index_revision: int
    review_fingerprint: Fingerprint | None
    expected_copies: tuple[ExpectedStagedCopy, ...]
    blockers: tuple[str, ...]

    @property
    def staging_allowed(self):
        return False

    @property
    def commit_allowed(self):
        return False

    @property
    def export_allowed(self):
        return False

    @property
    def execution_status(self):
        return "NOT_RUN"


def review_staging(preview, current_workspace, current_index_revision):
    """Bind review to supplied current context; not a freshness authority."""
    require_artifact_preview(preview)
    require_revision(current_index_revision, "current_index_revision")
    if current_workspace is not None and not isinstance(current_workspace, WorkspaceDraft):
        raise TypeError("typed Workspace draft required")
    pack = preview.metadata.file_plan.preparation
    blockers = list(preview.blockers)
    bound = pack.workspace is not None and pack.workspace == current_workspace
    if not bound:
        blockers.append("STAGING_WORKSPACE_UNBOUND_OR_STALE")
    if current_index_revision != pack.draft.index_revision:
        blockers.append("STAGING_INDEX_STALE")
    expected = tuple(
        ExpectedStagedCopy(row.claim.observation.path, row.origin, row.expected_digest)
        for row in preview.metadata.file_plan.rows
        if row.decision == "COPY_UNCHANGED" and row.status == "COPY_REQUEST_REQUIRES_VALIDATION"
    )
    if not expected:
        blockers.append("STAGING_COPY_SET_EMPTY")
    if any(row.origin is None or row.fingerprint is None or row.path is None for row in expected):
        raise ValueError("exact copy review evidence required")
    # Do not infer approved paths for generated metadata, or use previews as bytes
    # to write. Format proposals are bound separately from preview hashes.
    fingerprint = None
    if (bound and current_index_revision == pack.draft.index_revision
            and preview.manifest_fingerprint is not None and preview.log_fingerprint is not None):
        formats = [
            [item.filename, item.supplied_format.ruleset_version,
             item.supplied_format.required_fields, item.supplied_format.evidence]
            for item in preview.metadata.requirements if item.supplied_format is not None
        ]
        fingerprint = _digest(["HS19_STAGING_REVIEW_V1", current_workspace.fingerprint.digest,
            current_index_revision, preview.manifest_fingerprint.digest,
            preview.log_fingerprint.digest, formats])
    blockers.extend(("STAGING_FROZEN_PLAN_UNAVAILABLE", "STAGING_INDEPENDENT_A14_REQUIRED",
                     "STAGING_EXPLICIT_APPROVAL_REQUIRED", "STAGING_NATIVE_METADATA_UNAVAILABLE",
                     "STAGING_A01_WRITE_GATE", "STAGING_A13_I08_EXECUTION_UNAVAILABLE"))
    return StagingReview(preview, current_workspace, current_index_revision,
                         fingerprint, expected, tuple(dict.fromkeys(blockers)))


@dataclass(frozen=True, slots=True)
class StagedCopyReview:
    missing: tuple[str, ...]
    unexpected: tuple[str, ...]
    mismatched: tuple[str, ...]
    blockers: tuple[str, ...]

    @property
    def execution_status(self):
        return "NOT_RUN"

    @property
    def commit_allowed(self):
        return False


def review_staged_copies(review, observed, *, current_workspace, current_index_revision):
    """Compare supplied memory copies only; never create an I08 receipt.

    Expected scope is unchanged copy requests, not the authoritative effective
    set or generated metadata. Duplicate/case-alias/overlapping files are errors.
    """
    if not isinstance(review, StagingReview) or review_staging(
            review.preview, review.current_workspace, review.current_index_revision) != review:
        raise ValueError("exact staging review required")
    current = review_staging(review.preview, current_workspace, current_index_revision)
    if current != review or review.review_fingerprint is None:
        raise ValueError("stale or unbound staging review")
    if type(observed) is not tuple or any(not isinstance(f, WorkspaceFile) for f in observed):
        raise TypeError("immutable supplied Workspace files required")
    # Reuse Workspace logical collision checks; no OS link or race proof.
    observed = validated_files(observed)
    blockers = list(review.blockers)
    try:
        validated_files(current_workspace.files + observed)
    except ValueError:
        blockers.append("STAGING_EXISTING_WORKSPACE_COLLISION")
    expected = {row.path: row for row in review.expected_copies}
    if len(expected) != len(review.expected_copies):
        blockers.append("STAGING_EXPECTED_PATH_COLLISION")
    actual = {f.path: f for f in observed}
    missing = tuple(sorted(expected.keys() - actual.keys()))
    unexpected = tuple(sorted(actual.keys() - expected.keys()))
    mismatched = tuple(sorted(path for path in expected.keys() & actual.keys()
        if actual[path].origin != expected[path].origin
        or actual[path].fingerprint != expected[path].fingerprint))
    if missing:
        blockers.append("STAGING_COPY_MISSING")
    if unexpected:
        blockers.append("STAGING_COPY_UNEXPECTED")
    if mismatched:
        blockers.append("STAGING_COPY_MISMATCH")
    blockers.append("STAGING_OBSERVATION_NOT_EXECUTION_RECEIPT")
    return StagedCopyReview(missing, unexpected, mismatched, tuple(dict.fromkeys(blockers)))
