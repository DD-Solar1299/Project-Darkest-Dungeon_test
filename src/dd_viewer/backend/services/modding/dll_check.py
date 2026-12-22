"""Does a DLL mod still fit the registered Darkest.exe? Static guess from bytes: nothing is loaded or run.

DLL mods made for the shared ``winmm.dll`` loader carry one 32-byte record per game function they
rely on (address, length, anchor, pointers to the expected bytes and their mask). The mod refuses
to start when a function is missing, which is what a game update causes. Some of these DLLs have
no records and compare the SHA-256 of the whole program instead. Layout and evidence:
docs/architecture/MOD-MANAGER-20261222.md. DDModLoader mods have neither and are never judged.
"""
import re
import struct

_RECORD = struct.Struct("<IIIIQQ")
_AMD64 = 0x8664
_MAX_IMAGE = 128 * 1024 * 1024
# Libraries the game's own tools ship with; mods carry them as leftovers of localization.exe.
HELPER_DLL = re.compile(r"(^|/)(sdl2(_d)?|fmod(studio)?(l|64|l64)?|glew32|steam_api(64)?|msvc[pr]\d+|vccorlib\d+|vcruntime\w+|libcurl|libeay32|ssleay32)\.dll$")
# Darkest.exe builds that known DLL mods demand by SHA-256.
KNOWN_BUILDS = (bytes.fromhex("4d78fbfaa65b7d002d2208d02da809200f4a5723119521180e30100d6f1a75f2"),)


def _image(raw):
    """(image base, sections, bytes laid out by address) of a 64-bit PE file, or None."""
    try:
        if raw[:2] != b"MZ":
            return None
        pe = struct.unpack_from("<I", raw, 0x3C)[0]
        signature, machine, count, optional = struct.unpack_from("<4sHH12xH", raw, pe)
        if signature != b"PE\0\0" or machine != _AMD64 or not count:
            return None
        base = struct.unpack_from("<Q", raw, pe + 24 + 24)[0]
        size = struct.unpack_from("<I", raw, pe + 24 + 56)[0]
        if size > _MAX_IMAGE:
            return None
        image, sections = bytearray(size), []
        for n in range(count):
            name, virtual, at, stored, offset = struct.unpack_from("<8sIIII", raw, pe + 24 + optional + 40 * n)
            data = raw[offset:offset + min(stored, max(0, size - at))]
            image[at:at + len(data)] = data
            sections.append((name.rstrip(b"\0"), at, min(at + (virtual or stored), size)))
        return base, sections, bytes(image)
    except struct.error:
        return None


def _runs(mask):
    """(start, end) of every stretch that must match; masked bytes are addresses that move."""
    return [m.span() for m in re.finditer(rb"[^\0]+", mask)]


def contracts(image):
    """{address: (expected bytes, stretches that must match)} of the game functions a DLL needs."""
    base, sections, data = image
    found = {}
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
                    found.setdefault(rva, (data[pattern:pattern + length], _runs(bits)))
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


def outdated(raw, game):
    """Why the DLL probably refuses this game, as language-neutral text; None when nothing says so."""
    image = _image(raw) if raw else None
    if image is None:
        return None
    needed = contracts(image)
    if needed:
        missing = sum(not _present(game.text, game.first, rva, *need) for rva, need in needed.items())
        return f"{missing}/{len(needed)}" if missing else None
    if bytes.fromhex(game.sha256) in raw:
        return None
    return next((f"Darkest.exe ≠ {build.hex()[:8]}…" for build in KNOWN_BUILDS if build in raw), None)
