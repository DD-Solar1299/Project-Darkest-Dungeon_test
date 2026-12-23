"""Change or add translated texts in a saved copy (Resource Manager > texts > translation).

A key the copy already has is changed where it stands. Any other key goes to one small table of the
copy's own (``localization/<name>_text.string_table.xml``), so a nine-megabyte dialogue file is not
copied for one line. Export Mod builds the .loc2 the game reads from it. A key that repeats (dialogue
groups) is written with all of its texts, because the files do not say how a single one is replaced.
"""
from uuid import uuid4
from dd_viewer.backend.localization.loc2 import Loc2Error, compile_string_table, table_entries
from dd_viewer.backend.localization.xml_edit import is_table, new_table, with_texts
from dd_viewer.backend.services.common.translation import row_status
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService, own_file_name
from dd_viewer.backend.settings.workspace_save_storage import title_of
from dd_viewer.shared.models.saved_texts import MAX_ENTRY_TEXT, CopyText, TextChange
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.text.check": {"access": "read", "summary": "Check changing or resetting one translated text"},
    "resource.text.apply": {"access": "approved_write", "summary": "Store a checked text in the saved copy"},
}
OWN = "_text.string_table.xml"


def _tables(files):
    """((file, {language: [(key, text)]}), ...) in name order; an unreadable table is left alone."""
    out = []
    for f in sorted((f for f in files if is_table(f.path)), key=lambda f: f.path.casefold()):
        try:
            out.append((f, table_entries(f.content)))
        except Loc2Error:
            continue
    return out


class SavedTextService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def texts(self, copy_id):
        """Every text the copy defines. The later file wins, as in the game."""
        found = {}
        for _, table in _tables(self._resources.load(copy_id).files):
            here = {}
            for language, rows in table.items():
                for key, text in rows:
                    here.setdefault((language, key), []).append(text)
            found.update(here)
        return tuple(CopyText(language, key, tuple(texts)) for (language, key), texts in found.items())

    def check_set(self, copy_id, token, language, key, occurrence, text, *, reference="", others=(), title=""):
        """``others``: the texts of a repeating key as the registered file has them, ``occurrence`` among them."""
        language = language.casefold()
        if not key or len(text) > MAX_ENTRY_TEXT:
            raise Refused("bad_text", key)
        project, files = self._start(copy_id, token, title)
        found = [(f, [t for k, t in table.get(language, ()) if k == key]) for f, table in _tables(files)]
        found = [(f, texts) for f, texts in found if texts]
        targets = {}
        for f, texts in found:
            if occurrence < len(texts):
                targets[f.path] = texts[:occurrence] + [text] + texts[occurrence + 1:]
        if not targets:
            texts = list(found[-1][1] if found else others)
            texts[occurrence:occurrence + 1] = [text]
            own = found[-1][0].path if found else self._own_path(files, title_of(project) if project else title)
            targets[own] = texts
        out = []
        for f in files:
            texts = targets.get(f.path)
            out.append(f if texts is None else WorkspaceFile(f.file_id, f.path, self._edit(f, language, key, texts), f.origin))
        for path in set(targets) - {f.path for f in files}:
            out.append(WorkspaceFile(uuid4(), path, new_table(language, key, targets[path])))
        path = list(targets)[-1]
        if project is not None and [f.content for f in out] == [f.content for f in project.files]:
            raise Refused("same_content", key)
        warnings = ("TOKENS",) if reference and row_status(reference, text, False) == "TOKENS" else ()
        return self._change("SET", project, language, key, text, path, out, warnings)

    def check_reset(self, copy_id, token, language, key):
        """Take the copy's own texts of one key away, so the registered ones show again."""
        project, files = self._start(copy_id, token, "")
        language, out, touched = language.casefold(), [], None
        tables = {f.path: table for f, table in _tables(files)}
        for f in files:
            table = tables.get(f.path)
            if table is not None and any(k == key for k, _ in table.get(language, ())):
                touched = f.path
                if sum(map(len, table.values())) == sum(k == key for k, _ in table[language]):
                    continue                     # nothing left in this file
                f = WorkspaceFile(f.file_id, f.path, self._edit(f, language, key, ()), f.origin)
            out.append(f)
        if touched is None:
            raise Refused("file_missing", key)
        if not out:
            raise Refused("last_file")
        return self._change("RESET", project, language, key, None, touched, out)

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

    @staticmethod
    def _own_path(files, title):
        own = [f.path for f in files if f.path.casefold().endswith(OWN) and f.path.casefold().startswith("localization/")]
        return own[-1] if own else f"localization/{own_file_name(title)}{OWN}"

    @staticmethod
    def _edit(f, language, key, texts):
        try:
            return with_texts(f.content, language, key, texts)
        except ValueError as error:
            raise Refused("table_shape", f.path) from error

    def _change(self, action, project, language, key, text, path, files, warnings=()):
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", path) from error
        for f in files:
            if f.path == path:
                self._resources.check_format(path, f.content, path)
                try:
                    built = {name.casefold() for name, _ in compile_string_table(path, f.content)}
                except Loc2Error as error:
                    raise Refused("table_shape", path) from error
                if any(g.path.casefold() in built for g in files):
                    warnings = (*warnings, "OLD_LOC2")
        return TextChange(action, language, key, text, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, path, tuple(warnings), files)
