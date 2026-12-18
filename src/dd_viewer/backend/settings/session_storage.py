"""I11 volatile byte storage only; never writes files."""
from dd_viewer.backend.settings.registration import encode_registration
from dd_viewer.shared.models.registration import RegistrationSnapshot


class SessionRegistrationStorage:
    def __init__(self):
        self._bytes=encode_registration(RegistrationSnapshot(0,()))

    def load(self):
        return self._bytes

    def compare_and_swap(self,expected,updated):
        if self._bytes.fingerprint!=expected:
            raise ValueError("stale registration")
        self._bytes=updated
