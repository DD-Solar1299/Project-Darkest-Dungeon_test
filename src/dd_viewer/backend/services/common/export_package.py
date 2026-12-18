"""I09 bounded internal package evidence and explicit test-only native format.

A05 observed project root and path/size rows, but field requirements, actual
delimiter/encoding rules and engine membership semantics remain UNKNOWN.
The tab-separated UTF-8 profile is a synthetic choice, NOT a DD1 specification.
No game-native metadata authority, package closure proof, or output approval.
"""
from dataclasses import dataclass, field
from hashlib import sha256
import json
from uuid import UUID
from xml.etree.ElementTree import ParseError

from dd_viewer.backend.parser.formats import parse_xml
from dd_viewer.shared.models.export import ExportDestinationCandidate, require_export_review
from dd_viewer.shared.models.export_publication import TemporaryOutputObservation, compare_inventory
from dd_viewer.shared.models.export_replacement import OutputFileStamp, ReplacementReview, _files, _manifest
from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import _digest

FIXTURE_PROFILE = "TAB_PATH_SIZE_UTF8_FIXTURE_V1"
_MAX_META = 1024 * 1024
_MAX_PAYLOAD = 64 * 1024 * 1024
_MAX_FILES = 1000
_RESERVED = {"project.xml", "modfiles.txt", "manifest.json", "build_log.txt"}


def _canonical(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii") + b"\n"


def _stamp(path, raw):
    return OutputFileStamp(path, Fingerprint(sha256(raw).hexdigest()), len(raw))


@dataclass(frozen=True, slots=True)
class FixturePackageCandidate:
    stage: TemporaryOutputObservation
    proposal: ReplacementReview
    required_paths: tuple[str, ...]
    profile: str
    metadata: tuple[tuple[str, bytes], ...] = field(repr=False)
    expected: tuple[OutputFileStamp, ...]
    manifest: bytes = field(repr=False)
    fingerprint: Fingerprint
    blockers: tuple[str, ...]

    @property
    def export_allowed(self):
        return False


@dataclass(frozen=True, slots=True)
class FixturePackageResult:
    package_id: UUID
    location: ExportDestinationCandidate
    candidate: FixturePackageCandidate

    @property
    def export_allowed(self):
        return False

    @property
    def output_status(self):
        return "NOT_RUN"

    @property
    def game_recognition(self):
        return "NOT_RUN"


def build_package_candidate(stage, proposal, required_paths, project_xml, profile):
    if not isinstance(stage, TemporaryOutputObservation) or not isinstance(proposal, ReplacementReview):
        raise TypeError("exact staged selection and proposal required")
    require_export_review(proposal.export_review)
    if (stage.proposal_fingerprint != proposal.fingerprint
            or stage.location.root_ref != proposal.prior.destination.root_ref):
        raise ValueError("package stage binding changed")
    observed = tuple(OutputFileStamp(f.path, f.fingerprint, f.byte_count)
                     for f in proposal.export_review.files)
    payload = _files(stage.files)
    if (not payload or len(payload) + 2 > _MAX_FILES
            or not compare_inventory(observed, payload).matches
            or any(f.fingerprint is None or f.byte_count is None for f in payload)):
        raise ValueError("exact selected payload required")
    if any(f.path.split("/")[0].casefold() in _RESERVED for f in payload):
        raise ValueError("payload overlaps reserved metadata or evidence")
    if (type(required_paths) is not tuple or not required_paths
            or any(not _relative_path(p) for p in required_paths)
            or len({p.casefold() for p in required_paths}) != len(required_paths)
            or not set(required_paths) <= {f.path for f in payload}):
        raise ValueError("explicit required payload missing or ambiguous")
    if profile != FIXTURE_PROFILE:
        raise ValueError("explicit synthetic metadata profile required")
    if type(project_xml) is not bytes or not 0 < len(project_xml) <= _MAX_META:
        raise ValueError("bounded supplied XML bytes required")
    try:
        parsed = parse_xml(project_xml.decode("utf-8", errors="strict"))
    except (ParseError, RecursionError) as exc:
        raise ValueError("invalid fixture project XML") from exc
    if parsed["tag"] != "project":
        raise ValueError("observed project root required")
    # Explicitly synthetic path + size encoding; never infer native schema.
    modfiles = "".join(f"{f.path}\t{f.byte_count}\n" for f in payload).encode("utf-8")
    if len(modfiles) > _MAX_META:
        raise ValueError("fixture modfiles size limit")
    metadata = (("project.xml", project_xml), ("modfiles.txt", modfiles))
    expected = _files(payload + tuple(_stamp(name, raw) for name, raw in metadata))
    if sum(f.byte_count for f in expected) > _MAX_PAYLOAD:
        raise ValueError("fixture package size limit")
    req = proposal.export_review.request
    blockers = tuple(dict.fromkeys((*proposal.blockers,
        "PACKAGE_SCOPE_CLOSURE_UNVERIFIED", "NATIVE_METADATA_SCHEMA_UNVERIFIED",
        "NATIVE_FILE_LIST_PROFILE_SYNTHETIC", "NATIVE_GAME_RECOGNITION_NOT_RUN",
        "I09_PUBLICATION_UNAVAILABLE")))
    manifest = _canonical({
        "schema_version": 1, "kind": "I09_FIXTURE_PACKAGE_MANIFEST",
        "workspace_id": str(req.committed_ref.workspace_id),
        "workspace_revision": req.committed_ref.revision,
        "snapshot_sha256": req.snapshot_fingerprint.digest,
        "index_revision": req.index_revision,
        "review_sha256": proposal.fingerprint.digest,
        "stage_sha256": stage.fingerprint.digest,
        "required_paths": sorted(required_paths),
        "payload": _manifest(payload),
        "metadata": _manifest(tuple(_stamp(name, raw) for name, raw in metadata)),
        "metadata_profile": profile, "blockers": blockers, "output_status": "NOT_RUN",
    })
    if len(manifest) > _MAX_META:
        raise ValueError("internal manifest size limit")
    fp = _digest(["I09_FIXTURE_PACKAGE_V1", sha256(manifest).hexdigest(),
                  stage.fingerprint.digest, proposal.fingerprint.digest])
    return FixturePackageCandidate(stage, proposal, tuple(sorted(required_paths)), profile,
                                   metadata, expected, manifest, fp, blockers)


def require_package_candidate(candidate):
    if not isinstance(candidate, FixturePackageCandidate):
        raise TypeError("typed fixture package required")
    if (len(candidate.metadata) != 2 or candidate.metadata[0][0] != "project.xml"
            or build_package_candidate(candidate.stage, candidate.proposal,
                candidate.required_paths, candidate.metadata[0][1], candidate.profile) != candidate):
        raise ValueError("package candidate changed")
