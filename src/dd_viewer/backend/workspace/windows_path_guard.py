"""I08 nonactivated Windows existing-path observation/guard candidate.

No creation, writes, deletion, storage authority or runtime wiring.
The optional coordination lock is isolated and grants no write permission.
Only trusted internal callers in isolated tests; observations are not approvals.
Full path and component handles are held and rechecked, not a proof that a
future pathname-based mutation is safe. Never use this to authorize a write.
"""
from contextlib import ExitStack, contextmanager
import ctypes as C
from ctypes import wintypes as W
from dataclasses import dataclass, field
import hashlib
import ntpath
import re
import sys

from dd_viewer.shared.models.file_ref import _relative_path


class PathSafetyError(ValueError):
    """Redacted reason; no external path in the error text."""

    def __init__(self, reason, winerror=None):
        self.reason = reason
        self.winerror = winerror
        super().__init__(reason if winerror is None else f"{reason} (winerror={winerror})")


def _relative_parts(path):
    if type(path) is not str or not _relative_path(path) or ntpath.isreserved(path):
        raise PathSafetyError("unsafe_relative_path")
    return tuple(path.split("/"))


def _absolute_parts(path):
    # Validate raw text before any Path normalization can remove dot segments.
    if (type(path) is not str or len(path) > 259
            or re.fullmatch(r"[A-Za-z]:\\.+", path) is None or "/" in path):
        raise PathSafetyError("explicit_local_drive_path_required")
    return (path[:3].upper(), *_relative_parts(path[3:].replace("\\", "/")))


def _paths(parts):
    return tuple(parts[0] + "\\".join(parts[1:i]) for i in range(1, len(parts)+1))


@dataclass(frozen=True, slots=True)
class NativeIdentity:
    volume: int
    file_id: bytes


@dataclass(frozen=True, slots=True)
class Component:
    identity: NativeIdentity
    directory: bool
    links: int


@dataclass(frozen=True, slots=True)
class RootObservation:
    path: str = field(repr=False)
    components: tuple[Component, ...]


@dataclass(frozen=True, slots=True)
class ExistingPathObservation:
    root: RootObservation
    relative: str = field(repr=False)
    components: tuple[Component, ...]
    protected: tuple[RootObservation, ...] = field(repr=False)

    @property
    def write_allowed(self):
        return False


# Candidate resource bound, not a product-wide file size policy.
_MAX_CONTENT_BYTES = 64 * 1024 * 1024


@dataclass(frozen=True, slots=True)
class ExistingContentObservation:
    path: ExistingPathObservation
    size: int
    sha256: str

    @property
    def write_allowed(self):
        return False


class _FileInfo(C.Structure):
    _fields_ = [
        ("attributes", W.DWORD), ("creation", W.FILETIME),
        ("access", W.FILETIME), ("write", W.FILETIME),
        ("volume_serial", W.DWORD), ("size_hi", W.DWORD), ("size_lo", W.DWORD),
        ("links", W.DWORD), ("index_hi", W.DWORD), ("index_lo", W.DWORD),
    ]


class _FileIdInfo(C.Structure):
    _fields_ = [("volume", C.c_uint64), ("file_id", C.c_ubyte * 16)]


class _Overlapped(C.Structure):
    _fields_ = [
        ("internal", C.c_size_t), ("internal_high", C.c_size_t),
        ("offset", W.DWORD), ("offset_high", W.DWORD), ("event", W.HANDLE),
    ]


class _Native:
    def __init__(self):
        if sys.platform != "win32":
            raise PathSafetyError("windows_required")
        k = self.k = C.WinDLL("kernel32", use_last_error=True)
        k.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, W.LPVOID, W.DWORD, W.DWORD, W.HANDLE]
        k.CreateFileW.restype = W.HANDLE
        k.CloseHandle.argtypes = [W.HANDLE]
        k.CloseHandle.restype = W.BOOL
        k.GetDriveTypeW.argtypes = [W.LPCWSTR]
        k.GetDriveTypeW.restype = W.UINT
        k.GetFileInformationByHandle.argtypes = [W.HANDLE, C.POINTER(_FileInfo)]
        k.GetFileInformationByHandle.restype = W.BOOL
        k.GetFileInformationByHandleEx.argtypes = [W.HANDLE, C.c_int, W.LPVOID, W.DWORD]
        k.GetFileInformationByHandleEx.restype = W.BOOL
        k.GetVolumeInformationByHandleW.argtypes = [W.HANDLE, W.LPWSTR, W.DWORD,
            C.POINTER(W.DWORD), C.POINTER(W.DWORD), C.POINTER(W.DWORD), W.LPWSTR, W.DWORD]
        k.GetVolumeInformationByHandleW.restype = W.BOOL
        k.GetFinalPathNameByHandleW.argtypes = [W.HANDLE, W.LPWSTR, W.DWORD, W.DWORD]
        k.GetFinalPathNameByHandleW.restype = W.DWORD
        k.GetFileType.argtypes = [W.HANDLE]
        k.GetFileType.restype = W.DWORD
        k.ReadFile.argtypes = [W.HANDLE, W.LPVOID, W.DWORD, C.POINTER(W.DWORD), W.LPVOID]
        k.ReadFile.restype = W.BOOL
        k.SetFilePointerEx.argtypes = [W.HANDLE, C.c_int64, C.POINTER(C.c_int64), W.DWORD]
        k.SetFilePointerEx.restype = W.BOOL
        k.LockFileEx.argtypes = [W.HANDLE, W.DWORD, W.DWORD, W.DWORD, W.DWORD,
                                 C.POINTER(_Overlapped)]
        k.LockFileEx.restype = W.BOOL
        k.UnlockFileEx.argtypes = [W.HANDLE, W.DWORD, W.DWORD, W.DWORD,
                                   C.POINTER(_Overlapped)]
        k.UnlockFileEx.restype = W.BOOL

    @contextmanager
    def coordination_lock(self, handle, *, exclusive):
        # Fixed byte zero on a pre-existing coordination file.
        # The synchronous GENERIC_READ handle supports either lock mode.
        # Fail immediately: no hidden retry, lock-file replacement or deletion.
        ov = _Overlapped()
        if not self.k.LockFileEx(handle, 1 | (2 if exclusive else 0),
                                 0, 1, 0, C.byref(ov)):
            err = C.get_last_error()
            raise PathSafetyError(
                "coordination_busy" if err == 33 else "coordination_lock_failed", err)
        try:
            yield
        finally:
            if not self.k.UnlockFileEx(handle, 0, 1, 0, C.byref(ov)):
                raise PathSafetyError("coordination_unlock_failed", C.get_last_error())

    def fixed_drive(self, path):
        if self.k.GetDriveTypeW(path) != 3:  # DRIVE_FIXED
            raise PathSafetyError("fixed_local_drive_required")

    def ntfs(self, handle):
        fs = C.create_unicode_buffer(64)
        if not self.k.GetVolumeInformationByHandleW(handle, None, 0, None, None, None, fs, len(fs)):
            raise PathSafetyError("volume_information_unavailable", C.get_last_error())
        if fs.value.upper() != "NTFS":
            raise PathSafetyError("ntfs_required")

    @contextmanager
    def open(self, path, *, anchor=False):
        # OPEN_EXISTING, GENERIC_READ only, BACKUP_SEMANTICS and OPEN_REPARSE_POINT.
        # Retain non-anchor component handles without write/delete sharing.
        # This conservative sharing restriction may deny benign operations.
        handle = self.k.CreateFileW(path, 0x80000000, 7 if anchor else 1, None,
                                    3, 0x02000000 | 0x00200000, None)
        if handle in (None, C.c_void_p(-1).value):
            raise PathSafetyError("handle_open_failed", C.get_last_error())
        try:
            yield handle
        finally:
            if not self.k.CloseHandle(handle):
                raise PathSafetyError("handle_close_failed", C.get_last_error())

    def content_stamp(self, handle):
        info = _FileInfo()
        if not self.k.GetFileInformationByHandle(handle, C.byref(info)):
            raise PathSafetyError("file_information_unavailable", C.get_last_error())
        return ((info.size_hi << 32) | info.size_lo,
                info.write.dwHighDateTime, info.write.dwLowDateTime)

    def digest(self, handle, limit):
        before = self.content_stamp(handle)
        if before[0] > limit:
            raise PathSafetyError("content_limit_exceeded")
        if not self.k.SetFilePointerEx(handle, 0, None, 0):
            raise PathSafetyError("content_seek_failed", C.get_last_error())
        digest = hashlib.sha256()
        buf = C.create_string_buffer(65536)
        total = 0
        while True:
            count = W.DWORD()
            # Read at most one byte beyond the permitted limit to detect growth.
            amount = min(len(buf), limit - total + 1)
            if not self.k.ReadFile(handle, buf, amount, C.byref(count), None):
                raise PathSafetyError("content_read_failed", C.get_last_error())
            if count.value == 0:
                break
            total += count.value
            if total > limit:
                raise PathSafetyError("content_limit_exceeded")
            digest.update(buf.raw[:count.value])
        if self.content_stamp(handle) != before or total != before[0]:
            raise PathSafetyError("content_changed_during_read")
        return total, digest.hexdigest()

    def component(self, handle, path, *, directory):
        if self.k.GetFileType(handle) != 1:  # FILE_TYPE_DISK
            raise PathSafetyError("disk_object_required")
        info = _FileInfo()
        if not self.k.GetFileInformationByHandle(handle, C.byref(info)):
            raise PathSafetyError("file_information_unavailable", C.get_last_error())
        if info.attributes & 0x400:
            raise PathSafetyError("reparse_point")
        if bool(info.attributes & 0x10) != directory:
            raise PathSafetyError("unexpected_object_type")
        if not directory and info.links != 1:
            raise PathSafetyError("aliased_file")
        fid = _FileIdInfo()
        # FileIdInfo = 18, FILE_ID_INFO: 64-bit volume serial + 128-bit ID.
        if not self.k.GetFileInformationByHandleEx(handle, 18, C.byref(fid), C.sizeof(fid)):
            raise PathSafetyError("file_identity_unavailable", C.get_last_error())
        if not any(fid.file_id):
            raise PathSafetyError("file_identity_unavailable")
        name = C.create_unicode_buffer(32768)
        count = self.k.GetFinalPathNameByHandleW(handle, name, len(name), 0)
        if not count or count >= len(name):
            raise PathSafetyError("final_path_unavailable", C.get_last_error())
        # Default normalized DOS volume name. Reject redirected/short-name
        # aliases rather than converting them into a new trusted root.
        if not name.value.startswith("\\\\?\\") or name.value[4:].casefold() != path.casefold():
            raise PathSafetyError("canonical_path_mismatch")
        return Component(NativeIdentity(fid.volume, bytes(fid.file_id)), directory,
                         0 if directory else info.links)


class _Chain:
    def __init__(self, native, stack, parts, *, directory):
        self.native = native
        self.paths = _paths(parts)
        self.directory = directory
        native.fixed_drive(self.paths[0])
        self.handles = []
        rows = []
        for index, path in enumerate(self.paths):
            handle = stack.enter_context(native.open(path, anchor=index == 0))
            self.handles.append(handle)
            if index == 0:
                native.ntfs(handle)
            row = native.component(handle, path, directory=directory or index < len(self.paths)-1)
            if rows and row.identity.volume != rows[0].identity.volume:
                raise PathSafetyError("volume_changed")
            rows.append(row)
        self.components = tuple(rows)

    def verify(self):
        self.native.fixed_drive(self.paths[0])
        # Check held objects AND the corresponding currently named objects.
        # Reopen one component at a time while all original handles remain held.
        for index, (path, handle, before) in enumerate(zip(self.paths, self.handles, self.components)):
            if self.native.component(handle, path, directory=before.directory) != before:
                raise PathSafetyError("held_identity_changed")
            with self.native.open(path, anchor=index == 0) as reopened:
                if self.native.component(reopened, path, directory=before.directory) != before:
                    raise PathSafetyError("reopened_identity_changed")


def observe_root(path):
    """Capture existing local directory identity, not authorization."""
    parts = _absolute_parts(path)
    with ExitStack() as stack:
        chain = _Chain(_Native(), stack, parts, directory=True)
        chain.verify()
        return RootObservation(path, chain.components)


def _require_root(root):
    if type(root) is not RootObservation:
        raise PathSafetyError("exact_root_observation_required")
    parts = _absolute_parts(root.path)
    if type(root.components) is not tuple or len(root.components) != len(parts):
        raise PathSafetyError("invalid_root_observation")
    return parts


class _HeldObservation:
    def __init__(self, observation, chains):
        self.observation = observation
        self._chains = chains

    def verify(self):
        if self._chains is None:
            raise PathSafetyError("observation_closed")
        for chain in self._chains:
            chain.verify()
        return self.observation


@contextmanager
def guard_existing(root, relative, *, protected, expected=None):
    """Hold and recheck existing regular-file path, root and protected roots.

    Protected inventory completeness is a trusted caller responsibility.
    Never returns raw handles or a permission token. No absent-target creation,
    lease, content hash, or mutation is supported by this candidate.
    """
    parts = _require_root(root)
    suffix = _relative_parts(relative)
    if len(_paths(parts + suffix)[-1]) > 259:
        raise PathSafetyError("path_length_limit")
    if type(protected) is not tuple or not 1 <= len(protected) <= 32:
        raise PathSafetyError("protected_root_inventory_required")
    protected_parts = tuple(_require_root(p) for p in protected)
    if expected is not None and type(expected) is not ExistingPathObservation:
        raise PathSafetyError("exact_path_observation_required")
    native = _Native()
    with ExitStack() as stack:
        target = _Chain(native, stack, parts + suffix, directory=False)
        if target.components[:len(parts)] != root.components:
            raise PathSafetyError("workspace_root_changed")
        others = []
        for entry, path_parts in zip(protected, protected_parts):
            chain = _Chain(native, stack, path_parts, directory=True)
            if chain.components != entry.components:
                raise PathSafetyError("protected_root_changed")
            # Physical ancestor comparison rejects either nesting direction.
            if (entry.components[-1].identity in {c.identity for c in root.components}
                    or root.components[-1].identity in {c.identity for c in entry.components}):
                raise PathSafetyError("protected_root_overlap")
            others.append(chain)
        observation = ExistingPathObservation(root, relative, target.components, protected)
        if expected is not None and observation != expected:
            raise PathSafetyError("path_observation_changed")
        held = _HeldObservation(observation, (target, *others))
        try:
            held.verify()
            yield held
            held.verify()
        finally:
            held._chains = None


@contextmanager
def hold_coordination(root, relative, *, protected, expected, exclusive):
    """Isolated coarse reader/writer coordination candidate, not a revision lease.

    Caller must supply a previously captured exact identity of the dedicated
    existing coordination file. No handle, capability, approval, pointer read,
    content read, mutation, GC or durable-store integration is exposed.
    """
    if type(exclusive) is not bool:
        raise PathSafetyError("exact_coordination_mode_required")
    if type(expected) is not ExistingPathObservation:
        raise PathSafetyError("exact_coordination_observation_required")
    with guard_existing(root, relative, protected=protected, expected=expected) as held:
        target = held._chains[0]
        # Use the already-held, validated leaf handle, never reopen by pathname
        # to lock a possibly different object.
        with target.native.coordination_lock(target.handles[-1], exclusive=exclusive):
            held.verify()
            yield held.observation
            held.verify()


def observe_existing_content(root, relative, *, protected, expected_path,
                             expected_content=None, max_bytes=_MAX_CONTENT_BYTES):
    """Bounded SHA-256 observation of the exact held existing regular file.

    No path-based reopen for reading, no file bytes returned, no write grant.
    Two reads and surrounding identity/stamp checks detect observed changes;
    they cannot establish immunity to mapped writers or all concurrent races.
    A future transaction must recheck evidence at the actual effect boundary.
    """
    if type(max_bytes) is not int or not 0 <= max_bytes <= _MAX_CONTENT_BYTES:
        raise PathSafetyError("invalid_content_limit")
    if type(expected_path) is not ExistingPathObservation:
        raise PathSafetyError("exact_path_observation_required")
    if expected_content is not None and type(expected_content) is not ExistingContentObservation:
        raise PathSafetyError("exact_content_observation_required")
    if expected_content is not None and expected_content.path != expected_path:
        raise PathSafetyError("content_path_mismatch")
    with guard_existing(root, relative, protected=protected, expected=expected_path) as held:
        target = held._chains[0]
        native, handle = target.native, target.handles[-1]
        stamp = native.content_stamp(handle)
        first = native.digest(handle, max_bytes)
        held.verify()
        second = native.digest(handle, max_bytes)
        held.verify()
        if first != second or native.content_stamp(handle) != stamp:
            raise PathSafetyError("content_changed_during_read")
        result = ExistingContentObservation(held.observation, *first)
        if expected_content is not None and result != expected_content:
            raise PathSafetyError("content_observation_changed")
        return result
