"""App-owned I11 persistence, using the existing bounded typed codecs.

SQLite transactions preserve the previous value on failure and compare exact bytes
across processes. This adapter grants no Workspace, Export or source write access.
Search history intentionally remains session-only, as in the existing I11 contract.
"""
import hashlib
import logging
import os
from pathlib import Path
import sqlite3
import stat
from contextlib import contextmanager

from dd_viewer.backend.settings.preferences import SessionPreferencesStorage
from dd_viewer.backend.settings.preferences_codec import encode_preferences, decode_preferences, MAX_BYTES
from dd_viewer.backend.settings.registration import RegistrationBytes, encode_registration, decode_registration
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.registration import RegistrationSnapshot


class AppPreferencesStorage(SessionPreferencesStorage):
    persistent = True

    def __init__(self, root, defaults):
        super().__init__(defaults)
        self.root = Path(root).absolute()
        # App composition supplies a dedicated application directory, never a source.
        for part in (self.root, *self.root.parents):
            if part.exists():
                st = part.lstat()
                if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400:
                    raise OSError('Application settings path must not contain links')
        self.root.mkdir(parents=True, exist_ok=True)
        root_stat=self.root.stat()
        self._root_identity=(root_stat.st_dev,root_stat.st_ino)
        self.path = self.root / 'preferences.sqlite3'
        self.marker = self.root / 'preferences.initialized'
        self._guard()
        initial = {'settings': self._settings, 'favorites': self._favorites,
                   'build_library': self._build_library, 'registered_relations': self._relations,
                   'comic_library': self._comic_library}
        fresh = not self.path.exists()
        if fresh and self.marker.exists():
            raise OSError('Previously initialized application settings are missing; restore the previous database')
        with self._connect(create=fresh) as db:
            if fresh:
                db.execute('CREATE TABLE collections (kind TEXT PRIMARY KEY, current BLOB NOT NULL, previous BLOB)')
                db.executemany('INSERT INTO collections VALUES (?, ?, NULL)',
                               [(k, encode_preferences(k, v)) for k, v in initial.items()] +
                               [('registration', encode_registration(RegistrationSnapshot(0, ())).raw)])
            # Never replace missing/corrupt existing collections with defaults.
            if db.execute('PRAGMA quick_check').fetchone() != ('ok',):
                raise OSError('Application settings integrity check failed')
            rows = dict(db.execute('SELECT kind, current FROM collections'))
        if set(rows) != set(initial) | {'registration'}:
            raise OSError('Application settings collections are incomplete')
        for kind in initial:
            decode_preferences(kind, rows[kind])
        decode_registration(self.load())
        expected_marker=b'DDViewer I11 app settings 1\n'
        if self.marker.exists():
            if self.marker.read_bytes()!=expected_marker:
                raise OSError('Application settings initialization marker is invalid')
        else:
            with self.marker.open('xb') as stream:
                stream.write(expected_marker);stream.flush();os.fsync(stream.fileno())

    def _guard(self):
        if hasattr(self,'_root_identity'):
            st=self.root.lstat()
            if (st.st_dev,st.st_ino)!=self._root_identity:
                raise OSError('Application settings directory changed')
        for path in (self.root, self.path,self.marker, *(Path(str(self.path)+suffix) for suffix in ('-journal','-wal','-shm'))):
            if path.exists():
                st = path.lstat()
                if stat.S_ISLNK(st.st_mode) or getattr(st, 'st_file_attributes', 0) & 0x400 or (path != self.root and st.st_nlink > 1):
                    raise OSError('Unsafe application settings path')

    @contextmanager
    def _connect(self,*,create=False):
        self._guard()
        db = sqlite3.connect(self.path.as_uri()+('?mode=rwc' if create else '?mode=rw'), timeout=2,uri=True)
        try:
            db.execute('PRAGMA synchronous=FULL')
            with db:
                yield db
        finally:
            db.close()

    def _raw(self, kind):
        try:
            with self._connect() as db:
                row = db.execute('SELECT current FROM collections WHERE kind=?', (kind,)).fetchone()
            if row is None or not isinstance(row[0], bytes) or len(row[0]) > MAX_BYTES:
                raise OSError('Missing or invalid application settings collection')
            return row[0]
        except sqlite3.Error as exc:
            raise OSError('Cannot read application settings') from exc

    def _cas(self, kind, expected, updated):
        try:
            with self._connect() as db:
                result = db.execute('UPDATE collections SET previous=current, current=? WHERE kind=? AND current=?',
                                    (updated, kind, expected))
                if result.rowcount != 1:
                    logging.getLogger('dd_viewer').warning('Preference save rejected: stale collection %s',kind)
                    raise ValueError('Settings changed in another window; reload before applying')
        except sqlite3.Error as exc:
            logging.getLogger('dd_viewer').exception('Preference save failed; previous collection retained')
            raise OSError('Cannot save application settings; previous settings preserved') from exc

    def _get(self, kind):
        return decode_preferences(kind, self._raw(kind))

    def _replace(self, kind, expected, updated):
        self._cas(kind, encode_preferences(kind, expected), encode_preferences(kind, updated))

    def settings(self): return self._get('settings')
    def favorites(self): return self._get('favorites')
    def build_library(self): return self._get('build_library')
    def registered_relations(self): return self._get('registered_relations')
    def comic_library(self): return self._get('comic_library')
    def replace_settings(self, expected, updated): self._replace('settings', expected, updated)
    def replace_favorites(self, expected, updated): self._replace('favorites', expected, updated)
    def replace_build_library(self, expected, updated): self._replace('build_library', expected, updated)
    def replace_registered_relations(self, expected, updated): self._replace('registered_relations', expected, updated)
    def replace_comic_library(self, expected, updated): self._replace('comic_library', expected, updated)

    def load(self):
        raw = self._raw('registration')
        return RegistrationBytes(raw, Fingerprint(hashlib.sha256(raw).hexdigest()))

    def compare_and_swap(self, expected, updated):
        prior = self.load()
        if prior.fingerprint != expected:
            raise ValueError('Stale registration')
        decode_registration(updated)
        self._cas('registration', prior.raw, updated.raw)
