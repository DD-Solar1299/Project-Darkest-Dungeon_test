"""I11 isolated registration storage adapter, not A01 activation.

The existing RegistrationRepository and codec own registration identities and
tombstones. This adapter supplies CAS bytes over the existing I11 journal.
Only synthetic CANDIDATE scopes under a private fixture namespace are allowed.
No path is created, opened, scanned or revalidated here; no product grants.
"""
from dd_viewer.backend.settings.registration import (
    RegistrationBytes, encode_registration, decode_registration, RegistrationRepository,
)
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.shared.models.identity import SourceStatus, Fingerprint


def validate_fixture_registration(value, root):
    if type(value) is not RegistrationSnapshot:
        raise ValueError("exact registration snapshot required")
    for scope in value.scopes:
        if (scope.root != root / "fixture-sources" / str(scope.ref.root_ref)
                or scope.ref.status is not SourceStatus.CANDIDATE or scope.root_identity is not None):
            raise ValueError("only unverified synthetic registration candidates permitted")


def validate_registration_transition(prior, updated):
    old = {s.ref.source_id:s for s in prior.scopes}
    new = {s.ref.source_id:s for s in updated.scopes}
    if (updated.revision != prior.revision + 1
            or set(updated.retired_source_ids) != set(prior.retired_source_ids) | (set(old)-set(new))
            or any(s != old[sid] if sid in old else s.ref.source_revision != 0
                   for sid,s in new.items())):
        raise ValueError("registration identity or tombstone transition changed")


class FixtureRegistrationStorage:
    """Existing RegistrationStorage protocol, internal trusted fixture only."""

    def __init__(self, store):
        self._store = store

    def load(self):
        return encode_registration(self._store._load("registration"))

    def compare_and_swap(self, expected, updated):
        if type(expected) is not Fingerprint or type(updated) is not RegistrationBytes:
            raise ValueError("exact registration CAS bytes required")
        prior = self._store._load("registration")
        if encode_registration(prior).fingerprint != expected:
            raise ValueError("stale registration bytes")
        proposed = decode_registration(updated)
        if proposed == prior:
            return
        validate_registration_transition(prior, proposed)
        self._store.replace_fixture("registration", prior, proposed)


def fixture_registration_repository(store):
    return RegistrationRepository(FixtureRegistrationStorage(store))
