"""I03. Strict input; preserve duplicate fields, raw bytes and lexical values."""
import csv
import hashlib
import io
import json
import math
import re
import xml.etree.ElementTree as ET

from dd_viewer.shared.models.parsed import Token, Field, Node, JsonObject, ParseResult, ParseStatus
from dd_viewer.shared.models.inventory import FileKind
from dd_viewer.shared.models.identity import Fingerprint

PARSER_VERSION = "9"
MAX_BYTES = 32 * 1024 * 1024  # base dialogue.string_table.xml is ~9.5 MB (12 languages)
MAX_TOKENS = 250_000
MAX_DEPTH = 64
MAX_STRUCTURE_NODES = 250_000
_HEADER = re.compile(r"[A-Za-z_][A-Za-z0-9_.-]*:")
_FIELD = re.compile(r"\.[A-Za-z_][A-Za-z0-9_.-]*")
_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|[^\s"]+')


# Narrow ambiguity detector, not a new DD1 grammar. Only inspect unquoted
# numeric/position values in observed value fields and known suffix names.
# Unknown/dotted identifiers and quoted content are not split or reinterpreted.
_ATTACHED_VALUE_FIELDS = frozenset((
    "hp", "spd", "atk", "dmg", "crit", "def", "prot", "level",
    "chance", "duration", "launch", "target",
))
_ATTACHED_FIELD_NAMES = _ATTACHED_VALUE_FIELDS | frozenset((
    "is_user_selected_targets", "on_hit", "on_miss", "queue",
))
_ATTACHED_NUMERIC_FIELD = re.compile(
    r"[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)%?\.([A-Za-z_][A-Za-z0-9_]*)"
)



# Text grammars per file kind. Catalog kinds (monsters, dungeons, town buildings) reuse the
# same .darkest / JSON readers as their former generic kinds.
DARKEST_KINDS = frozenset((FileKind.HERO_INFO, FileKind.HERO_ART, FileKind.EFFECT, FileKind.DARKEST,
    FileKind.MONSTER_INFO, FileKind.MONSTER_ART, FileKind.DUNGEON_MASH, FileKind.DUNGEON_PROPS))
JSON_KINDS = frozenset((FileKind.BUFF, FileKind.UPGRADE, FileKind.TRINKET, FileKind.TRINKET_SET, FileKind.QUIRK_LIBRARY,
    FileKind.PARTY_LIBRARY, FileKind.TOWN_EVENT, FileKind.JSON, FileKind.DUNGEON, FileKind.TOWN_BUILDING))
# Spreadsheet exports (curios). Rows are kept as written: tuple of string cells per line.
CSV_KINDS = frozenset((FileKind.CURIO_LIBRARY, FileKind.CURIO_PROPS))


def parse_csv(text):
    rows = []
    for row in csv.reader(io.StringIO(text, newline="")):
        rows.append(tuple(row))
        if len(rows) > MAX_TOKENS:
            raise ValueError("row limit")
    return tuple(rows)

def _ambiguous_attached_field(field, raw):
    if field not in _ATTACHED_VALUE_FIELDS:
        return False
    match = _ATTACHED_NUMERIC_FIELD.fullmatch(raw)
    return match is not None and match.group(1) in _ATTACHED_FIELD_NAMES


_DETACHED_CHANCE = re.compile(r'("[^"\s]*")\.\s(chance)(?=\s)')


def parse_darkest(text, *, effect_name_boundary=False):
    nodes, errors = [], []
    count = 0
    # The currently evidenced grammar is one record per nonblank line.
    # Unsupported lines are preserved in raw bytes and reported, not silently merged.
    for number, line in enumerate(text.splitlines(), 1):
        pos = len(line) - len(line.lstrip())
        if pos == len(line) or line[pos:].startswith("//"):
            continue
        # Observed effect files contain standalone visual separator lines.
        # Accept only a whole line of dashes (optionally one leading slash),
        # never malformed records or mixed content.
        if effect_name_boundary and re.fullmatch(r"/?-{3,}\s*", line[pos:]):
            continue
        if effect_name_boundary:
            # Color of Madness effects line 47 writes `.target "target". chance 100%`: the dot of
            # `.chance` sits after the closing quote. Read it as `.target "target" .chance 100%`.
            # Same length, so columns stay put; raw bytes are kept unchanged.
            line = _DETACHED_CHANCE.sub(r'\1 .\2', line)
        header = _HEADER.match(line, pos)
        if not header or (header.end() < len(line) and not line[header.end()].isspace()):
            errors.append(f"line {number}: unsupported header")
            continue
        count += 1  # headers also consume the bounded parse budget
        if count > MAX_TOKENS:
            raise ValueError("token limit")
        pos = header.end()
        fields = []
        current = None
        values = []
        valid = True
        diagnostic_count = len(errors)
        while pos < len(line):
            if line[pos].isspace():
                pos += 1
                continue
            if line[pos:].startswith("//"):
                break
            m = _TOKEN.match(line, pos)
            if not m:
                valid = False
                break
            raw = m.group()
            if m.end() < len(line) and not line[m.end()].isspace():
                # GR Shieldbreaker effect line 143 has a closed quoted .name
                # immediately followed by the explicit field .target. The
                # closing quote fixes the token boundary; do not split bare
                # tokens, unknown suffixes or any other field/domain.
                next_pos = m.end() + len(".target")
                observed_boundary = (
                    effect_name_boundary and header.group() == "effect:"
                    and current is not None and current[0] == "name"
                    and not values and raw.startswith('"')
                    and line.startswith(".target", m.end())
                    and next_pos < len(line) and line[next_pos].isspace()
                )
                if not observed_boundary:
                    valid = False
                    break
            count += 1
            if count > MAX_TOKENS:
                raise ValueError("token limit")
            if _FIELD.fullmatch(raw):
                if current is not None:
                    fields.append(Field(current[0], tuple(values), number, current[1]))
                current, values = (raw[1:], pos + 1), []
            elif current is None:
                valid = False
                break
            else:
                quoted = raw.startswith('"')
                if not quoted and _ambiguous_attached_field(current[0], raw):
                    # Discard the entire uncertain record; retain raw bytes via ParseResult.
                    # Other valid lines remain available as PARTIAL, never normalized as OK.
                    errors.append(f"line {number}: ambiguous attached field at column {pos + 1}")
                    valid = False
                    break
                value = raw[1:-1] if quoted else raw
                # Preserve escape spelling; no unverified unescape rules.
                values.append(Token(raw, value, number, pos + 1, quoted))
            pos = m.end()
        if not valid:
            if len(errors) == diagnostic_count:
                errors.append(f"line {number}: unsupported field/token")
            continue
        if current is not None:
            fields.append(Field(current[0], tuple(values), number, current[1]))
        nodes.append(Node(header.group()[:-1], tuple(fields), number))
    return tuple(nodes), tuple(errors)


def _depth(value, level=0, budget=None):
    if budget is None:
        budget = [MAX_STRUCTURE_NODES]
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError("structure node limit")
    if level > MAX_DEPTH:
        raise ValueError("structure depth limit")
    if isinstance(value, str):
        # Escaped lone UTF-16 surrogates cannot be represented in UTF-8 storage.
        value.encode("utf-8", errors="strict")
    elif isinstance(value, JsonObject):
        for key, child in value.pairs:
            key.encode("utf-8", errors="strict")
            _depth(child, level + 1, budget)
    elif isinstance(value, (list, tuple)):
        for item in value:
            _depth(item, level + 1, budget)


def parse_json(text):
    # Mark objects explicitly, preserve key order and duplicates, distinguish arrays.
    def pairs(rows):
        return JsonObject(tuple((k, v) for k, v in rows))
    def reject(_):
        raise ValueError("nonstandard JSON numeric constant")
    def finite_float(raw):
        value = float(raw)
        if not math.isfinite(value):
            raise ValueError("nonfinite JSON exponent")
        return value
    data = json.loads(text, object_pairs_hook=pairs, parse_constant=reject, parse_float=finite_float)
    _depth(data)
    return data


def parse_xml(text):
    if re.search(r"<!\s*(?:DOCTYPE|ENTITY)\b", text, re.IGNORECASE):
        raise ValueError("DTD/entities disabled")
    root = ET.fromstring(text)
    budget = [MAX_STRUCTURE_NODES]
    def convert(node, level=0):
        budget[0] -= 1
        if budget[0] < 0:
            raise ValueError("XML node limit")
        if level > MAX_DEPTH:
            raise ValueError("XML depth limit")
        return {"tag": node.tag, "attributes": dict(node.attrib), "text": node.text,
            "tail": node.tail, "children": tuple(convert(child, level + 1) for child in node)}
    return convert(root)


def parse_bytes(ref, kind, raw, *, expected=None):
    ref.require_exact()
    if not isinstance(raw, bytes):
        raise TypeError("immutable bytes required")
    if len(raw) > MAX_BYTES:
        return ParseResult(ref, kind, None, PARSER_VERSION, ParseStatus.ERROR, b"", diagnostics=("input limit",))
    actual = Fingerprint(hashlib.sha256(raw).hexdigest())
    wanted = expected if expected is not None else ref.fingerprint
    if wanted is not None and wanted != actual:
        return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.STALE, raw, diagnostics=("fingerprint changed",))
    if kind not in DARKEST_KINDS | JSON_KINDS | CSV_KINDS | frozenset((FileKind.MOD_METADATA, FileKind.XML)):
        return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.UNSUPPORTED, raw, diagnostics=("dedicated adapter or unsupported",))
    try:
        text = raw.decode("utf-8-sig")
        if kind in CSV_KINDS:
            return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.OK, raw, structured=parse_csv(text))
        if kind in DARKEST_KINDS:
            nodes, errors = parse_darkest(text, effect_name_boundary=kind is FileKind.EFFECT)
            status = ParseStatus.PARTIAL if errors and nodes else ParseStatus.ERROR if errors else ParseStatus.OK
            return ParseResult(ref, kind, actual, PARSER_VERSION, status, raw, nodes, diagnostics=errors)
        data = parse_json(text) if kind in JSON_KINDS else parse_xml(text)
        return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.OK, raw, structured=data)
    except UnicodeDecodeError:
        # Observed: dlc/1117860_arena_mp/trinkets/arena.entries.trinkets.json is not text at all
        # (near-random bytes, size a multiple of 16; probably encrypted). Say so instead of "syntax".
        return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.ERROR, raw, diagnostics=("not text (binary or encrypted data)",))
    except (UnicodeError, ValueError, ET.ParseError, RecursionError):
        return ParseResult(ref, kind, actual, PARSER_VERSION, ParseStatus.ERROR, raw, diagnostics=("encoding, syntax or structure limit",))


def parse_entry(scope, entry):
    """I03 owns actual bounded reads, A03 only coordinates."""
    from dd_viewer.backend.io_readonly import read_scope
    if entry.ref.fingerprint is None:
        return ParseResult(entry.ref, entry.kind, None, PARSER_VERSION, ParseStatus.STALE, b"", diagnostics=("fingerprint missing",))
    try:
        data = read_scope(scope, entry.ref, max_bytes=MAX_BYTES)
    except (OSError, ValueError):
        return ParseResult(entry.ref, entry.kind, None, PARSER_VERSION, ParseStatus.ERROR, b"", diagnostics=("read failure",))
    return parse_bytes(entry.ref, entry.kind, data, expected=entry.ref.fingerprint)


def scalar_candidate(token):
    """Lexical type hint only; callers retain original spelling and schema context."""
    if token.quoted:
        return "STRING", token.value
    if token.value.casefold() in ("true", "false"):
        return "BOOLEAN", token.value.casefold() == "true"
    if re.fullmatch(r"[+-]?\d+(?:\.\d+)?%", token.value):
        return "PERCENT", token.value
    if re.fullmatch(r"[+-]?\d+", token.value):
        return "INTEGER", token.value
    if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)", token.value):
        return "DECIMAL", token.value
    return "SYMBOL", token.value
