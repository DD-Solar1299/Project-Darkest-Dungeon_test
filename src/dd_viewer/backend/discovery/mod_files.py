"""Read-only file view of one registered mod or the original game for the mod manager.

Independent of the search index on purpose: the index refuses a whole source when one of its
files does not parse, and those are exactly the mods this tool has to explain. The walk lists
names and sizes only; bytes and digests are read on demand through the S01 read boundary.
"""
import os
import stat

from dd_viewer.backend.io_readonly import checked_path, digest_checked, read_scope, under
from dd_viewer.shared.models.file_ref import FileRef

MAX_FILES = 200_000
MAX_TEXT_BYTES = 16 * 1024 * 1024
MAX_PROGRAM_BYTES = 64 * 1024 * 1024               # Darkest.exe and DLLs, read as bytes only
MAX_DIGESTS = 200_000


class ModFiles:
    def __init__(self, scope, files, problems, digests):
        self.scope, self.id, self.folder = scope, scope.ref.source_id, scope.root.name
        self.files = files                           # lower-case path -> (path, size, mtime); Windows ignores case
        self.problems = problems                     # paths that could not be listed or read
        self._digests = digests

    def path(self, key):
        return self.files[key][0]

    def raw(self, key, max_bytes=MAX_TEXT_BYTES):
        """Bytes of one file, or None when it cannot be read safely."""
        path = self.path(key)
        try:
            return read_scope(self.scope, FileRef(path, source=self.scope.ref.source_type, source_id=self.id),
                              max_bytes=max_bytes)
        except (OSError, ValueError):
            self.problems[path] = None
            return None

    def digest(self, key):
        """SHA-256, remembered while size and time stay the same. Unreadable files never compare equal."""
        path, size, mtime = self.files[key]
        cached = (self.id, path, size, mtime)
        if cached not in self._digests:
            try:
                value = digest_checked(self.scope.root, path)[0]
            except (OSError, ValueError):
                self.problems[path] = None
                return f"unreadable:{self.id}:{path}"
            if len(self._digests) >= MAX_DIGESTS:
                self._digests.clear()
            self._digests[cached] = value
        return self._digests[cached]


class ModFileReader:
    """Owned by the worker session; keeps digests between checks so that reordering is quick."""

    def __init__(self):
        self._digests = {}

    def open(self, scope, *, cancelled=lambda: False):
        """List one source, or None when its folder is missing, replaced or unsafe."""
        try:
            root = checked_path(scope.root, directory=True)
            info = root.lstat()
        except (OSError, ValueError):
            return None
        if scope.root_identity is not None and scope.root_identity != (info.st_dev, info.st_ino):
            return None
        excluded = tuple(x.casefold() for x in scope.exclusions)
        files, problems, stack = {}, {}, [""]
        while stack:
            if cancelled():
                raise InterruptedError("cancelled")
            prefix = stack.pop()
            try:
                with os.scandir(under(root, prefix, directory=True) if prefix else root) as children:
                    rows = sorted(((c.name, c.stat(follow_symlinks=False)) for c in children), key=lambda r: (r[0].casefold(), r[0]))
            except (OSError, ValueError):
                problems[prefix or "/"] = None
                continue
            for name, st in rows:
                path = f"{prefix}/{name}" if prefix else name
                key = path.casefold()
                if key in excluded:
                    continue
                if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & 0x400:
                    problems[path] = None            # links are never followed
                elif stat.S_ISDIR(st.st_mode):
                    stack.append(path)
                elif key not in files:
                    files[key] = (path, st.st_size, st.st_mtime_ns)
                    if len(files) > MAX_FILES:
                        return None
        return ModFiles(scope, files, problems, self._digests)
