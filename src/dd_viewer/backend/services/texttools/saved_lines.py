"""Store many texts in a saved copy as one change (made lines, answers of an AI)."""
from uuid import uuid4

from dd_viewer.backend.localization.loc2_import import write_table
from dd_viewer.backend.localization.loc2 import table_entries
from dd_viewer.backend.localization.xml_edit import with_texts
from dd_viewer.backend.services.modding.saved_resources import Refused
from dd_viewer.backend.services.modding.saved_texts import SavedTextService, _tables
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.saved_texts import MAX_ENTRY_TEXT
from dd_viewer.shared.models.workspace import WorkspaceFile

COMMANDS = {
    "texttools.lines.check": {"access": "read", "summary": "Check storing many translated texts at once"},
    "texttools.lines.apply": {"access": "approved_write", "summary": "Store them in the saved copy"},
}


class SavedLineService(SavedTextService):
    def check_lines(self, copy_id, token, language, lines, *, title=""):
        """``lines``: {id: every text of it}. A table that has the id is changed where it stands; the other
        ids go to the copy's own table. The change of ``apply`` is undone as one step."""
        language = language.casefold()
        if not lines or any(not key or not texts or any(len(t) > MAX_ENTRY_TEXT for t in texts) for key, texts in lines.items()):
            raise Refused("bad_text", next(iter(lines), ""))
        project, files = self._start(copy_id, token, title)
        files, left, touched = list(files), dict(lines), None
        for f, table in _tables(files):
            here = {key for key, _ in table.get(language, ())} & set(lines)
            if not here:
                continue
            content = f.content
            if b"<!--" not in content:           # nothing but texts to keep; much faster for a large table
                content = self._rows(content, language, {k: lines[k] for k in here})
            else:
                try:
                    for key in here:
                        content = with_texts(content, language, key, lines[key])
                except ValueError as error:
                    raise Refused("table_shape", f.path) from error
            files[next(i for i, g in enumerate(files) if g.path == f.path)] = WorkspaceFile(f.file_id, f.path, content, f.origin)
            touched = f.path
            for key in here:
                left.pop(key, None)
        if left:
            path = self._own_path(files, title_of(project) if project else title)
            at = next((i for i, f in enumerate(files) if f.path == path), None)
            if at is None:
                files.append(WorkspaceFile(uuid4(), path, write_table({language: _flat(left)})))
            else:
                old = files[at]
                files[at] = WorkspaceFile(old.file_id, path, self._rows(old.content, language, left), old.origin)
            touched = path
        if project is not None and [f.content for f in files] == [f.content for f in project.files]:
            raise Refused("same_content", next(iter(lines)))
        return self._change("SET", project, language, str(len(lines)), None, touched, files)

    @staticmethod
    def _rows(content, language, lines):
        """A table written again with ``lines`` changed or added."""
        tables = table_entries(content)
        rows, left = [], dict(lines)
        for key, text in tables.get(language, ()):
            if key not in lines:
                rows.append((key, text))
            elif key in left:
                rows += [(key, t) for t in left.pop(key)]
        tables[language] = rows + _flat(left)
        return write_table(tables)


def _flat(lines):
    return [(key, text) for key, texts in lines.items() for text in texts]
