"""Defensive immutable values for pure contracts, not a wire serializer."""
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from enum import Enum
from math import isfinite
from types import MappingProxyType
from uuid import UUID

from dd_viewer.shared.models.messages import Message


def _scalar(value):
    if type(value) is float:
        if not isfinite(value):
            raise ValueError("non-finite numbers are not supported")
        return True
    return value is None or type(value) in (str, bytes, int, bool, UUID) or isinstance(value, Enum)


def _check_immutable(value):
    if _scalar(value):
        return
    if type(value) is Message:
        return _check_immutable(value.fields)
    # Exact immutable sets are used by shared DTOs such as FxSelection.
    # Check every member; hashability alone is not proof of immutability.
    if type(value) in (tuple, frozenset):
        for item in value:
            _check_immutable(item)
        return
    if isinstance(value, MappingProxyType):
        for key, item in value.items():
            if type(key) is not str:
                raise TypeError("snapshot keys must be strings")
            _check_immutable(item)
        return
    if is_dataclass(value) and not isinstance(value, type):
        params = type(value).__dataclass_params__
        if params.frozen and type(value).__module__.startswith("dd_viewer.shared."):
            for f in fields(value):
                _check_immutable(getattr(value, f.name))
            return
    raise TypeError("mutable or unsupported DTO payload")


def freeze(value):
    """Copy JSON-like containers; only already-immutable shared DTOs pass through."""
    if _scalar(value):
        return value
    if isinstance(value, Mapping):
        if any(type(k) is not str for k in value):
            raise TypeError("snapshot keys must be strings")
        return MappingProxyType({k: freeze(v) for k, v in value.items()})
    if isinstance(value, (list, tuple)):
        return tuple(freeze(v) for v in value)
    _check_immutable(value)
    return value


class Verification(str, Enum):
    UNKNOWN = "UNKNOWN"
    UNVERIFIED = "UNVERIFIED"
    VERIFIED = "VERIFIED"
