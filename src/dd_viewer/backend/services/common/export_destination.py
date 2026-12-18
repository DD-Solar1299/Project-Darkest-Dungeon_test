"""I09 private-directory publication experiment.

Reuses the existing logical approval, inventory and backup review contracts.
No external path, product authorization or native lock.
Two directory renames for replacement are not an atomic swap. An interrupted
attempt is blocked and its old output, backup, new candidate and phase records
are retained for inspection during the owning fixture's lifetime.
"""
from dataclasses import dataclass
from hashlib import sha256
import os
from uuid import UUID, uuid4

from dd_viewer.shared.models.export import ExportDestinationCandidate
from dd_viewer.shared.models.export_publication import compare_inventory
from dd_viewer.shared.models.export_replacement import (
    BackupObservation, OutputFileStamp, PriorOutputObservation,
    inspect_new_output_approval, inspect_replacement_approval, review_backup,
)
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.export_replacement import _manifest
from dd_viewer.backend.services.common.export_journal import ExportJournal, stamps
from dd_viewer.backend.services.common.export_package import (
    FixturePackageResult, require_package_candidate,
)


@dataclass(frozen=True, slots=True)
class FixturePublicationReceipt:
    operation_id: UUID
    output_id: UUID
    package_id: UUID
    package_fingerprint: Fingerprint
    prior_fingerprint: Fingerprint
    files: tuple[OutputFileStamp, ...]
    backup: BackupObservation | None
    displaced_folder: str | None

    @property
    def fixture_status(self):
        return "PUBLISHED_FIXTURE"

    @property
    def output_status(self):
        return "NOT_RUN"

    @property
    def export_allowed(self):
        return False

    @property
    def game_recognition(self):
        return "NOT_RUN"


class FixturePublication:
    """One cooperating in-process owner; no automatic recovery or cleanup."""

    def __init__(self, staging):
        self.s = staging
        self.pending = None
        self.phase = "IDLE"
        self.receipt = None
        self.used_packages = set()
        self.journal = ExportJournal(staging)
        self.receipts = {}

    def _target(self):
        return self.s._root / self.s.destination.folder

    def _exact_inventory(self, root, expected):
        if not compare_inventory(expected, self.s._inventory(root)).matches:
            raise ValueError("fixture output inventory changed")

    def prior_observation(self):
        if self.pending is not None:
            raise ValueError("publication recovery required")
        self.reload()
        if self.pending is not None:
            raise ValueError("publication recovery required")
        prior = self.s._prior
        if prior.state == "OBSERVED_ABSENT":
            self.s._absent(self._target())
        else:
            self._exact_inventory(self._target(), prior.files)
        return prior

    def status(self):
        return ("RECOVERY_REQUIRED", self.phase) if self.pending is not None else (
            ("PUBLISHED_FIXTURE", self.phase) if self.receipt else ("IDLE", self.phase))

    def _record(self, operation, phase, details):
        self.phase = phase
        self.journal.append(operation, phase, details)

    def _backup(self, d):
        if d["backup"] is None:
            return None
        location = ExportDestinationCandidate(self.s.destination.root_ref, 0, d["backup"])
        value = BackupObservation(UUID(d["backup"][7:]), location,
                                  Fingerprint(d["prior_sha256"]), stamps(d["prior_files"]))
        if value.fingerprint.digest != d.get("backup_sha256"):
            raise ValueError("backup journal binding changed")
        self._exact_inventory(self.s._root / d["backup"], value.files)
        return value

    def _receipt(self, row):
        d = row["details"]
        return FixturePublicationReceipt(UUID(row["operation_id"]), UUID(d["output_id"]),
            UUID(d["package_id"]), Fingerprint(d["package_sha256"]), Fingerprint(d["prior_sha256"]),
            stamps(d["expected_files"]), self._backup(d), d["displaced"])

    def _package_evidence(self, d):
        root = self.s._root / f"package-{d['package_id']}"
        self._exact_inventory(root, stamps(d["expected_files"]))
        name = f"manifest-{d['package_id']}.json"
        size = self.s._regular(self.s._root / name).st_size
        if size > 1024 * 1024:
            raise ValueError("manifest size limit")
        self.s._read_stamp(self.s._root, OutputFileStamp(name, Fingerprint(d["manifest_sha256"]), size))

    def reload(self):
        groups, _, _ = self.journal.scan()
        prior, receipts, used = self.s._initial_prior, {}, set()
        pending = None
        for group in groups:
            row = group[-1]
            d = row["details"]
            if (d["prior_sha256"] != prior.fingerprint.digest
                    or d["prior_observation_id"] != str(prior.observation_id)
                    or d["prior_state"] != prior.state
                    or stamps(d["prior_files"]) != prior.files
                    or d["prior_output_id"] != (str(prior.output_id) if prior.output_id else None)
                    or (prior.workspace_id is not None and str(prior.workspace_id) != d["workspace_id"])):
                raise ValueError("output registry lineage changed")
            package = UUID(d["package_id"])
            if package in used:
                raise ValueError("package journal replay")
            used.add(package)
            if row["phase"] == "CONFIRMED":
                self._package_evidence(d)
                receipt = self._receipt(row)
                if receipt.displaced_folder:
                    self._exact_inventory(self.s._root / receipt.displaced_folder, receipt.backup.files)
                self.s._absent(self.s._root / d["new"])
                receipts[receipt.operation_id] = receipt
                prior = PriorOutputObservation(UUID(d["next_observation_id"]), self.s.destination,
                    "OBSERVED_MANAGED", receipt.files, receipt.output_id, UUID(d["workspace_id"]))
            elif row["phase"] != "ABORTED":
                pending = row
            elif "backup_sha256" in d:
                self._backup(d)
        if pending is None:
            if prior.state == "OBSERVED_ABSENT":
                self.s._absent(self._target())
            else:
                self._exact_inventory(self._target(), prior.files)
        self.s._prior = prior
        self.receipts, self.used_packages = receipts, used
        self.receipt = next(reversed(receipts.values()), None)
        self.pending = UUID(pending["operation_id"]) if pending else None
        self.phase = groups[-1][-1]["phase"] if groups else "IDLE"
        return pending

    def _exists(self, path):
        self.s._guard()
        try:
            path.lstat()
        except FileNotFoundError:
            return False
        self.s._regular(path, directory=True)
        return True

    def _matches(self, path, expected):
        return self._exists(path) and compare_inventory(expected, self.s._inventory(path)).matches

    def inspect_recovery(self):
        row = self.reload()
        if row is None:
            return ("CONFIRMED" if self.receipt else "IDLE", None, None)
        d, phase = row["details"], row["phase"]
        self._package_evidence(d)
        target = self._target()
        new = self.s._root / d["new"]
        old, proposed = stamps(d["prior_files"]), stamps(d["expected_files"])
        replacing = d["prior_state"] == "OBSERVED_MANAGED"
        displaced = self.s._root / d["displaced"] if replacing else None
        backup_path = self.s._root / d["backup"] if replacing else None
        target_exists = self._exists(target)
        new_exists = self._exists(new)
        displaced_exists = self._exists(displaced) if replacing else False
        if new_exists:
            self._exact_inventory(new, proposed)
        backup_exists = self._exists(backup_path) if replacing else False
        if "backup_sha256" in d:
            self._backup(d)
        elif backup_exists:
            self._exact_inventory(backup_path, old)
        if displaced_exists:
            self._exact_inventory(displaced, old)
        old_at_target = self._matches(target, old) if replacing else not target_exists
        new_at_target = self._matches(target, proposed)
        action = "RECOVERY_REQUIRED"
        if (old_at_target and not displaced_exists and
                phase in ("PREPARING", "BACKUP_VERIFIED", "PREPARED", "RESTORE_INTENT")
                and (phase == "PREPARING" or new_exists)):
            action = "ABORT_OLD_INTACT"
        elif (replacing and not target_exists and displaced_exists and new_exists
                and "backup_sha256" in d and phase in ("PREPARED", "OLD_RETAINED", "RESTORE_INTENT")):
            action = "RESTORE_OLD"
        elif (new_at_target and not new_exists and
              ((not replacing and phase == "PREPARED") or
               (replacing and displaced_exists and phase == "OLD_RETAINED"))):
            action = "CONFIRM_NEW"
        # Full row + physical outcome is the explicit confirmation binding.
        groups, _, chain = self.journal.scan()
        if groups[-1][-1] != row:
            raise ValueError("recovery journal changed")
        from dd_viewer.shared.models.workspace import _digest
        return (action, self.pending, _digest(["I09_RECOVERY_FIXTURE_V1", chain, action,
                     target_exists, new_exists, displaced_exists, backup_exists]))

    def reconcile(self, *, confirm, checkpoint=lambda _: None):
        observation = self.inspect_recovery()
        action, operation, _ = observation
        if action not in ("ABORT_OLD_INTACT", "RESTORE_OLD", "CONFIRM_NEW"):
            raise ValueError("no exact recoverable publication")
        if confirm(observation) is not True:
            raise PermissionError("explicit fixture recovery confirmation required")
        if self.inspect_recovery() != observation:
            raise ValueError("recovery evidence changed")
        groups, _, _ = self.journal.scan()
        row = groups[-1][-1]
        d = row["details"]
        if action == "RESTORE_OLD":
            if row["phase"] != "RESTORE_INTENT":
                self._record(operation, "RESTORE_INTENT", d)
            checkpoint("recovery:after_intent")
            displaced = self.s._root / d["displaced"]
            self._exact_inventory(displaced, stamps(d["prior_files"]))
            self._backup(d)
            self.s._absent(self._target())
            os.rename(displaced, self._target())
            checkpoint("recovery:after_restore")
            self._backup(d)
            self._exact_inventory(self._target(), stamps(d["prior_files"]))
        phase = "CONFIRMED" if action == "CONFIRM_NEW" else "ABORTED"
        self._record(operation, phase, d)
        self.reload()
        return phase

    def _copy_inventory(self, source, target, expected):
        self.s._absent(target)
        self._exact_inventory(source, expected)
        target.mkdir()
        self.s._regular(target, directory=True)
        for stamp in expected:
            self.s._copy_bytes(target, stamp.path, self.s._read_stamp(source, stamp))
        self._exact_inventory(target, expected)
        self._exact_inventory(source, expected)

    def _package(self, result):
        if (not isinstance(result, FixturePackageResult)
                or self.s._packages.get(result.package_id) != result):
            raise ValueError("unknown exact package")
        require_package_candidate(result.candidate)
        stamp = OutputFileStamp(f"manifest-{result.package_id}.json",
              Fingerprint(sha256(result.candidate.manifest).hexdigest()), len(result.candidate.manifest))
        self.s._read_stamp(self.s._root, stamp)
        source = self.s._root / result.location.folder
        self._exact_inventory(source, result.candidate.expected)
        return source

    def publish(self, result, proposal, *, approval, confirm, checkpoint):
        if self.pending is not None:
            raise ValueError("publication recovery required")
        self.reload()
        if self.pending is not None:
            raise ValueError("publication recovery required")
        source = self._package(result)
        if result.package_id in self.used_packages:
            raise ValueError("package publication already recorded")
        candidate = result.candidate
        stage_proposal, current, _ = self.s._stage_context(candidate.stage)
        if (stage_proposal != candidate.proposal
                or proposal.export_review != stage_proposal.export_review
                or proposal.prior != stage_proposal.prior
                or proposal.context.operation_id == stage_proposal.context.operation_id):
            raise ValueError("separate exact publication proposal required")
        if self.s._context(proposal) != current:
            raise ValueError("publication context changed")
        prior, context = proposal.prior, proposal.context
        replacing = prior.state == "OBSERVED_MANAGED"
        inspector = inspect_replacement_approval if replacing else inspect_new_output_approval
        if inspector(proposal, current_review=proposal.export_review, current_prior=prior,
                context=context, approval=approval) != "BINDING_MATCH_TOKEN_UNVERIFIED":
            raise PermissionError("exact publication approval binding required")
        operation = context.operation_id
        self.journal.reserve_capacity(operation)
        new_location = ExportDestinationCandidate(self.s.destination.root_ref, 0, f"publish-{operation}")
        backup_id = uuid4() if replacing else None
        backup_location = (ExportDestinationCandidate(self.s.destination.root_ref, 0,
                           f"backup-{backup_id}") if replacing else None)
        displaced = self.s._root / f"displaced-{operation}"
        new = self.s._root / new_location.folder
        target = self._target()
        backup_path = self.s._root / backup_location.folder if replacing else None
        locations = (self.s.destination, new_location) + ((backup_location,) if replacing else ())
        reservation = self.s._reservations.reserve(context, proposal.fingerprint, locations)
        lease = None
        try:
            lease = self.s._store.acquire_reader(current.ref.workspace_id, ref=current.ref)
            snapshot = self.s._store.read(lease)
            if snapshot.ref != current.ref or snapshot.fingerprint != current.manifest_fingerprint:
                raise ValueError("publication committed snapshot changed")
            if confirm(proposal, candidate.fingerprint, current, approval) is not True:
                raise PermissionError("explicit synthetic publication confirmation required")
            if (self.s._context(proposal) != current or self._package(result) != source
                    or self.s._stage_context(candidate.stage)[1] != current):
                raise ValueError("publication confirmation context changed")
            self.s._absent(new)
            self.s._absent(displaced)
            if replacing:
                self.s._absent(backup_path)
            details = {"package_id": str(result.package_id),
                "package_sha256": candidate.fingerprint.digest,
                "proposal_sha256": proposal.fingerprint.digest,
                "prior_sha256": prior.fingerprint.digest, "prior_state": prior.state,
                "prior_output_id": str(prior.output_id) if prior.output_id else None,
                "prior_observation_id": str(prior.observation_id),
                "next_observation_id": str(uuid4()),
                "output_id": str(prior.output_id if replacing else uuid4()),
                "manifest_sha256": sha256(candidate.manifest).hexdigest(),
                "destination": self.s.destination.folder, "new": new.name,
                "backup": backup_path.name if backup_path else None,
                "displaced": displaced.name if replacing else None,
                "workspace_id": str(current.ref.workspace_id),
                "workspace_revision": current.ref.revision,
                "snapshot_sha256": current.manifest_fingerprint.digest,
                "index_revision": proposal.export_review.request.index_revision,
                "ruleset_version": proposal.export_review.validation.context.ruleset_version,
                "prior_files": _manifest(prior.files),
                "expected_files": _manifest(candidate.expected)}
            self.pending = operation
            self.used_packages.add(result.package_id)
            self._record(operation, "PREPARING", details)
            self._copy_inventory(source, new, candidate.expected)
            checkpoint("publication:after_stage")
            backup = None
            if replacing:
                self._copy_inventory(target, backup_path, prior.files)
                backup = BackupObservation(backup_id, backup_location, prior.fingerprint,
                                           self.s._inventory(backup_path))
                checked = review_backup(proposal, backup, current_review=proposal.export_review,
                    current_prior=prior, context=context, expected_backup_fingerprint=backup.fingerprint)
                if checked.status != "OBSERVATIONS_MATCH_ONLY":
                    raise ValueError("fixture backup review blocked")
                details["backup_sha256"] = backup.fingerprint.digest
                self._record(operation, "BACKUP_VERIFIED", details)
                checkpoint("publication:after_backup")
            # Pending state prevents public observations but the exact old
            # inventory is independently rechecked under the same local lock.
            self._pre_effect(current, snapshot, lease, proposal, source, result, new)
            if replacing:
                self._exact_inventory(target, prior.files)
                self._exact_inventory(backup_path, prior.files)
            else:
                self.s._absent(target)
            self._record(operation, "PREPARED", details)
            checkpoint("publication:before_switch")
            self._pre_effect(current, snapshot, lease, proposal, source, result, new)
            if replacing:
                self._exact_inventory(target, prior.files)
                self._exact_inventory(backup_path, prior.files)
                self.s._absent(displaced)
                os.rename(target, displaced)
                self._exact_inventory(displaced, prior.files)
                self._record(operation, "OLD_RETAINED", details)
                checkpoint("publication:after_old_move")
                self._exact_inventory(displaced, prior.files)
                self._exact_inventory(backup_path, prior.files)
                self._pre_effect(current, snapshot, lease, proposal, source, result, new)
            self.s._absent(target)
            os.rename(new, target)
            checkpoint("publication:after_publish")
            self._exact_inventory(target, candidate.expected)
            if replacing:
                self._exact_inventory(displaced, prior.files)
                self._exact_inventory(backup_path, prior.files)
            self._check_context(current, snapshot, lease, proposal)
            output_id = UUID(details["output_id"])
            receipt = FixturePublicationReceipt(operation, output_id, result.package_id,
                candidate.fingerprint, prior.fingerprint, candidate.expected, backup,
                displaced.name if replacing else None)
            self._record(operation, "CONFIRMED", details)
            self.reload()
            if self.receipts.get(operation) != receipt:
                raise ValueError("durable fixture receipt mismatch")
            return receipt
        finally:
            try:
                if lease is not None:
                    self.s._store.release_reader(lease)
            finally:
                self.s._reservations.release(reservation)

    def _check_context(self, current, snapshot, lease, proposal):
        review = proposal.export_review
        if (self.s._store.current(current.ref.workspace_id) != current
                or self.s._store.read(lease) != snapshot
                or self.s._observe_context() != (review.request.index_revision,
                                                 review.validation.context.ruleset_version)
                or self.s._authorize(proposal.context) is not True
                or self.s._authorize(review.preview_context) is not True):
            raise ValueError("publication context changed")

    def _pre_effect(self, current, snapshot, lease, proposal, source, result, new):
        self._check_context(current, snapshot, lease, proposal)
        if self._package(result) != source:
            raise ValueError("publication package changed")
        self._exact_inventory(new, result.candidate.expected)
