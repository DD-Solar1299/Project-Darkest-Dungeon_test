"""Program-language file: the user's own wording for the program's screens. Pure, text only.

One file holds one program language. Every entry carries the English original beside the wording, so the
file can be handed to a translator or an AI as it is. A wording is used only when the program knows its key
and it keeps the original's ``{name}`` fields; anything else is reported and left out.
"""
from dataclasses import dataclass
import re
from string import Formatter

FORMAT = "dd-viewer-words"
VERSION = 1
MAX_WORDS = 20000
MAX_TEXT = 4000
MAX_FILE_BYTES = 8 * 1024 * 1024
UNKNOWN, FIELDS, TEXT = "unknown", "fields", "text"
_BRACES = re.compile(r"\{[^{}]*\}|[{}]")


class WordsError(ValueError):
    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _fields(text):
    try:
        return sorted({(name, spec, conversion) for _, name, spec, conversion in Formatter().parse(text)
                       if name is not None}, key=repr)
    except ValueError:
        return None


def word_problem(text, english):
    """None when ``text`` may replace ``english``; else a reason."""
    if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
        return TEXT
    if any(not (c.isprintable() or c == "\n") for c in text):
        return TEXT
    if _fields(text) != _fields(english) or set(_BRACES.findall(text)) != set(_BRACES.findall(english)):
        return FIELDS
    return None


@dataclass(frozen=True, slots=True)
class WordsFile:
    language: str
    words: dict                     # key -> text, only usable entries
    skipped: tuple = ()             # (key, reason)
    empty: int = 0                  # entries still waiting for a translation


def words_json(language, words, english):
    return {"format": FORMAT, "version": VERSION, "language": language,
            "words": {key: {"english": english[key], "text": text} for key, text in words.items()}}


def parse_words(data, english, languages):
    """WordsFile. Raises WordsError when the file as a whole is not a program-language file."""
    if not isinstance(data, dict) or data.get("format") != FORMAT or not isinstance(data.get("words"), dict):
        raise WordsError("format")
    if type(data.get("version")) is not int or data["version"] != VERSION:
        raise WordsError("version")
    if data.get("language") not in languages:
        raise WordsError("language")
    if len(data["words"]) > MAX_WORDS:
        raise WordsError("format")
    words, skipped, empty = {}, [], 0
    for key, entry in data["words"].items():
        text = entry.get("text") if isinstance(entry, dict) else entry      # "key": "text" is fine too
        if text == "":
            empty += 1
        elif key not in english:
            skipped.append((key, UNKNOWN))
        elif (reason := word_problem(text, english[key])) is not None:
            skipped.append((key, reason))
        else:
            words[key] = text
    return WordsFile(data["language"], words, tuple(skipped), empty)
