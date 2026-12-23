"""The user's own word list for translating: how a word or name is always translated.

``fixed`` words are the ones the user wants kept everywhere (CL-06 of SDD-V2-LOC-001); the others are
suggestions. The list belongs to the user, not to one book, and never goes into an exported mod.
"""
from collections import defaultdict
from dataclasses import dataclass
import re

MAX_TERMS = 20_000
MAX_WORD = 200
MAX_NOTE = 500
NAMES_SCOPE = "resource.official_names"
CHECK_SCOPE = "resource.term_check"
MAX_FOUND = 1000

_WORD = re.compile(r"\w+")
_MARK = re.compile(r"\{[^{}\r\n]*\}")
_NO_SPACES = ("schinese", "tchinese", "japanese")
_ENDINGS = (*_NO_SPACES, "koreana")         # particles follow a word without a space


@dataclass(frozen=True, slots=True)
class Term:
    reference: str                          # language of ``source``
    language: str                           # language of ``target``
    source: str
    target: str
    fixed: bool = False
    note: str = ""

    def __post_init__(self):
        for name in ("reference", "language", "source", "target", "note"):
            value = getattr(self, name)
            if not isinstance(value, str) or len(value) > (MAX_NOTE if name == "note" else MAX_WORD) or "\n" in value:
                raise ValueError(name)
        if not self.source.strip() or not self.target.strip() or not self.reference or not self.language:
            raise ValueError("empty term")

    @property
    def key(self):
        return self.reference.casefold(), self.language.casefold(), self.source.casefold()


@dataclass(frozen=True, slots=True)
class OfficialNames:
    terms: tuple[Term, ...]
    several: int                            # names left out because the game translates them in several ways
    index_revision: int


@dataclass(frozen=True, slots=True)
class TermMismatch:
    source_label: str
    key: str
    source_text: str
    target_text: str
    term: Term


@dataclass(frozen=True, slots=True)
class TermCheck:
    rows: tuple[TermMismatch, ...]
    total: int
    texts: int                              # translated texts that were looked at
    index_revision: int


def plain(text):
    """The text without colour marks, so a word split by one is still found."""
    return _MARK.sub("", text)


class TermFinder:
    """Finds the words of one language pair in a text; the longest one at a place wins."""

    def __init__(self, terms, reference):
        self._reference = reference.casefold()
        self._by_start = defaultdict(list)
        for term in sorted(terms, key=lambda t: -len(t.source)):
            self._by_start[self._start(term.source.casefold().strip())].append(term)

    def _start(self, source):
        first = _WORD.match(source)
        return first[0] if first and self._reference not in _ENDINGS else source[:1]

    def find(self, text):
        text, out, at = plain(text).casefold(), [], 0
        spaced = self._reference not in _ENDINGS
        for m in re.finditer(r"\w+|[^\w\s]", text) if spaced else re.finditer(r"\S", text):
            if m.start() < at:
                continue
            for term in self._by_start.get(m[0], ()):
                word = term.source.casefold().strip()
                end = m.start() + len(word)
                if text.startswith(word, m.start()) and not (spaced and text[end - 1].isalnum() and text[end:end + 1].isalnum()):
                    out.append(term)
                    at = end
                    break
        return tuple(dict.fromkeys(out))

    def missing(self, text, translation):
        """Words of ``text`` whose translation is not in ``translation``."""
        have = plain(translation).casefold()
        return tuple(t for t in self.find(text) if t.target.casefold().strip() not in have)
