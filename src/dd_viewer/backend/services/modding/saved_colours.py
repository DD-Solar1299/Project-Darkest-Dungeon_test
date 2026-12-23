"""Change or add text colours in a saved copy (Resource Manager > translation and fonts > colours).

A colour the copy already defines is changed where it stands. Any other name gets one line in a colour
file of the copy's own (``colours/<name>.colours.darkest``), so the game's whole list is not copied.
Assumed, not yet seen in the game: a mod's colour file is read after the original one and the later
definition of a name counts, as measured for other files with a free name and a fixed suffix.
"""
import re
from uuid import uuid4
from dd_viewer.backend.parser.colours import is_colours, read, with_colour, without_colour
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.text_colours import NAME, ColourChange
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.colour.check": {"access": "read", "summary": "Check changing, adding or resetting a text colour"},
    "resource.colour.apply": {"access": "approved_write", "summary": "Store a checked colour in the saved copy"},
}
BASE = "base.colours.darkest"


def _is_base(path):
    return path.casefold().rsplit("/", 1)[-1] == BASE


class SavedColourService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def colours(self, copy_id):
        """(SavedCopyView, colours the copy defines). Files are read by name, so a later file wins."""
        project = self._resources.load(copy_id)
        found = {}
        for f in self._files(project.files):
            found.update((d.name, d) for d in read(f.content, f.path))
        return self._resources.open(copy_id), tuple(found.values())

    @staticmethod
    def _files(files):
        return sorted((f for f in files if is_colours(f.path)), key=lambda f: f.path.casefold())

    def _start(self, copy_id, token, title):
        if copy_id is None:
            return None, SavedBookService(self._resources).check_new(title).files
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project, project.files

    @staticmethod
    def _own_path(files, title):
        """A colour file of the copy that is not the game's list, else a new name from the mod's title."""
        own = [f.path for f in SavedColourService._files(files) if not _is_base(f.path) and f.path.casefold().startswith("colours/")]
        if own:
            return own[-1]
        slug = re.sub(r"[^a-z0-9]+", "_", title.casefold()).strip("_")[:40]
        return f"colours/{slug or 'mod_' + uuid4().hex[:8]}_text.colours.darkest"

    def check_set(self, copy_id, token, name, rgba, title=""):
        """``copy_id`` None starts a new saved copy called ``title``."""
        if not NAME.fullmatch(name or ""):
            raise Refused("bad_colour_name", name or "")
        if len(rgba) != 4 or any(type(v) is not int or not 0 <= v <= 255 for v in rgba):
            raise ValueError("four values from 0 to 255 required")
        project, files = self._start(copy_id, token, title)
        there = [f for f in self._files(files) if any(d.name == name for d in read(f.content))]
        # Every file of the copy that names it is changed, so the result does not depend on their order.
        targets = [f.path for f in there] or [self._own_path(files, title_of(project) if project else title)]
        if not any(f.path == targets[0] for f in files):
            files = (*files, WorkspaceFile(uuid4(), targets[0], b""))
        out = [WorkspaceFile(f.file_id, f.path, with_colour(f.content, name, rgba), f.origin) if f.path in targets else f
            for f in files]
        if project is not None and [f.content for f in out] == [f.content for f in project.files]:
            raise Refused("same_content", name)
        for f in out:
            if f.path in targets:
                self._resources.check_format(f.path, f.content, f.path)
        return self._change("SET", project, name, tuple(rgba), targets[-1], out)

    def check_reset(self, copy_id, token, name):
        """Take the copy's own definition away, so the game's colour shows again."""
        project, files = self._start(copy_id, token, "")
        out, touched = [], None
        for f in files:
            if is_colours(f.path) and any(d.name == name for d in read(f.content)):
                if _is_base(f.path):
                    raise Refused("colour_in_base", f.path)
                touched = f.path
                content = without_colour(f.content, name)
                if not read(content) and not content.strip():
                    continue                     # nothing left in this file
                f = WorkspaceFile(f.file_id, f.path, content, f.origin)
            out.append(f)
        if touched is None:
            raise Refused("file_missing", name)
        if not out:
            raise Refused("last_file")
        return self._change("RESET", project, name, None, touched, out)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    def _change(self, action, project, name, rgba, path, files):
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", path) from error
        return ColourChange(action, name, rgba, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, path, files)
