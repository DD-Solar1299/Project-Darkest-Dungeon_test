"""Three-way merge of same-path mod files against the original game file (pure, no I/O).

Mods are given highest priority first, like the in-game mod list. Rules come from the merge
patch prototype (docs/architecture/MOD-BUILDER-20261222.md):

* JSON merges per key; lists of objects pair entries by id, or by similarity when they have none.
* ``.darkest`` merges per record, then per ``.field``; list fields keep every mod's changes.
* ``*.mash.darkest`` spawn tables are taken whole from one mod, plus lines with new monsters.
* ``*.string_table.xml`` merges per language and entry key.
* Everything else, and any file that cannot be read, is taken whole from one mod.

When two mods change the same value differently, the user's choice wins, then the numeric
strategy, then the highest-priority mod. Every such place is listed in ``Merge.conflicts``.
"""
from collections import Counter
import json
import re
import xml.etree.ElementTree as ET


class _Missing:
    def __repr__(self):
        return "MISSING"


MISSING = _Missing()
ID_KEYS = ("id", "key", "name", "quest_type", "dungeon", "type")
LIST_FIELDS = frozenset((".effect", ".effects", ".tags", ".types", ".incompatible_quirks", ".curio_tags"))
SIMILAR = 0.6
MAX_PAIRING = 250_000

_JSON_FIX = re.compile(r'("(?:\\.|[^"\\])*")|,(?=\s*[}\]])')
_HEADER = re.compile(r"\s*([A-Za-z_][A-Za-z0-9_.-]*):(?=\s|$)")
_FIELD = re.compile(r"\.[A-Za-z_][A-Za-z0-9_.-]*")
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[^\s"]+')
_NUMBER = re.compile(r"([+-]?(?:\d+(?:\.\d*)?|\.\d+))(%?)")


def is_mash(path):
    path = path.lower()
    return path.endswith(".mash.darkest") and "dungeons/" in path


def is_engine_merged(path):
    """raid_settings.json: official DLC ship only their own keys at the same path, so the game
    itself is assumed to merge this file by key (not confirmed in a running game)."""
    return re.search(r"(^|/)scripts/[^/]*raid_settings\.json$", path.lower()) is not None


def is_table(path):
    return path.lower().endswith(".string_table.xml")


def mergeable(path):
    path = path.lower()
    return path.endswith((".json", ".darkest")) or is_table(path)


# ------------------------------------------------------------------ values

def same(a, b):
    if a is MISSING or b is MISSING:
        return a is b
    if isinstance(a, bool) != isinstance(b, bool):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(same(v, b[k]) for k, v in a.items())
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(same(x, y) for x, y in zip(a, b))
    return a == b


def _is_number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _text_numbers(value):
    """'5 9' or '10%' -> ([5, 9], ['', '']) or None."""
    if not isinstance(value, str) or not value:
        return None
    found = [_NUMBER.fullmatch(t) for t in value.split()]
    if not found or any(m is None for m in found):
        return None
    return [float(m[1]) if "." in m[1] else int(m[1]) for m in found], [m[2] for m in found]


def _tidy(n):
    return round(n, 6) if isinstance(n, float) else n


def numeric_options(base, values):
    """{'max','min','sum'} for numbers or number texts of one shape, else {}."""
    if all(_is_number(v) for v in values):
        out = {"max": max(values), "min": min(values)}
        if _is_number(base):
            out["sum"] = _tidy(base + sum(v - base for v in values))
        return out
    parsed = [_text_numbers(v) for v in values]
    if any(p is None for p in parsed) or len({tuple(p[1]) for p in parsed}) != 1:
        return {}
    units = parsed[0][1]
    columns = list(zip(*(p[0] for p in parsed)))

    def join(numbers):
        return " ".join(f"{n}{u}" for n, u in zip(numbers, units))
    out = {"max": join(map(max, columns)), "min": join(map(min, columns))}
    b = _text_numbers(base)
    if b is not None and b[1] == units:
        out["sum"] = join(_tidy(x + sum(v - x for v in col)) for x, col in zip(b[0], columns))
    return out


def load_json(text):
    """(value, notes). Tolerates trailing commas, which DD1 files often contain."""
    repeated = []

    def pairs(rows):
        out = {}
        for k, v in rows:
            if k in out:
                repeated.append(k)
            out[k] = v
        return out

    def reject(name):
        raise ValueError("nonstandard number " + name)
    try:
        value, notes = json.loads(text, object_pairs_hook=pairs, parse_constant=reject), []
    except ValueError:
        repeated.clear()
        fixed = _JSON_FIX.sub(lambda m: m.group(1) or "", text)
        value, notes = json.loads(fixed, object_pairs_hook=pairs, parse_constant=reject), ["trailing_comma"]
    if repeated:
        notes.append("repeated_key")
    return value, notes


def dump_json(value):
    return json.dumps(value, ensure_ascii=False, indent=4) + "\n"


def _similar(a, b):
    if not isinstance(a, dict) or not isinstance(b, dict) or not a or not b:
        return 0.0
    return sum(1 for k, v in a.items() if k in b and same(v, b[k])) / max(len(a), len(b))


def _identity(lists):
    items = [x for part in lists for x in part]
    if not items or not all(isinstance(x, dict) for x in items):
        return None
    for key in ID_KEYS:
        if all(isinstance(x.get(key), (str, int)) for x in items):
            # A real id is (almost) unique in every list; a rare repeat gets a running number.
            if all(len({x[key] for x in part}) >= 0.9 * len(part) for part in lists if part):
                return key
    return None


def _keyed(items, key):
    out, seen = {}, Counter()
    for x in items:
        ident = str(x[key]) if key else json.dumps(x, sort_keys=True, ensure_ascii=False)
        seen[ident] += 1
        out[ident if seen[ident] == 1 else f"{ident}#{seen[ident]}"] = x
    return out


def _pair(base, mod, similar):
    """Give a changed entry without an id the key of the original entry it came from."""
    lost = [k for k in base if k not in mod]
    new = [k for k in mod if k not in base]
    if not lost or not new or len(lost) * len(new) > MAX_PAIRING:
        return mod
    scored = sorted(((similar(base[b], mod[m]), -i, -j, b, m) for i, b in enumerate(lost) for j, m in enumerate(new)),
                    reverse=True)
    rename, used = {}, set()
    for score, _, _, b, m in scored:
        if score < SIMILAR:
            break
        if m not in rename and b not in used:
            rename[m] = b
            used.add(b)
    return {rename.get(k, k): v for k, v in mod.items()}


# ------------------------------------------------------------------ .darkest text

def _code(line):
    """The line without its // comment (// inside quotes stays)."""
    pos = 0
    while pos < len(line):
        if line.startswith("//", pos):
            return line[:pos]
        if line[pos] == '"':
            end = line.find('"', pos + 1)
            if end < 0:
                return line
            pos = end
        pos += 1
    return line


def without_blocks(text):
    """(text whose /* ... */ parts are // comments, [first line of each such part]).

    Mod authors switch records off this way (Pitch Black Dungeon does in base.effects.darkest), so
    such records must never come back to life. That the game honours /* */ is assumed from their
    remarks, not confirmed. A /* that is never closed is left alone.
    """
    if "/*" not in text:
        return text, []
    lines, out, found, at = text.splitlines(), [], [], 0
    while at < len(lines):
        code = _code(lines[at])
        start = code.find("/*")
        if start < 0 or code[:start].count('"') % 2:
            out.append(lines[at])
            at += 1
            continue
        rest = lines[at][start + 2:]
        last = at if "*/" in rest else next((i for i in range(at + 1, len(lines)) if "*/" in lines[i]), None)
        if last is None:
            out.append(lines[at])
            at += 1
            continue
        found.append(lines[at].strip())
        before, tail = lines[at][:start], (rest if last == at else lines[last]).split("*/", 1)
        body = [tail[0]] if last == at else [rest, *lines[at + 1:last], tail[0]]
        if before.strip():
            out.append(before.rstrip())
        out += ["// " + x.strip() for x in body if x.strip()]
        lines[last], at = tail[1], last  # what follows */ may hold a record or another /*
        if not lines[last].strip():
            at += 1
    return "\n".join(out) + "\n", found


def darkest_lines(text):
    """[(kind or None, text)]. A record continued on following lines is joined into one."""
    out, at = [], None
    for line in without_blocks(text)[0].splitlines():
        code = _code(line)
        header = _HEADER.match(code)
        if header:
            at = len(out)
            out.append((header[1], line.strip()))
        elif at is not None and _FIELD.match(code.strip()):
            out[at] = (out[at][0], _code(out[at][1]).rstrip() + " " + code.strip())
        else:
            out.append((None, line))
    return out


def fields_of(line):
    """{'.field': [tokens]} or None when a field repeats or the line is not plain fields."""
    code = _code(line)
    out, current = {}, None
    for token in _TOKEN.findall(code[_HEADER.match(code).end():]):
        if _FIELD.fullmatch(token):
            if token in out:
                return None
            current = out[token] = []
        elif current is None:
            return None
        else:
            current.append(token)
    return out


def _squash(line):
    return " ".join(_code(line).split())


def _record_id(line):
    fields = fields_of(line)
    if fields:
        for name in (".id", ".name", ".type", ".key"):
            if fields.get(name):
                level = fields.get(".level")
                return f"{name[1:]}={' '.join(fields[name])}" + (f" level={level[0]}" if level else "")
    return None


def _records(lines, crowded):
    """{key: line}. Records without an id use their kind, or their content when the kind repeats."""
    out, seen = {}, Counter()
    for kind, line in lines:
        if kind is None:
            continue
        ident = _record_id(line)
        key = f"{kind}: {ident}" if ident else (_squash(line) if kind in crowded else f"{kind}:")
        seen[key] += 1
        out[key if seen[key] == 1 else f"{key}#{seen[key]}"] = line
    return out


def _crowded(versions):
    kinds = set()
    for lines in versions:
        kinds |= {k for k, n in Counter(kind for kind, line in lines if kind and not _record_id(line)).items() if n > 1}
    return kinds


def _similar_line(a, b):
    x, y = Counter(_squash(a).split()), Counter(_squash(b).split())
    if a.split(":")[0].strip() != b.split(":")[0].strip():
        return 0.0
    return sum((x & y).values()) / max(sum(x.values()), sum(y.values()))


def _mash_types(line):
    return set((fields_of(line) or {}).get(".types", ()))


# ------------------------------------------------------------------ string tables

def load_table(text):
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("DTD disabled")
    root = ET.fromstring(text)
    if root.tag != "root":
        raise ValueError("not a string table")
    out = {}
    for language in root:
        if language.tag != "language" or not language.get("id"):
            raise ValueError("not a string table")
        entries, seen = out.setdefault(language.get("id"), {}), Counter()
        for entry in language:
            key = entry.get("id")
            if entry.tag != "entry" or not key or len(entry):
                raise ValueError("not a string table")
            seen[key] += 1
            entries[(key, seen[key])] = entry.text or ""
    return out


def dump_table(table):
    def attribute(value):
        return value.replace("&", "&amp;").replace("<", "&lt;").replace('"', "&quot;")
    lines = ['<?xml version="1.0" encoding="utf-8"?>', "<root>"]
    for language, entries in table.items():
        lines.append(f'  <language id="{attribute(language)}">')
        for (key, _), text in entries.items():
            body = text.replace("]]>", "]]]]><![CDATA[>")
            lines.append(f'    <entry id="{attribute(key)}"><![CDATA[{body}]]></entry>')
        lines.append("  </language>")
    return "\n".join((*lines, "</root>", ""))


# ------------------------------------------------------------------ merge

def _plain(value):
    return None if value is MISSING else value


class Merge:
    """Collects what happened while files are merged. One instance per plan."""

    def __init__(self, *, keep_base=True, numeric="priority", choices=None):
        self.keep_base, self.numeric, self.choices = keep_base, numeric, dict(choices or {})
        self.conflicts, self.restored, self.joined, self.notes = [], [], [], []
        self.used_choices = set()

    def note(self, path, code, **more):
        self.notes.append({"file": path, "code": code, **more})

    def _settle(self, path, place, base, options, *, kind="value", alternatives=None):
        """Decide one conflict. options: [(mod, value)] highest priority first."""
        ident = f"{path}|{place}"
        alternatives = alternatives or {}
        picked, value = options[0][0], options[0][1]
        source = "mod"
        if self.numeric in alternatives:
            picked, value, source = self.numeric, alternatives[self.numeric], "number"
        choice = self.choices.get(ident)
        if choice is not None:
            by_mod = dict(options)
            if choice.get("mod") in by_mod:
                picked, value, source = choice["mod"], by_mod[choice["mod"]], "mod"
            elif choice.get("number") in alternatives:
                picked, value, source = choice["number"], alternatives[choice["number"]], "number"
            elif choice.get("original") and base is not MISSING:
                picked, value, source = "original", base, "original"
            elif "value" in choice and kind == "value":
                picked, value, source = "value", choice["value"], "value"
            else:
                choice = None
            if choice is not None:
                self.used_choices.add(ident)
        self.conflicts.append({"id": ident, "file": path, "place": place, "kind": kind,
                               "original": _plain(base) if kind == "value" else None,
                               "has_original": base is not MISSING,
                               "options": [{"mod": n, "value": _plain(v) if kind == "value" else None,
                                            "removed": v is MISSING} for n, v in options],
                               "numbers": alternatives, "picked": picked, "picked_by": source,
                               "chosen": choice is not None,
                               "result": _plain(value) if kind == "value" else None})
        return value

    def whole(self, path, options, base=MISSING):
        """Take one mod's file as it is. options: [(mod, bytes)]."""
        return self._settle(path, "", base, options, kind="file")

    def _restore(self, path, place, base, versions):
        """An original entry that a mod's copy lacks is kept (old-version copies lose entries)."""
        if not self.keep_base or base is MISSING or not any(v is MISSING for _, v in versions):
            return versions
        self.restored.append({"file": path, "place": place, "mods": [n for n, v in versions if v is MISSING]})
        return [(n, base if v is MISSING else v) for n, v in versions]

    def value(self, path, place, base, versions, *, restore=True):
        if restore:
            versions = self._restore(path, place, base, versions)
        changed = [(n, v) for n, v in versions if not same(v, base)]
        if not changed:
            return base
        if all(same(v, changed[0][1]) for _, v in changed):
            return changed[0][1]
        values = [v for _, v in changed]
        if all(isinstance(v, dict) for v in values):
            return self._dict(path, place, base, versions)
        if all(isinstance(v, list) for v in values):
            done, out = self._list(path, place, base, versions)
            if done:
                return out
        return self._settle(path, place, base, changed, alternatives=numeric_options(base, values))

    def _dict(self, path, place, base, versions):
        b = base if isinstance(base, dict) else {}
        maps = [(n, v if isinstance(v, dict) else b) for n, v in versions]
        out = {}
        for key in dict.fromkeys((*b, *(k for _, m in maps for k in m))):
            # An object only some mods have is not "missing" from the others.
            options = [(n, m.get(key, MISSING)) for n, m in maps]
            got = self.value(path, f"{place}.{key}" if place else str(key), b.get(key, MISSING), options)
            if got is not MISSING:
                out[key] = got
        return out

    def _list(self, path, place, base, versions):
        b = base if isinstance(base, list) else []
        lists = [(n, v if isinstance(v, list) else b) for n, v in versions]
        everything = [b, *(v for _, v in lists)]
        flat = [x for part in everything for x in part]
        if flat and (all(_is_number(x) for x in flat) or all(isinstance(x, list) for x in flat)):
            if len({len(part) for part in everything}) != 1:
                return False, None  # tables of different length have no meaningful union
            return True, [self.value(path, f"{place}[{i}]", b[i], [(n, v[i]) for n, v in lists]) for i in range(len(b))]
        key = _identity(everything)
        objects = all(isinstance(x, dict) for x in flat)
        base_map = _keyed(b, key)
        maps = [(n, _keyed(v, key)) for n, v in lists]
        if key is None and objects:
            maps = [(n, _pair(base_map, m, _similar)) for n, m in maps]
        out = []
        for i, ident in enumerate(dict.fromkeys((*base_map, *(k for _, m in maps for k in m)))):
            where = f"{place}[{ident if key else i}]"
            got = self.value(path, where, base_map.get(ident, MISSING), [(n, m.get(ident, MISSING)) for n, m in maps],
                             restore=objects)
            if got is not MISSING:
                out.append(got)
        return True, out

    # -------------------------------------------------------------- files

    def json(self, path, base, versions):
        """base: parsed value or MISSING; versions: [(mod, parsed value)]."""
        return dump_json(self.value(path, "", base, versions))

    def engine_json(self, path, base, versions):
        """raid_settings style file for one combined mod: only the keys the mods themselves carry."""
        tables = {}
        for table in dict.fromkeys(k for _, v in versions for k in v):
            rows = [(n, v.get(table, [])) for n, v in versions]
            original = _keyed(base.get(table, []), "key") if base is not MISSING else {}
            maps = [(n, _keyed(r, "key")) for n, r in rows]
            tables[table] = [self.value(path, f"{table}[{k}]", original.get(k, MISSING),
                                        [(n, m.get(k, original.get(k, MISSING))) for n, m in maps])
                             for k in dict.fromkeys(k for _, m in maps for k in m)]
        return tables

    def table(self, path, base, versions):
        b = base if base is not MISSING else {}
        names = {}
        for language in (*b, *(k for _, v in versions for k in v)):
            names.setdefault(language.casefold(), language)

        def entries(table, folded):
            out = {}
            for language, rows in table.items():
                if language.casefold() == folded:
                    out.update(rows)
            return out
        out = {}
        for folded, language in names.items():
            original = entries(b, folded)
            maps = [(n, entries(v, folded)) for n, v in versions]
            rows = {}
            for key in dict.fromkeys((*original, *(k for _, m in maps for k in m))):
                place = f"{language}/{key[0]}" + (f"#{key[1]}" if key[1] > 1 else "")
                got = self.value(path, place, original.get(key, MISSING), [(n, m.get(key, MISSING)) for n, m in maps])
                if got is not MISSING:
                    rows[key] = got if isinstance(got, str) else str(got)
            out[language] = rows
        return dump_table(out)

    def mash(self, path, base, versions):
        """Every mod rewrites the whole chance table, so one table is used as it is and only lines
        with monsters that table does not know are added from the others."""
        squashed = {n: [_squash(x) for x in t.splitlines() if _squash(x)] for n, t in versions}
        original = [_squash(x) for x in base.splitlines() if _squash(x)] if base is not MISSING else None
        changed = [(n, t) for n, t in versions if squashed[n] != original]
        if not changed:
            return base
        if all(squashed[n] == squashed[changed[0][0]] for n, _ in changed):
            return changed[0][1]
        head = self._settle(path, "", base, changed, kind="table")
        known = set().union(*(_mash_types(x) for k, x in darkest_lines(head) if k), set())
        have, added = {_squash(x) for x in head.splitlines()}, []
        for name, text in changed:
            count = 0
            for kind, line in darkest_lines(text):
                if kind and not _mash_types(line) <= known and _squash(line) not in have:
                    added.append(line)
                    have.add(_squash(line))
                    count += 1
            if count:
                self.note(path, "mash_added", mod=name, count=count)
        return "\n".join((*head.splitlines(), *added)) + "\n"

    def darkest(self, path, base, versions):
        parsed = [(n, darkest_lines(t)) for n, t in versions]
        original = darkest_lines(base) if base is not MISSING else []
        crowded = _crowded([original, *(p for _, p in parsed)])
        base_map = _records(original, crowded)
        maps = [(n, _pair(base_map, _records(p, crowded), self._pairing(crowded))) for n, p in parsed]
        out, done, seen = [], set(), Counter()

        def add(key):
            done.add(key)
            got = self._record(path, key, base_map.get(key, MISSING), [(n, m.get(key, MISSING)) for n, m in maps])
            if got is not MISSING:
                out.append(got)
        # The original's order and comments (or the first mod's, for a file the game does not have).
        layout = original or parsed[0][1]
        keys = iter(base_map if original else _records(layout, crowded))
        for kind, line in layout:
            if kind is None:
                out.append(line)
            else:
                add(next(keys))
        for _, m in maps:
            for key in m:
                if key not in done:
                    add(key)
        return "\n".join(out) + "\n"

    @staticmethod
    def _pairing(crowded):
        def score(a, b):
            # Only id-less repeated records are paired by likeness; an id is never guessed.
            return _similar_line(a, b) if _record_id(a) is None and _record_id(b) is None else 0.0
        return score

    def _record(self, path, key, base, versions):
        versions = self._restore(path, key, base, versions)

        def norm(v):
            return v if v is MISSING else _squash(v)
        changed = [(n, v) for n, v in versions if norm(v) != norm(base)]
        if not changed:
            return base
        if all(norm(v) == norm(changed[0][1]) for _, v in changed):
            return changed[0][1]
        merged = self._fields(path, key, base, [(n, v) for n, v in versions if v is not MISSING], changed)
        if merged is not None:
            return merged
        got = self._settle(path, key, base, changed)
        return got if got is MISSING else str(got)

    def _fields(self, path, key, base, versions, changed):
        if any(v is MISSING for _, v in changed) and base is not MISSING:
            return None  # one mod deleted the record, another changed it
        original = {} if base is MISSING else fields_of(base)
        parsed = [(n, fields_of(v)) for n, v in versions]
        if original is None or any(p is None for _, p in parsed):
            return None
        out = []
        for name in dict.fromkeys((*original, *(f for _, p in parsed for f in p))):
            b = original.get(name, MISSING)
            options = [(n, p.get(name, MISSING)) for n, p in parsed]
            place = f"{key} {name}"
            tokens = [v for _, v in options if v is not MISSING]
            if name in LIST_FIELDS and len(tokens) == len(options) and any(v != tokens[0] for v in tokens):
                b = [] if b is MISSING else b
                got = [x for x in tokens[0] if x not in b or all(x in t for t in tokens)]
                for t in tokens[1:]:
                    got += [x for x in t if x not in b and x not in got]
                self.joined.append({"file": path, "place": place, "result": " ".join(got)})
            else:
                got = self.value(path, place, b if b is MISSING else " ".join(b),
                                 [(n, v if v is MISSING else " ".join(v)) for n, v in options], restore=False)
                if got is MISSING:
                    continue
                got = [str(got)]
            out.append(" ".join((name, *got)).rstrip())
        return " ".join((_HEADER.match(versions[0][1])[1] + ":", *out))


def repair(path, text):
    """(the same content in the strict form Export accepts, [lines that had to change]), or None.

    The original game's own base.colours.darkest has a line with an unpaired quote and a line that
    is a lone ".", so such lines are fixed and reported instead of blocking every merged copy: an
    unpaired quote is removed, a line that is no record is turned into a comment.
    """
    low = path.lower()
    if low.endswith(".json"):
        try:
            return dump_json(load_json(text)[0]), []
        except (ValueError, RecursionError):
            return None
    if low.endswith(".darkest"):
        text, changed = without_blocks(text)
        out = []
        for kind, line in darkest_lines(text):
            fixed = line
            if kind is None and _code(line).strip():
                fixed = "// " + line.strip()
            elif kind and _code(line).count('"') % 2:
                quoted = re.sub(r'"[^"\s]*"', "", _code(line))
                at = _code(line).rfind('"') if quoted.count('"') != 1 else _unpaired(_code(line))
                fixed = line[:at] + line[at + 1:]
            if fixed != line:
                changed.append(line.strip())
            out.append(fixed)
        return "\n".join(out) + "\n", changed
    return None


def _unpaired(line):
    """Position of the one quote that is not part of a "word without spaces" pair."""
    paired = {i for m in re.finditer(r'"[^"\s]*"', line) for i in (m.start(), m.end() - 1)}
    return next(i for i, ch in enumerate(line) if ch == '"' and i not in paired)
