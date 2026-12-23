"""Translation by an outside AI: the request to copy and the answer to check.

The program calls no AI. A request holds only game texts, their ids, what each id means, the rules of
the tone guide that apply and the glossary words that occur. An answer is a list of candidates; the
person picks the ones to store.
"""
from dataclasses import dataclass
import json
import re

from dd_viewer.backend.localization.key_info import describe, explain, heroes_in
from dd_viewer.backend.services.common.translation import row_status
from dd_viewer.backend.services.texttools.guide import rules_for

MAX_ROWS = 40                                # quality drops and answers get cut with more
MAX_CHARACTERS = 12_000
MAX_REPLY = 400_000


@dataclass(frozen=True, slots=True)
class Ask:
    """One text to translate. ``texts``: every present text of a repeating id, to store them together."""
    key: str
    occurrence: int
    source: str
    current: str = ""
    texts: tuple = ()


@dataclass(frozen=True, slots=True)
class Candidate:
    number: int                              # position in the request, from 1
    text: str
    warnings: tuple = ()                     # TOKENS, SAME, EMPTY, or ("TERM", word, wanted)


@dataclass(frozen=True, slots=True)
class Reply:
    candidates: tuple
    missing: tuple                           # numbers without an answer
    dropped: int                             # answers that name no line of the request


def batches(asks):
    """The texts in portions of one request; the texts of one id stay together."""
    out, size = [[]], 0
    groups = {}
    for ask in asks:
        groups.setdefault(ask.key, []).append(ask)
    for group in groups.values():
        length = sum(len(a.source) + len(a.current) for a in group)
        if out[-1] and (len(out[-1]) + len(group) > MAX_ROWS or size + length > MAX_CHARACTERS):
            out.append([])
            size = 0
        out[-1] += group
        size += length
    return tuple(tuple(b) for b in out if b)


def used_terms(asks, terms):
    """The glossary entries whose word occurs in the texts. ``terms``: ((word, wanted, note), ...)."""
    text = "\n".join(a.source for a in asks).casefold()
    return tuple(t for t in terms if t[0] and re.search(rf"(?<!\w){re.escape(t[0].casefold())}", text))


def request_text(asks, guide, terms, words, *, reference, target, names=None):
    say = lambda key: words["alpha.texttools.ai." + key]
    heroes = heroes_in(a.key for a in asks)
    infos = [explain(a.key, heroes) for a in asks]
    out = [say("head").format(reference=say_language(words, reference), target=say_language(words, target)), "", say("rules")]
    if guide["common"]:
        out += ["", f"## {say('common')}", guide["common"]]
    rules = dict.fromkeys(rule for info in infos for rule in rules_for(guide, info))
    if rules:
        out += ["", f"## {say('tone')}"]
        out += [f"- {rule_name(words, part, name, names)}: {' '.join(rule.split())}" for part, name, rule in rules]
    found = used_terms(asks, terms)
    if found:
        out += ["", f"## {say('terms')}"]
        out += [f"- {word} = {wanted}" + (f" ({note})" if note else "") for word, wanted, note in found]
    out += ["", f"## {say('texts')}"]
    for number, (ask, info) in enumerate(zip(asks, infos), 1):
        row = {"n": number, "id": ask.key, "about": describe(info, words, names), "text": ask.source}
        if ask.current and ask.current != ask.source:
            row["current"] = ask.current
        out.append(json.dumps(row, ensure_ascii=False))
    out += ["", f"## {say('answer')}", say("answer_form"), '{"n": 1, "text": "…"}', '{"n": 2, "text": "…"}']
    return "\n".join(out) + "\n"


def say_language(words, language):
    return words.get("alpha.texttools.language." + language, language)


def rule_name(words, part, name, names=None):
    if part == "speakers":
        return (names or {}).get(name) or words.get("alpha.texttools.key.hero." + name, name)
    return words["alpha.texttools." + ("style." if part == "styles" else "key.mood.") + name]


def _objects(raw):
    """Every JSON object of an answer, one a line, in a list, or inside a code block."""
    decoder, at, tries = json.JSONDecoder(strict=False), raw.find("{"), 0
    while at >= 0 and tries < 5000:
        tries += 1
        try:
            value, end = decoder.raw_decode(raw, at)
        except (ValueError, RecursionError):
            end = at + 1
        else:
            nested = next((v for v in value.values() if isinstance(v, list)), None)
            yield from (v for v in nested if isinstance(v, dict)) if "n" not in value and nested else (value,)
        at = raw.find("{", end)


def read_reply(asks, raw, terms=()):
    """Reply, or None when the answer holds nothing usable. The last answer to a line counts."""
    if len(raw) > MAX_REPLY:
        return None
    found, dropped = {}, 0
    for item in _objects(raw):
        number, text = item.get("n"), item.get("text")
        number = int(number) if isinstance(number, str) and number.isdecimal() else number
        if type(number) is not int or not 1 <= number <= len(asks) or not isinstance(text, str) \
                or item.get("id") not in (None, asks[number - 1].key):
            dropped += 1
            continue
        found[number] = _line_breaks(asks[number - 1].source, text)
    if not found:
        return None
    candidates = tuple(Candidate(n, text, _warnings(asks[n - 1], text, terms)) for n, text in sorted(found.items()))
    return Reply(candidates, tuple(n for n in range(1, len(asks) + 1) if n not in found), dropped)


def _line_breaks(source, text):
    """Some tables write a break as the two characters ``\\n``; an AI often answers with a real one."""
    if "\\n" in source and "\n" not in source:
        return text.replace("\r\n", "\n").replace("\n", "\\n")
    return text


def _warnings(ask, text, terms):
    status = row_status(ask.source, text, False) if ask.source else "OK"
    out = [status] if status in ("TOKENS", "SAME", "EMPTY") else []
    if status != "EMPTY":
        out += [("TERM", word, wanted) for word, wanted, _ in used_terms((ask,), terms)
            if wanted and not any(w.strip().casefold() in text.casefold() for w in wanted.split("/"))]
    return tuple(out)


def lines_of(asks, chosen):
    """{id: texts} to store. ``chosen``: {number: text}. Other texts of a repeating id stay as they are."""
    out = {}
    for number, text in sorted(chosen.items()):
        ask = asks[number - 1]
        same = [a for a in asks if a.key == ask.key]
        texts = out.setdefault(ask.key, list(ask.texts))
        for other in same[len(texts):]:      # nothing stored yet for these: keep what the game shows now
            texts.append(other.current or other.source)
        if ask.occurrence < len(texts):
            texts[ask.occurrence] = text
        else:
            texts.append(text)
    return {key: tuple(texts) for key, texts in out.items()}
