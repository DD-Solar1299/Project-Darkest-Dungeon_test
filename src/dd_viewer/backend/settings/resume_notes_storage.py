"""SCN-RESUME notes persistence: app data ``resume_notes.json`` only, never the Save folder."""
from dd_viewer.shared.models.resume import ResumeNotes
from dd_viewer.backend.settings.ui_layout_storage import _check_root, read_json, write_json_atomic

FILE_NAME = "resume_notes.json"


class SessionResumeNotesStorage:
    persistent = False

    def __init__(self, initial=None):
        self._notes = initial if isinstance(initial, ResumeNotes) else ResumeNotes()

    def load(self):
        return self._notes

    def save(self, notes):
        if not isinstance(notes, ResumeNotes):
            raise TypeError("ResumeNotes required")
        self._notes = notes


class FileResumeNotesStorage(SessionResumeNotesStorage):
    persistent = True

    def __init__(self, root):
        self.root = _check_root(root)
        self.path = self.root / FILE_NAME
        self.load_failed = False
        try:
            data = read_json(self.path)
            initial = ResumeNotes() if data is None else ResumeNotes.from_json(data)
        except (OSError, ValueError, TypeError, KeyError):
            self.load_failed = True
            initial = ResumeNotes()
        super().__init__(initial)

    def save(self, notes):
        if not isinstance(notes, ResumeNotes):
            raise TypeError("ResumeNotes required")
        write_json_atomic(self.root, self.path, notes.to_json())
        self._notes = notes
