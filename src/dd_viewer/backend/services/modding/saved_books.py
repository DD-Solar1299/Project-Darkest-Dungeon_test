"""Books of the Resource Manager: collect files of any kind in one saved copy and change many at once.

Same rules as saved_resources and saved_skins: a change is checked first, stored only as checked, and
undone as one step. ``project.xml`` holds the book's name and is not shown as a page.
"""
from pathlib import Path
import re
from uuid import uuid4
from xml.sax.saxutils import escape
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.backend.services.modding.saved_skins import _project_xml, recolour_files
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.saved_books import MAX_TITLE, BookChange, BookPage, BookView
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES, MAX_FILE_BYTES
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.book.open": {"access": "read", "summary": "Files and pictures of one book"},
    "resource.book.check": {"access": "read", "summary": "Check adding, recolouring, removing or renaming"},
    "resource.book.apply": {"access": "approved_write", "summary": "Store a checked change of a book"},
}
PROJECT = "project.xml"
_TITLE = re.compile(r"<Title>.*?</Title>", re.S | re.I)


def _is_project(path):
    return path.casefold() == PROJECT


def _clean(title):
    title = " ".join((title or "").split())
    if not title or len(title) > MAX_TITLE or not title.isprintable():
        raise Refused("no_title")
    return title


class SavedBookService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def open(self, copy_id):
        project = self._resources.load(copy_id)
        return BookView(project.workspace_id, self._resources.token_of(project), title_of(project),
            tuple(page for page, _ in self._pages(project)))

    def contents(self, copy_id):
        """((BookPage, bytes), ...) of a book."""
        return self._pages(self._resources.load(copy_id))

    def _pages(self, project):
        out = []
        for f in project.files:
            if not _is_project(f.path):
                row = self._resources.row_of(f)
                out.append((BookPage(row, self._resources.image_of_row(row, f.content)), f.content))
        return tuple(out)

    # -- check --------------------------------------------------------
    def check_new(self, title):
        title = _clean(title)
        return self._change("NEW", None, title, 0, (), (WorkspaceFile(uuid4(), PROJECT, _project_xml(title)),))

    def check_add(self, copy_id, token, items, title="", failed=(), own_path=False):
        """``items``: (path in the mod, bytes). ``copy_id`` None starts a new book with them.

        A path the book already holds is kept as it is. Files that fail the export check are left out.
        """
        if copy_id is None:
            new = self.check_new(title)
            project, files, title = None, list(new.files), new.title
        else:
            project = self._project(copy_id, token)
            files, title = list(project.files), title_of(project)
        taken, exists, left_out, added = {f.path.casefold() for f in files}, [], list(failed), []
        for path, content in items:
            if path.casefold() in taken:
                exists.append(path)
                continue
            try:
                if len(content) > MAX_FILE_BYTES:
                    raise Refused("too_large", path)
                self._resources.check_format(path, content, path)
                new = WorkspaceFile(uuid4(), path, content)
                validated_files((*files, new)[-1:])
            except (Refused, ValueError):
                left_out.append(path)
                continue
            taken.add(path.casefold())
            files.append(new)
            added.append(path)
        if not added:
            raise Refused("nothing_added", ", ".join((*exists, *left_out)[:3]))
        warnings = [("OWN_PATH", tuple(added))] if own_path else []
        warnings += [(key, tuple(names)) for key, names in (("EXISTS", exists), ("NOT_ADDED", left_out)) if names]
        return self._change("ADD", project, title, len(added), warnings, files)

    def check_use(self, copy_id, token, items, title="", failed=(), sizes=None, shared=False):
        """Pictures picked for a place of the game: ``items`` (path in the mod, bytes) replace what the book has there.

        ``sizes`` {path: (width, height)} is what the game's own picture has. ``shared``: a skeleton is among the items,
        which every skin of the owner uses.
        """
        if failed or not items:
            raise Refused("unreadable", ", ".join(failed))
        if copy_id is None:
            new = self.check_new(title)
            project, files, title = None, list(new.files), new.title
        else:
            project = self._project(copy_id, token)
            files, title = list(project.files), title_of(project)
        replaced, other_size, count = [], [], 0
        for path, content in items:
            if len(content) > MAX_FILE_BYTES:
                raise Refused("too_large", path)
            self._resources.check_format(path, content, path)
            at = next((i for i, f in enumerate(files) if f.path.casefold() == path.casefold()), None)
            size = self._resources.row_of(WorkspaceFile(uuid4(), path, content)).dimensions
            if sizes and path in sizes and size != tuple(sizes[path]):
                other_size.append(path)
            if at is None:
                files.append(WorkspaceFile(uuid4(), path, content))
            elif files[at].content == content:
                continue
            else:
                old = files[at]
                files[at] = WorkspaceFile(old.file_id, old.path, content, old.origin)
                replaced.append(old.path)
            count += 1
        if not count:
            raise Refused("same_content", items[0][0])
        warnings = [(key, tuple(names)) for key, names in (("REPLACED", replaced), ("OTHER_SIZE", other_size)) if names]
        warnings += [("SHARED_POSE", (items[0][0],))] if shared else []
        return self._change("ADD", project, title, count, warnings, files)

    def check_pick(self, copy_id, token, sources, folder=""):
        """Files from the user's PC, put under ``folder`` of the book with their own names."""
        folder = "/".join(p for p in folder.strip().replace("\\", "/").split("/") if p)
        items, failed = [], []
        for source in map(Path, sources):
            try:
                if source.stat().st_size > MAX_FILE_BYTES:
                    raise ValueError("size")
                items.append((f"{folder}/{source.name}" if folder else source.name, source.read_bytes()))
            except (OSError, ValueError):
                failed.append(source.name)
        return self.check_add(copy_id, token, items, failed=failed, own_path=True)

    def check_recolour(self, copy_id, token, paths, edit):
        project = self._project(copy_id, token)
        contents, kept = recolour_files(self._chosen(project, paths), edit)
        if not contents:
            raise Refused("same_content")
        files = [WorkspaceFile(f.file_id, f.path, contents[f.path], f.origin) if f.path in contents else f
            for f in project.files]
        return self._change("RECOLOUR", project, title_of(project), len(contents),
            [("NOT_RECOLOURED", kept)] if kept else [], files)

    def check_remove(self, copy_id, token, paths):
        project = self._project(copy_id, token)
        gone = {f.path for f in self._chosen(project, paths)}
        files = [f for f in project.files if f.path not in gone]
        if not files:
            raise Refused("last_file")
        users = {a for path in gone for a in self._resources.used_by(project, path)} - gone
        return self._change("REMOVE", project, title_of(project), len(gone),
            [("ATLAS_USES", tuple(sorted(users)))] if users else [], files)

    def check_rename(self, copy_id, token, title):
        project, title = self._project(copy_id, token), _clean(title)
        files, found = [], False
        for f in project.files:
            if _is_project(f.path):
                found = True
                text, count = _TITLE.subn(lambda _: f"<Title>{escape(title)}</Title>",
                    f.content.decode("utf-8", errors="surrogateescape"), count=1)
                if not count:
                    raise Refused("unreadable", f.path)
                content = text.encode("utf-8", errors="surrogateescape")
                self._resources.check_format(f.path, content, f.path)
                f = WorkspaceFile(f.file_id, f.path, content, f.origin)
            files.append(f)
        if not found:
            files.append(WorkspaceFile(uuid4(), PROJECT, _project_xml(title)))
        return self._change("RENAME", project, title, 1, (), files)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    # -- parts --------------------------------------------------------
    def _project(self, copy_id, token):
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project

    @staticmethod
    def _chosen(project, paths):
        wanted = set(paths)
        found = [f for f in project.files if f.path in wanted and not _is_project(f.path)]
        if not found or len(found) != len(wanted):
            raise Refused("file_missing", next(iter(sorted(wanted - {f.path for f in found})), ""))
        return found

    def _change(self, action, project, title, count, warnings, files):
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", title) from error
        if sum(len(f.content) for f in files) > MAX_COPY_BYTES:
            raise Refused("too_large", title)
        return BookChange(action, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, title, count, tuple(warnings), files)
