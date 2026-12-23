"""Does a DLL mod still fit the registered Darkest.exe? Static guess from bytes: nothing is loaded or run.

DLL mods made for the shared ``winmm.dll`` loader carry one 32-byte record per game function they
rely on (address, length, anchor, pointers to the expected bytes and their mask). The mod refuses
to start when a function is missing, which is what a game update causes. Some of these DLLs have
no records and compare the SHA-256 of the whole program instead. Layout and evidence:
docs/architecture/MOD-MANAGER-20261222.md. DDModLoader mods have neither and are never judged.
"""
import re
import struct
from typing import NamedTuple

_RECORD = struct.Struct("<IIIIQQ")
_AMD64, _I386 = 0x8664, 0x14C
_MAX_IMAGE = 128 * 1024 * 1024
# Libraries the game's own tools ship with; mods carry them as leftovers of localization.exe.
HELPER_DLL = re.compile(r"(^|/)(sdl2(_d)?|fmod(studio)?(l|64|l64)?|glew32|steam_api(64)?|msvc[pr]\d+|vccorlib\d+|vcruntime\w+|libcurl|libeay32|ssleay32)\.dll$")
# Darkest.exe builds that known DLL mods demand by SHA-256.
KNOWN_BUILDS = (bytes.fromhex("4d78fbfaa65b7d002d2208d02da809200f4a5723119521180e30100d6f1a75f2"),)


class Section(NamedTuple):
    name: bytes
    at: int            # address in memory
    size: int          # size in memory
    offset: int        # position in the file
    stored: int        # size in the file
    flags: int


class Layout(NamedTuple):
    bits: int
    is_dll: bool
    base: int
    size: int          # size in memory
    headers: int       # size of the headers in the file
    directories: tuple  # (address, size) of the export, import, ... tables
    sections: tuple

    def position(self, rva):
        """Position in the file of an address, or None."""
        for s in self.sections:
            if s.at <= rva < s.at + s.stored:
                return s.offset + rva - s.at
        return None

    def section(self, position):
        return next((s for s in self.sections if s.offset <= position < s.offset + s.stored), None)


def layout(raw):
    """Where the parts of a 32- or 64-bit Windows program are; None when ``raw`` is not one."""
    try:
        if raw[:2] != b"MZ":
            return None
        pe = struct.unpack_from("<I", raw, 0x3C)[0]
        signature, machine, count, optional, flags = struct.unpack_from("<4sHH12xHH", raw, pe)
        if signature != b"PE\0\0" or machine not in (_AMD64, _I386) or not count:
            return None
        wide, top = machine == _AMD64, pe + 24
        base = struct.unpack_from("<Q", raw, top + 24)[0] if wide else struct.unpack_from("<I", raw, top + 28)[0]
        size, headers = struct.unpack_from("<II", raw, top + 56)
        first = 112 if wide else 96
        directories = tuple(struct.unpack_from("<II", raw, top + at) for at in range(first, min(optional, first + 128) - 7, 8))
        sections = []
        for n in range(count):
            name, virtual, at, stored, offset, kind = struct.unpack_from("<8sIIII12xI", raw, top + optional + 40 * n)
            sections.append(Section(name.rstrip(b"\0"), at, virtual or stored, offset, min(stored, max(0, len(raw) - offset)), kind))
        return Layout(64 if wide else 32, bool(flags & 0x2000), base, size, headers, directories, tuple(sections))
    except struct.error:
        return None


def _image(raw):
    """(image base, sections, bytes laid out by address) of a 64-bit PE file, or None."""
    parts = layout(raw)
    if parts is None or parts.bits != 64 or parts.size > _MAX_IMAGE:
        return None
    image, sections = bytearray(parts.size), []
    for s in parts.sections:
        data = raw[s.offset:s.offset + min(s.stored, max(0, parts.size - s.at))]
        image[s.at:s.at + len(data)] = data
        sections.append((s.name, s.at, min(s.at + s.size, parts.size)))
    return parts.base, sections, bytes(image)


def _runs(mask):
    """(start, end) of every stretch that must match; masked bytes are addresses that move."""
    return [m.span() for m in re.finditer(rb"[^\0]+", mask)]


def records(image):
    """(address in the game, length, address of the expected bytes, address of their mask) of every record."""
    base, sections, data = image
    for name, first, last in sections:
        if not name.startswith((b".rdata", b".data")):
            continue
        for shift in range(0, _RECORD.size, 8):
            start = first + shift
            block = data[start:start + max(0, last - start) // _RECORD.size * _RECORD.size]
            for rva, length, a_off, a_len, pattern, mask in _RECORD.iter_unpack(block):
                if not (0x1000 <= rva < 0xD00000 and 8 <= length < 0x8000 and a_len and a_off + a_len <= length):
                    continue
                pattern, mask = pattern - base, mask - base
                if min(pattern, mask) <= 0 or max(pattern, mask) + length > len(data):
                    continue
                bits = data[mask:mask + length]
                if set(bits) <= {0, 1, 255} and any(bits):
                    yield rva, length, pattern, mask


def contracts(image):
    """{address: (expected bytes, stretches that must match)} of the game functions a DLL needs."""
    data, found = image[2], {}
    for rva, length, pattern, mask in records(image):
        found.setdefault(rva, (data[pattern:pattern + length], _runs(data[mask:mask + length])))
    return found


def _present(text, first, rva, pattern, runs):
    def fits(at):
        return 0 <= at <= len(text) - len(pattern) and all(text[at + a:at + b] == pattern[a:b] for a, b in runs)
    if fits(rva - first):
        return True
    start, end = max(runs, key=lambda r: r[1] - r[0])
    at = text.find(pattern[start:end])
    while at >= 0:
        if fits(at - start):
            return True
        at = text.find(pattern[start:end], at + 1)
    return False


class GameProgram:
    """Code section and SHA-256 of one 64-bit Darkest.exe."""

    def __init__(self, first, text, sha256):
        self.first, self.text, self.sha256 = first, text, sha256

    @classmethod
    def read(cls, raw, sha256):
        image = _image(raw) if raw else None
        if image is None:
            return None
        _, first, last = image[1][0]
        return cls(first, image[2][first:last], sha256)


def missing(raw, game):
    """(addresses of the needed game functions that are gone, number needed); None without records."""
    image = _image(raw)
    needed = contracts(image) if image else {}
    if not needed:
        return None
    return [rva for rva, need in needed.items() if not _present(game.text, game.first, rva, *need)], len(needed)


def outdated(raw, game):
    """Why the DLL probably refuses this game, as language-neutral text; None when nothing says so."""
    if not raw or _image(raw) is None:
        return None
    needed = missing(raw, game)
    if needed:
        return f"{len(needed[0])}/{needed[1]}" if needed[0] else None
    if bytes.fromhex(game.sha256) in raw:
        return None
    return next((f"Darkest.exe ≠ {build.hex()[:8]}…" for build in KNOWN_BUILDS if build in raw), None)
