"""I11 canonical bounded app-only preference codec; no external path authority or grants.

Explicit closed set of existing types; JSON carries only field values, not
class names, arbitrary objects, computed game results or execution authority.
Schema 1 is an isolated candidate, not a product migration contract.
"""
from dataclasses import fields
from base64 import b64encode, b64decode
from binascii import Error as Base64Error
from enum import Enum
from hashlib import sha256
import json
from types import UnionType
from typing import get_args, get_origin, get_type_hints
from uuid import UUID

from dd_viewer.shared.models.identity import RecordRef, SourceType, Fingerprint, require_uuid, require_revision
from dd_viewer.shared.models.preferences import (
    SettingsSnapshot, FavoriteSnapshot, FavoriteEntry, FavoriteTarget, FavoriteKind, Pin, SOURCE_TYPES,
)
from dd_viewer.shared.models.build_library import (
    BuildLibrary, BuildRecord, BuildDraft, UserHeroMetadata, ReferenceIssue, hero_key, label,
)
from dd_viewer.shared.models.hero_build import BuildSelection, StatOverride
from dd_viewer.shared.models.registered_hero_relations import (
    RegisteredRelationLibrary, RegisteredRelation, RegisteredRelationDraft, RegisteredRelationKind,
)

from dd_viewer.shared.models.comic_library import (
    ComicLibrary, ComicRecord, ComicDraft, ComicPage, ComicOrigin, MAX_COMIC_PAGE_BYTES,
)
from dd_viewer.shared.models.file_ref import FileRef, FileType, ReadStatus
from dd_viewer.shared.models.registration import RegistrationSnapshot
from dd_viewer.backend.settings.registration import (
    RegistrationBytes, encode_registration, decode_registration, MAX_BYTES as MAX_REGISTRATION_BYTES,
)

# Deliberate fixture envelope limit, not the existing product model limit.
MAX_FIXTURE_COMIC_BYTES = 8 * 1024 * 1024
MAX_BYTES = 16 * 1024 * 1024
MAX_ITEMS = 1000
MAX_NODES = 250000
MAX_TEXT = 4096
SCHEMA = 1
KINDS = {"settings": SettingsSnapshot, "favorites": FavoriteSnapshot,
         "build_library": BuildLibrary, "registered_relations": RegisteredRelationLibrary,
         "comic_library": ComicLibrary, "registration": RegistrationSnapshot}
_TYPES = frozenset((*KINDS.values(), FavoriteEntry, FavoriteTarget, Pin, RecordRef,
    BuildRecord, BuildDraft, UserHeroMetadata, ReferenceIssue, BuildSelection, StatOverride,
    RegisteredRelation, RegisteredRelationDraft, ComicRecord, ComicDraft, ComicPage,
    FileRef, Fingerprint))
_ENUMS = frozenset((SourceType, FavoriteKind, RegisteredRelationKind, ComicOrigin, FileType, ReadStatus))


def _json(value):
    return json.dumps(value, ensure_ascii=True, sort_keys=True,
                      separators=(",", ":"), allow_nan=False).encode("ascii")


def _transform(value, typ, encode, budget):
    budget[0] -= 1
    if budget[0] < 0:
        raise ValueError("preference node limit")
    origin, args = get_origin(typ), get_args(typ)
    if origin is UnionType:
        if value is None and type(None) in args:
            return None
        nonnull = tuple(t for t in args if t is not type(None))
        if len(nonnull) != 1:
            raise TypeError("unsupported preference union")
        return _transform(value, nonnull[0], encode, budget)
    if origin is tuple and len(args) == 2 and args[1] is Ellipsis:
        if type(value) is not (tuple if encode else list) or len(value) > MAX_ITEMS:
            raise ValueError("preference collection limit or type")
        rows = [_transform(v, args[0], encode, budget) for v in value]
        return rows if encode else tuple(rows)
    if typ in (str, bool, int):
        if type(value) is not typ:
            raise ValueError("invalid preference primitive")
        if typ is str and len(value) > MAX_TEXT:
            raise ValueError("preference text limit")
        if typ is int and not -(2**63) <= value < 2**63:
            raise ValueError("preference integer limit")
        return value
    if typ is bytes:
        if encode:
            if type(value) is not bytes or not 0 < len(value) <= MAX_COMIC_PAGE_BYTES:
                raise ValueError("bounded comic page bytes required")
            return b64encode(value).decode("ascii")
        if type(value) is not str or len(value) > ((MAX_COMIC_PAGE_BYTES + 2)//3)*4:
            raise ValueError("bounded encoded comic page required")
        try:
            raw = b64decode(value, validate=True)
        except (Base64Error, ValueError) as exc:
            raise ValueError("invalid comic page encoding") from exc
        if not 0 < len(raw) <= MAX_COMIC_PAGE_BYTES or b64encode(raw).decode("ascii") != value:
            raise ValueError("noncanonical comic page")
        return raw
    if typ is UUID:
        if encode:
            require_uuid(value, "preference identity")
            return str(value)
        if type(value) is not str:
            raise ValueError("invalid preference UUID")
        result = UUID(value)
        require_uuid(result, "preference identity")
        if str(result) != value:
            raise ValueError("noncanonical UUID")
        return result
    if typ in _ENUMS:
        if encode:
            if type(value) is not typ:
                raise ValueError("typed enum required")
            return value.value
        if type(value) is not str:
            raise ValueError("invalid preference enum")
        return typ(value)
    if typ in _TYPES:
        names = fields(typ)
        hints = get_type_hints(typ) if typ is FileRef else {f.name:f.type for f in names}
        if encode:
            if type(value) is not typ:
                raise ValueError("exact preference type required")
            _validate(value)
            return [_transform(getattr(value, f.name), hints[f.name], True, budget) for f in names]
        if type(value) is not list or len(value) != len(names):
            raise ValueError("invalid preference fields")
        result = typ(*[_transform(v, hints[f.name], False, budget) for v, f in zip(value, names)])
        _validate(result)
        return result
    raise TypeError("unsupported preference field")


def _validate(value):
    if type(value) is RecordRef and value.source not in SOURCE_TYPES:
        raise ValueError("only registered game/mod reference identities permitted")
    if type(value) is FileRef:
        if value.absolute_path is not None or value.source not in SOURCE_TYPES:
            raise ValueError("only redacted content provenance permitted")
        value.require_exact()
    if type(value) is ComicLibrary and sum(r.draft.byte_count for r in value.records) > MAX_FIXTURE_COMIC_BYTES:
        raise ValueError("fixture comic aggregate limit")
    if type(value) is BuildRecord:
        require_uuid(value.build_id, "build identity")
        require_revision(value.revision, "build revision")
        label(value.created_at, 128)
        label(value.updated_at, 128)
        if value.storage_status != "SESSION_PARTIAL" or value.execution_allowed is not False:
            raise ValueError("build authority must remain unverified")
    if type(value) is BuildLibrary:
        require_revision(value.revision, "build library revision")
        if (type(value.records) is not tuple or type(value.metadata) is not tuple
                or any(type(r) is not BuildRecord for r in value.records)
                or any(type(r) is not UserHeroMetadata for r in value.metadata)
                or len({r.build_id for r in value.records}) != len(value.records)
                or len({hero_key(r.hero_ref) for r in value.metadata}) != len(value.metadata)):
            raise ValueError("invalid or duplicate build identities")


def encode_preferences(kind, value, *, schema=SCHEMA):
    if kind not in KINDS:
        raise ValueError("unsupported preference collection")
    if kind == "registration":
        if type(value) is not RegistrationSnapshot:
            raise ValueError("typed registration snapshot required")
        body = encode_registration(value).raw.decode("utf-8")
    else:
        body = _transform(value, KINDS[kind], True, [MAX_NODES])
    if type(schema) is not int or schema not in (1, 2):
        raise ValueError("unsupported fixture preference schema")
    if schema == 2:
        body = {"encoding": "typed-v1", "data": body}
    payload = [schema, kind, body]
    raw = _json([payload, sha256(_json(payload)).hexdigest()])
    if len(raw) > MAX_BYTES:
        raise ValueError("preference envelope limit")
    return raw


def decode_preferences(kind, raw):
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES or kind not in KINDS:
        raise ValueError("invalid preference envelope")
    try:
        payload, digest = json.loads(raw)
        schema, owner, body = payload
        if type(schema) is not int or schema not in (1, 2) or owner != kind:
            raise ValueError("unsupported preference schema or owner")
        if schema == 2:
            if (type(body) is not dict or set(body) != {"encoding", "data"}
                    or body["encoding"] != "typed-v1"):
                raise ValueError("unsupported fixture payload encoding")
            body = body["data"]
        if kind == "registration":
            if type(body) is not str or len(body) > MAX_REGISTRATION_BYTES:
                raise ValueError("bounded registration bytes required")
            inner = body.encode("utf-8")
            result = decode_registration(RegistrationBytes(inner, Fingerprint(sha256(inner).hexdigest())))
        else:
            result = _transform(body, KINDS[kind], False, [MAX_NODES])
        if encode_preferences(kind, result, schema=schema) != raw:
            raise ValueError("noncanonical or damaged preference envelope")
        return result
    except (TypeError, KeyError, AttributeError, RecursionError, OverflowError) as exc:
        raise ValueError("invalid preference envelope") from exc

def preference_schema(kind, raw):
    decode_preferences(kind, raw)
    return json.loads(raw)[0][0]
