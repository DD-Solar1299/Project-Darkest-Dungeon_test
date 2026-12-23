"""Changed values of the game's UI layout files in a saved copy (Resource Manager > game UI).

The copy gets the whole file with only the chosen values changed. A file the copy already has is changed further.
"""
from dataclasses import dataclass, field
from uuid import UUID, uuid4
from dd_viewer.backend.parser.layouts import read_fields, write_values
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.shared.models.game_layouts import is_layout
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.layout.check": {"access": "read", "summary": "Check changed values of a game UI layout file"},
    "resource.layout.apply": {"access": "approved_write", "summary": "Store the checked layout file in the saved copy"},
}


@dataclass(frozen=True, slots=True)
class LayoutChange:
    path: str
    copy_id: UUID
    token: str | None                       # None: a new copy
    count: int                              # changed values; 0 takes the file out of the copy
    files: tuple = field(repr=False)


class SavedLayoutService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def layouts(self, copy_id):
        """{path in lower case: (path, bytes)} of the copy's own layout files that can be read."""
        out = {}
        for f in self._resources.load(copy_id).files:
            if is_layout(f.path):
                try:
                    read_fields(f.content)
                except ValueError:
                    continue
                out[f.path.casefold()] = f.path, f.content
        return out

    def check(self, copy_id, token, path, shown, changes, *, title=""):
        """``shown``: the bytes the changes were made on. They must still be what the copy has, if it has the file."""
        if not is_layout(path):
            raise ValueError("layout path required")
        project, files = self._start(copy_id, token, title)
        old = next((f for f in files if f.path.casefold() == path.casefold()), None)
        if old is not None and old.content != shown:
            raise Refused("changed")
        try:
            content = write_values(shown, changes)
        except ValueError as error:
            raise Refused("bad_value", path) from error
        if content == shown:
            raise Refused("same_content", path)
        new = WorkspaceFile(old.file_id if old else uuid4(), old.path if old else path, content, *((old.origin,) if old else ()))
        files = [new if f is old else f for f in files] if old else [*files, new]
        return self._change(project, new.path, len(changes), files)

    def check_reset(self, copy_id, token, path):
        project, files = self._start(copy_id, token, "")
        left = [f for f in files if f.path.casefold() != path.casefold()]
        if len(left) == len(files):
            raise Refused("file_missing", path)
        if not left:
            raise Refused("last_file")
        return self._change(project, path, 0, left)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    def _start(self, copy_id, token, title):
        if copy_id is None:
            return None, SavedBookService(self._resources).check_new(title).files
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project, project.files

    def _change(self, project, path, count, files):
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", path)
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", path) from error
        return LayoutChange(path, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, count, files)
