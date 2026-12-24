"""Numbers this process can read about itself, standard library only. None = this system gives no such number."""
import os
import platform
import sys
import time


def _windows(function, structure, fill, field):
    """One documented Win32 query for the current process or computer."""
    import ctypes
    held = structure()
    if fill:
        held.cb = ctypes.sizeof(held)
    return getattr(held, field) if function(held, ctypes) else None


def _memory_counters(field):
    import ctypes
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", wintypes.DWORD), ("faults", wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in
            ("peak", "now", "paged_peak", "paged", "nonpaged_peak", "nonpaged", "pagefile", "pagefile_peak")]
    kernel = ctypes.WinDLL("kernel32")
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    query = kernel.K32GetProcessMemoryInfo
    query.argtypes, query.restype = (wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD), wintypes.BOOL
    return _windows(lambda held, c: query(kernel.GetCurrentProcess(), c.byref(held), held.cb), Counters, True, field)


def _statm():
    with open("/proc/self/statm", encoding="ascii") as f:
        return int(f.read().split()[1]) * os.sysconf("SC_PAGE_SIZE")


def _mach_memory():
    """Resident size from the documented task_info call of macOS (MACH_TASK_BASIC_INFO)."""
    import ctypes

    class Info(ctypes.Structure):
        _fields_ = [("virtual", ctypes.c_uint64), ("now", ctypes.c_uint64), ("peak", ctypes.c_uint64), ("rest", ctypes.c_int32 * 6)]
    system, held = ctypes.CDLL(None), Info()
    count = ctypes.c_uint32(ctypes.sizeof(held) // 4)
    system.task_info.argtypes = (ctypes.c_uint32, ctypes.c_uint32, ctypes.POINTER(Info), ctypes.POINTER(ctypes.c_uint32))
    task = ctypes.c_uint32.in_dll(system, "mach_task_self_")
    return held.now if system.task_info(task, 20, ctypes.byref(held), ctypes.byref(count)) == 0 else None


def _quiet(function):
    try:
        return function()
    except (OSError, ValueError, AttributeError, ImportError, IndexError):
        return None


def memory_bytes():
    """Memory this process holds right now."""
    if sys.platform == "win32":
        return _quiet(lambda: _memory_counters("now"))
    if sys.platform == "darwin":
        return _quiet(_mach_memory)
    return _quiet(_statm) if sys.platform.startswith("linux") else None


def read_bytes():
    """Bytes this process has asked the system to read since it started."""
    def windows():
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [(n, ctypes.c_ulonglong) for n in ("reads", "writes", "others", "read", "written", "other")]
        kernel = ctypes.WinDLL("kernel32")
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        query = kernel.GetProcessIoCounters
        query.argtypes, query.restype = (wintypes.HANDLE, ctypes.POINTER(Counters)), wintypes.BOOL
        return _windows(lambda held, c: query(kernel.GetCurrentProcess(), c.byref(held)), Counters, False, "read")

    def linux():
        with open("/proc/self/io", encoding="ascii") as f:
            return int(dict(line.split(": ") for line in f.read().splitlines())["rchar"])
    if sys.platform == "win32":
        return _quiet(windows)
    return _quiet(linux) if sys.platform.startswith("linux") else None


def total_memory():
    def windows():
        import ctypes

        class Status(ctypes.Structure):
            _fields_ = [("cb", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in
                ("total", "free", "page_total", "page_free", "virtual_total", "virtual_free", "extended")]
        query = ctypes.WinDLL("kernel32").GlobalMemoryStatusEx
        return _windows(lambda held, c: query(c.byref(held)), Status, True, "total")
    return _quiet(windows if sys.platform == "win32" else lambda: os.sysconf("SC_PAGE_SIZE") * os.sysconf("SC_PHYS_PAGES"))


def cpu_seconds():
    return time.process_time()


def environment():
    """The computer and versions. No computer name, user name or path."""
    from importlib.metadata import PackageNotFoundError, version
    try:
        program = version("dd-viewer")
    except PackageNotFoundError:
        program = ""
    total = total_memory()
    return {"os": f"{platform.system()} {platform.release()}".strip(), "os_build": platform.version(), "machine": platform.machine(),
        "processor": platform.processor() or platform.machine(), "cores": str(os.cpu_count() or ""), "memory": "" if total is None else str(total),
        "python": platform.python_version(), "program": program}
