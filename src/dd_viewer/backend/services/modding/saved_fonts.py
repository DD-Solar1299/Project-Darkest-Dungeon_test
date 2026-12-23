"""Put a finished font in a saved copy in place of one of the game's (Resource Manager > texts > fonts).

The user brings a BMFont made elsewhere: the .fnt and its pages in one folder. It is stored under the
path of the font it replaces, its pages under names made from that path, so no other font loses its
pages. Letters are only counted, never made (CR-V2-MEDIA-001 M03). Whether the game reads fonts from a
mod folder is not known: the base game is the only place they were seen, and a published font mod asks
to copy its files over the game's. Every check therefore carries LOAD_UNKNOWN.
"""
from pathlib import Path
from uuid import uuid4
from dd_viewer.backend.parser.bmfont import MAX_FNT, page_image, draw, read_font, with_pages
from dd_viewer.backend.services.modding.saved_books import SavedBookService
from dd_viewer.backend.services.modding.saved_resources import Refused, SavedResourceService
from dd_viewer.shared.models.game_fonts import MAX_SAMPLE, FontCheck
from dd_viewer.shared.models.saved_resources import MAX_COPY_BYTES, MAX_FILE_BYTES
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files

COMMANDS = {
    "resource.font.check": {"access": "read", "summary": "Check replacing or resetting one game font"},
    "resource.font.apply": {"access": "approved_write", "summary": "Store a checked font in the saved copy"},
}


def _is_font(path):
    return path.casefold().startswith("fonts/") and path.casefold().endswith(".fnt")


class SavedFontService:
    def __init__(self, resources: SavedResourceService):
        self._resources = resources

    def fonts(self, copy_id):
        """{path: BitmapFont} of the fonts the copy holds; an unreadable one is None."""
        out = {}
        for f in self._resources.load(copy_id).files:
            if _is_font(f.path):
                try:
                    out[f.path] = read_font(f.content)
                except ValueError:
                    out[f.path] = None
        return out

    def sample(self, copy_id, path, text):
        """PNG of a line drawn with a font of the copy."""
        files = {f.path.casefold(): f.content for f in self._resources.load(copy_id).files}
        try:
            return draw(((read_font(files[path.casefold()]), lambda name: files["fonts/" + name.casefold()]),), text[:MAX_SAMPLE])
        except (KeyError, ValueError, ImportError) as error:
            raise Refused("bad_font", path) from error

    def check_replace(self, copy_id, token, path, picked, *, needed="", missing="", title=""):
        """``picked``: the user's .fnt. ``needed``: letters the texts show with the old file;
        ``missing``: letters no file of the font has yet."""
        if not _is_font(path):
            raise ValueError("game font path required")
        project, files = self._start(copy_id, token, title)
        raw = self._read(Path(picked), MAX_FNT)
        try:
            font = read_font(raw)
        except ValueError as error:
            raise Refused("bad_font", Path(picked).name) from error
        stem, new, total = path[:-4], [], 0
        ids = sorted(font.pages)
        for number, page in enumerate(ids):
            name = font.pages[page]
            source = Path(picked).parent / name
            if not source.is_file():
                raise Refused("font_page_missing", name)
            if source.suffix.casefold() != ".tga":
                raise Refused("other_type", name)           # the game's own pages are all .tga
            content = self._read(source, MAX_FILE_BYTES)
            total += len(content)
            if total > MAX_COPY_BYTES:
                raise Refused("too_large", name)
            try:
                page_image(content)
            except ValueError as error:
                raise Refused("bad_font", name) from error
            new.append((f"{stem}_{number}.tga", content))
        order = {page: new[i][0].rpartition("/")[2] for i, page in enumerate(ids)}
        new.insert(0, (path, with_pages(raw, [order[p] for p in font.pages])))
        gone = self._pages_of(files, path) | {p.casefold() for p, _ in new}
        kept = {f.path.casefold(): f for f in files}
        out = [f for f in files if f.path.casefold() not in gone]
        for p, content in new:
            was = kept.get(p.casefold())
            out.append(WorkspaceFile(was.file_id, was.path, content, was.origin) if was else WorkspaceFile(uuid4(), p, content))
        if sum(len(f.content) for f in out) > MAX_COPY_BYTES:
            raise Refused("too_large", path)
        lost = "".join(sorted(set(needed) - font.letters))
        return self._change("REPLACE", project, path, out, face=font.face, letters=len(font.letters), lost=lost,
            filled=len(font.letters & set(missing)),
            warnings=(("LOST_LETTERS",) if lost else ()) + ("LOAD_UNKNOWN", "RIGHTS"))

    def check_reset(self, copy_id, token, path):
        """Take the copy's font and its pages out, so the game's own is used."""
        project, files = self._start(copy_id, token, "")
        gone = self._pages_of(files, path)
        out = [f for f in files if f.path.casefold() not in gone]
        if len(out) == len(files):
            raise Refused("no_font_in_book", path)
        if not out:
            raise Refused("last_file")
        return self._change("RESET", project, path, out)

    def apply(self, change):
        """approved_write: store exactly what the check returned. Returns the SavedCopyView."""
        if change.token is None:
            return self._resources.create(change.copy_id, change.files)
        return self._resources.store_files(change.copy_id, change.token, change.files)

    @staticmethod
    def _pages_of(files, path):
        """The font file in the copy and the pages only it names."""
        named, own = {}, set()
        for f in files:
            if _is_font(f.path):
                try:
                    pages = {"fonts/" + p.casefold() for p in read_font(f.content).pages.values()}
                except ValueError:
                    pages = set()
                named[f.path.casefold()] = pages
        if path.casefold() in named:
            own = named.pop(path.casefold()) - set().union(*named.values()) | {path.casefold()}
        return own

    @staticmethod
    def _read(path, limit):
        try:
            if path.stat().st_size > limit:
                raise Refused("too_large", path.name)
            return path.read_bytes()
        except OSError as error:
            raise Refused("unreadable", path.name) from error

    def _start(self, copy_id, token, title):
        if copy_id is None:
            return None, SavedBookService(self._resources).check_new(title).files
        project = self._resources.load(copy_id)
        if self._resources.token_of(project) != token:
            raise Refused("changed")
        return project, project.files

    def _change(self, action, project, path, files, **found):
        try:
            files = validated_files(files)
        except ValueError as error:
            raise Refused("bad_path", path) from error
        return FontCheck(action, path, project.workspace_id if project else uuid4(),
            self._resources.token_of(project) if project else None, files=files, **found)
