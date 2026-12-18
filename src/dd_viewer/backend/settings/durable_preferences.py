"""I11 restricted, private temporary app-only persistence experiment.

Each collection has independent CAS, immutable prior bytes and a current
envelope. No external path authority or production bootstrap, no cross-process lock,
no implicit initialization, no uncertain retry. History remains session-only;
comic bytes are unverified staged fixture data, not cleared from old backups.
"""
import os
from dataclasses import dataclass, replace
from pathlib import Path
import stat
from tempfile import TemporaryDirectory, gettempdir
from threading import Lock
from uuid import UUID, uuid4
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.backend.settings.preferences_journal import PreferenceJournal, PreferenceReceipt, digest

from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.settings.preferences_codec import (
    KINDS, MAX_BYTES, encode_preferences, decode_preferences, preference_schema,
)
from dd_viewer.shared.models.preferences import SettingsSnapshot, FavoriteSnapshot
from dd_viewer.shared.models.build_library import BuildLibrary
from dd_viewer.shared.models.registered_hero_relations import RegisteredRelationLibrary
from dd_viewer.shared.models.comic_library import ComicLibrary
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.backend.settings.registration_fixture import (
    validate_fixture_registration, validate_registration_transition, fixture_registration_repository,
)
from dd_viewer.backend.settings.preferences_retention import PreferenceRetention

_MAX_GENERATIONS = 128


@dataclass(frozen=True, slots=True)
class FixtureMigrationPreview:
    owner: str
    source_schema: int
    target_schema: int
    revision: int
    source_fingerprint: Fingerprint
    transformed_fingerprint: Fingerprint
    activation_fingerprint: Fingerprint


class IsolatedPreferencesStorage(SessionPreferencesStorage):
    """Existing preference service interface; deliberately not product storage."""

    def __init__(self, defaults):
        if type(defaults) is not SettingsSnapshot or defaults.revision != 0:
            raise ValueError("exact initial settings required")
        super().__init__(defaults)
        self._temporary = TemporaryDirectory(prefix="dd-i11-isolated-")
        self._root = Path(self._temporary.name)
        st = self._root.lstat()
        self._identity = (st.st_dev, st.st_ino)
        self._init_local()
        try:
            values = self._initial_values()
            for kind, value in values.items():
                raw = encode_preferences(kind, value)
                self._write(self._current(kind), raw)
                PreferenceRetention(self, kind).initialize()
        except BaseException:
            self._temporary.cleanup()
            raise

    def _init_local(self):
        self._gate = Lock()
        self._closed = False

    def _fixture_locator(self):
        self._guard()
        return self._root, self._identity, self.defaults

    @classmethod
    def _attach_fixture(cls, locator):
        # Only a trusted fixture parent may hand off after the previous writer
        # is done. Native concurrent writers are NOT supported at this stage.
        root, identity, defaults = locator
        if (type(defaults) is not SettingsSnapshot or defaults.revision != 0
                or not isinstance(root, Path) or not root.is_absolute()
                or not root.name.startswith("dd-i11-isolated-")
                or root.parent.resolve(strict=True) != Path(gettempdir()).resolve(strict=True)):
            raise ValueError("invalid preference fixture locator")
        obj = cls.__new__(cls)
        SessionPreferencesStorage.__init__(obj, defaults)
        obj._root, obj._identity, obj._temporary = root, identity, None
        obj._init_local()
        obj._guard()
        # A damaged collection is reported when accessed, never initialized
        # as empty or used to prevent an independent healthy collection read.
        return obj

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.close()

    def close(self):
        if not self._gate.acquire(blocking=False):
            raise RuntimeError("fixture busy")
        try:
            if not self._closed:
                self._closed = True
                if self._temporary is not None:
                    self._temporary.cleanup()
        finally:
            self._gate.release()

    def _guard(self):
        if self._closed:
            raise RuntimeError("fixture closed")
        st = self._root.lstat()
        if (not stat.S_ISDIR(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400
                or (st.st_dev, st.st_ino) != self._identity):
            raise ValueError("preference root identity changed")

    def _current(self, kind):
        if kind not in KINDS:
            raise ValueError("unknown preference owner")
        return self._root / f"{kind}.json"

    def _read(self, path, *, allow_empty=False):
        self._guard()
        before = path.lstat()
        if (not stat.S_ISREG(before.st_mode) or before.st_nlink != 1
                or getattr(before, "st_file_attributes", 0) & 0x400
                or before.st_dev != self._identity[0] or not (0 if allow_empty else 1) <= before.st_size <= MAX_BYTES):
            raise ValueError("unsafe preference artifact")
        with path.open("rb") as stream:
            st = os.fstat(stream.fileno())
            if (st.st_dev, st.st_ino, st.st_size) != (before.st_dev, before.st_ino, before.st_size):
                raise ValueError("preference artifact changed")
            raw = stream.read(MAX_BYTES + 1)
        after = path.lstat()
        if (len(raw) != before.st_size or (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
                != (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)):
            raise ValueError("preference read changed")
        self._guard()
        return raw

    def _write(self, path, raw):
        self._guard()
        with path.open("xb") as stream:
            if stream.write(raw) != len(raw):
                raise OSError("short preference write")
            stream.flush()
            os.fsync(stream.fileno())
        if self._read(path) != raw:
            raise ValueError("preference readback mismatch")

    def _initial_values(self):
        return {"settings": self.defaults, "favorites": FavoriteSnapshot(),
                "build_library": BuildLibrary(), "registered_relations": RegisteredRelationLibrary(),
                "comic_library": ComicLibrary(), "registration": RegistrationSnapshot(0, ())}

    def _journal(self, kind):
        self._current(kind)
        return PreferenceJournal(self, kind, digest(encode_preferences(kind, self._initial_values()[kind])))

    def _optional(self, path):
        try:
            return self._read(path)
        except FileNotFoundError:
            return None

    def _exact(self, kind, raw, revision, expected):
        if raw is None or digest(raw) != expected:
            raise ValueError("preference evidence mismatch")
        value = decode_preferences(kind, raw)
        if value.revision != revision:
            raise ValueError("preference evidence revision changed")
        if kind == "registration":
            validate_fixture_registration(value, self._root)
        return value

    def _paths(self, kind, row):
        op, rev = row["operation"], row["revision"]
        return tuple(self._root / name for name in (
            f"{kind}-{op}.tmp", f"{kind}-backup-{rev}.json",
            f"{kind}-aborted-{op}-stage.json", f"{kind}-aborted-{op}-backup.json"))

    def _journal_checkpoint(self, point):
        """Synthetic interruption hook; no production authority."""
        pass

    def _journal_recovery_evidence(self, kind):
        journal = self._journal(kind)
        stages = journal._stages()
        if len(stages) != 1:
            raise ValueError("no unique unpublished preference journal")
        _, raw, _, chain = self._audit(kind, allow_stage=True)
        stage = stages[0]
        data = self._read(stage, allow_empty=True)
        if len(data) > 4096:
            raise ValueError("unpublished preference journal size")
        return (stage.name,len(data),Fingerprint(digest(data)),chain,Fingerprint(digest(raw)))

    def inspect_journal_recovery_fixture(self, kind):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return self._journal_recovery_evidence(kind)
        finally:
            self._gate.release()

    def reconcile_journal_fixture(self, kind, preview, *, confirm):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            if self._journal_recovery_evidence(kind) != preview or confirm(preview) is not True:
                raise PermissionError("exact preference journal confirmation required")
            if self._journal_recovery_evidence(kind) != preview:
                raise ValueError("preference journal evidence changed")
            stage = self._root / preview[0]
            dest = stage.with_name(stage.name[:-8]+".abandoned-"+preview[2].digest)
            if dest.exists():
                raise ValueError("abandoned preference journal exists")
            if len(self._journal(kind).abandoned()) >= 512:
                raise ValueError("abandoned preference journal capacity")
            # Only preserve unpublished bytes. The existing recovery state
            # machine still decides whether the old or new collection is valid.
            os.replace(stage,dest)
            if digest(self._read(dest,allow_empty=True)) != preview[2].digest:
                raise ValueError("abandoned preference journal changed")
            self._audit(kind)
            return preview
        finally:
            self._gate.release()

    def _audit(self, kind, *, retention_allowed=None, allow_stage=False):
        retention = PreferenceRetention(self, kind)
        floor = retention.verify(retention_allowed)
        journal = self._journal(kind)
        groups, count, chain, revision, expected = journal.scan(allow_pending=allow_stage)
        retention.verify_chain(floor, groups, count, chain, revision, expected)
        known = {self._current(kind).name}
        known.update(p.name for p in journal.abandoned())
        if allow_stage:
            known.update(p.name for p in journal._stages())
        pending = None
        receipts = []
        for group in groups:
            row = group[-1]
            phase = row["phase"]
            stage, backup, aborted_stage, aborted_backup = self._paths(kind, row)
            known.update(journal.name(r) for r in group)
            rev = row["revision"]
            if phase == "COMMITTED":
                known.add(backup.name)
                self._exact(kind, self._read(backup), rev, row["old"])
                receipts.append(PreferenceReceipt(kind, UUID(row["operation"]), rev + 1,
                                                  Fingerprint(row["new"]), phase))
            elif phase == "ABORTED":
                # Aborted bytes stay separate from the reusable revision slot.
                for path, n, checksum in ((aborted_stage, rev+1, row["new"]),
                                           (aborted_backup, rev, row["old"])):
                    raw = self._optional(path)
                    if raw is not None:
                        known.add(path.name)
                        self._exact(kind, raw, n, checksum)
                receipts.append(PreferenceReceipt(kind, UUID(row["operation"]), rev,
                                                  Fingerprint(row["old"]), phase))
            else:
                pending = row
                known.update(p.name for p in (stage, backup, aborted_stage, aborted_backup))
        for path in self._root.glob(f"{kind}-*"):
            if path.name not in known:
                raise ValueError("unattributed preference artifact")
        raw = self._read(self._current(kind))
        if pending is None:
            self._exact(kind, raw, revision, expected)
        return pending, raw, tuple(receipts), chain

    def _observed(self, kind):
        pending, raw, _, _ = self._audit(kind)
        if pending is not None:
            raise ValueError("preference recovery required")
        return decode_preferences(kind, raw), raw

    def _load(self, kind):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return self._observed(kind)[0]
        finally:
            self._gate.release()

    def replace_fixture(self, kind, expected, updated, *, checkpoint=lambda _: None):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            self._replace_locked(kind, expected, updated, checkpoint)
        finally:
            self._gate.release()

    def _replace_locked(self, kind, expected, updated, checkpoint, *, target_schema=None):
        prior, raw = self._observed(kind)
        if prior != expected or type(updated) is not KINDS[kind]:
            raise ValueError("stale or invalid preference collection")
        if updated.revision != prior.revision + 1 or updated.revision > _MAX_GENERATIONS:
            raise ValueError("exact next revision required")
        if kind == "registration":
            validate_fixture_registration(updated, self._root)
            validate_registration_transition(prior, updated)
        schema = preference_schema(kind, raw) if target_schema is None else target_schema
        proposed = encode_preferences(kind, updated, schema=schema)
        journal = self._journal(kind)
        journal.reserve()
        op, old, new = uuid4(), digest(raw), digest(proposed)
        row = journal.append(op, "PREPARING", prior.revision, old, new)
        stage, backup, _, _ = self._paths(kind, row)
        self._write(stage, proposed)
        checkpoint("preferences:after_stage")
        if self._read(self._current(kind)) != raw or self._read(stage) != proposed:
            raise ValueError("preference stage context changed")
        self._write(backup, raw)
        checkpoint("preferences:after_backup")
        if (self._read(self._current(kind)) != raw or self._read(backup) != raw
                or self._read(stage) != proposed):
            raise ValueError("preference publication context changed")
        journal.append(op, "PREPARED", prior.revision, old, new)
        checkpoint("preferences:before_replace")
        if self._inspect(kind)[0] != "ABORT_OLD_INTACT":
            raise ValueError("preference switch context changed")
        os.replace(stage, self._current(kind))
        checkpoint("preferences:after_replace")
        if self._inspect(kind)[0] != "CONFIRM_NEW":
            raise ValueError("preference publication mismatch")
        receipt = journal.append(op, "COMMITTED", prior.revision, old, new)
        if self._observed(kind) != (updated, proposed):
            raise ValueError("preference final readback mismatch")

    def _migration(self, kind, target_schema):
        prior, raw = self._observed(kind)
        source = preference_schema(kind, raw)
        if source != 1 or type(target_schema) is not int or target_schema != 2:
            raise ValueError("unsupported fixture migration")
        transformed = encode_preferences(kind, prior, schema=2)
        if decode_preferences(kind, transformed) != prior:
            raise ValueError("migration changed typed data")
        updated = replace(prior, revision=prior.revision+1)
        activated = encode_preferences(kind, updated, schema=2)
        if decode_preferences(kind, activated) != updated:
            raise ValueError("migration activation readback changed")
        return FixtureMigrationPreview(kind, source, 2, prior.revision,
            Fingerprint(digest(raw)), Fingerprint(digest(transformed)),
            Fingerprint(digest(activated))), prior, updated

    def preview_migration_fixture(self, kind, *, target_schema=2):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return self._migration(kind, target_schema)[0]
        finally:
            self._gate.release()

    def apply_migration_fixture(self, kind, preview, *, confirm, checkpoint=lambda _: None):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            exact, prior, updated = self._migration(kind, 2)
            if type(preview) is not FixtureMigrationPreview or preview != exact:
                raise ValueError("stale migration preview")
            if confirm(exact) is not True:
                raise PermissionError("explicit migration confirmation required")
            if self._migration(kind, 2) != (exact, prior, updated):
                raise ValueError("migration evidence changed")
            self._replace_locked(kind, prior, updated, checkpoint, target_schema=2)
            return self._audit(kind)[2][-1]
        finally:
            self._gate.release()

    def retention_status_fixture(self, kind):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return PreferenceRetention(self, kind).status()
        finally:
            self._gate.release()

    def checkpoint_retention_fixture(self, kind, policy, *, manual=(), confirm, checkpoint=lambda _: None):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return PreferenceRetention(self, kind).capture(policy, manual, confirm=confirm, checkpoint=checkpoint)
        finally:
            self._gate.release()

    def _inspect(self, kind):
        row, raw, receipts, chain = self._audit(kind)
        if row is None:
            return ("CURRENT", None, Fingerprint(digest(raw)))
        phase, rev = row["phase"], row["revision"]
        paths = self._paths(kind, row)
        evidence = tuple(self._optional(path) for path in paths)
        for data, n, checksum in zip(evidence, (rev+1,rev,rev+1,rev),
                                     (row["new"],row["old"],row["new"],row["old"])):
            if data is not None:
                self._exact(kind, data, n, checksum)
        stage, backup, saved_stage, saved_backup = evidence
        if ((stage is not None and saved_stage is not None)
                or (backup is not None and saved_backup is not None)
                or (phase != "ABORT_INTENT" and (saved_stage is not None or saved_backup is not None))):
            raise ValueError("ambiguous preference recovery evidence")
        current = digest(raw)
        action = "RECOVERY_REQUIRED"
        if current == row["old"]:
            self._exact(kind, raw, rev, row["old"])
            if (phase == "PREPARING" or phase == "ABORT_INTENT"
                    or (phase == "PREPARED" and stage is not None and backup is not None)):
                action = "ABORT_OLD_INTACT"
        elif current == row["new"] and phase == "PREPARED" and stage is None and backup is not None:
            self._exact(kind, raw, rev+1, row["new"])
            action = "CONFIRM_NEW"
        binding = digest(repr((chain, action, current,
                               tuple(digest(x) if x is not None else None for x in evidence))).encode("ascii"))
        return action, UUID(row["operation"]), Fingerprint(binding)

    def inspect_recovery_fixture(self, kind):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return self._inspect(kind)
        finally:
            self._gate.release()

    def reconcile_fixture(self, kind, *, confirm, checkpoint=lambda _: None):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            observation = self._inspect(kind)
            action, op, _ = observation
            if action not in ("ABORT_OLD_INTACT", "CONFIRM_NEW"):
                raise ValueError("no exact preference recovery available")
            if confirm(observation) is not True:
                raise PermissionError("explicit preference recovery confirmation required")
            if self._inspect(kind) != observation:
                raise ValueError("preference recovery evidence changed")
            journal = self._journal(kind)
            row = journal.scan()[0][-1][-1]
            rev, old, new = row["revision"], row["old"], row["new"]
            if action == "ABORT_OLD_INTACT":
                if row["phase"] != "ABORT_INTENT":
                    journal.append(op, "ABORT_INTENT", rev, old, new)
                checkpoint("recovery:after_intent")
                stage, backup, saved_stage, saved_backup = self._paths(kind, row)
                for source, dest, n, checksum in ((stage,saved_stage,rev+1,new),
                                                     (backup,saved_backup,rev,old)):
                    data = self._optional(source)
                    if data is not None:
                        self._exact(kind, data, n, checksum)
                        if self._optional(dest) is not None:
                            raise ValueError("ambiguous retained preference evidence")
                        os.rename(source, dest)
                        self._exact(kind, self._read(dest), n, checksum)
                        checkpoint("recovery:after_retain")
                if self._inspect(kind)[0] != action:
                    raise ValueError("preference abort evidence changed")
                terminal = "ABORTED"
            else:
                terminal = "COMMITTED"
            journal.append(op, terminal, rev, old, new)
            self._observed(kind)
            return self._audit(kind)[2][-1]
        finally:
            self._gate.release()

    def retained_receipts_fixture(self, kind):
        if not self._gate.acquire(blocking=False):
            raise ValueError("preference fixture busy")
        try:
            return self._audit(kind)[2]
        finally:
            self._gate.release()

    def settings(self):
        return self._load("settings")

    def replace_settings(self, expected, updated):
        self.replace_fixture("settings", expected, updated)

    def favorites(self):
        return self._load("favorites")

    def replace_favorites(self, expected, updated):
        self.replace_fixture("favorites", expected, updated)

    def build_library(self):
        return self._load("build_library")

    def replace_build_library(self, expected, updated):
        self.replace_fixture("build_library", expected, updated)

    def registered_relations(self):
        return self._load("registered_relations")

    def replace_registered_relations(self, expected, updated):
        self.replace_fixture("registered_relations", expected, updated)

    def comic_library(self):
        return self._load("comic_library")

    def replace_comic_library(self, expected, updated):
        return self.replace_fixture("comic_library", expected, updated)

    def registration_repository_fixture(self):
        return fixture_registration_repository(self)
