"""DIR-01 internal address: one string form for a screen, shared by shortcuts, history and external callers.

An address names a menu route and optional query parameters, e.g. ``dd1://hero.viewer`` or
``dd1://hero.viewer?hero=crusader``. Parsing is strict and pure: it never looks up records,
grants capability or touches storage. Whether a route can open is still decided by the
NavigationService; parameters are carried, not interpreted.
"""
from dataclasses import dataclass
import re
from urllib.parse import quote, unquote

SCHEME = "dd1://"
MAX_LENGTH = 512
_ROUTE = re.compile(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)*")
_KEY = re.compile(r"[a-z][a-z0-9_]*")


class AddressError(ValueError):
    """Raised with a stable reason key when text is not a valid address."""

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


@dataclass(frozen=True, slots=True)
class Address:
    route_id: str
    params: tuple[tuple[str, str], ...] = ()

    def __post_init__(self):
        if not isinstance(self.route_id, str) or not _ROUTE.fullmatch(self.route_id):
            raise AddressError("invalid_route")
        keys = [k for k, _ in self.params]
        if len(keys) != len(set(keys)):
            raise AddressError("duplicate_param")
        for key, value in self.params:
            if not isinstance(key, str) or not _KEY.fullmatch(key):
                raise AddressError("invalid_param")
            if not isinstance(value, str):
                raise AddressError("invalid_param")

    def param(self, key):
        return next((v for k, v in self.params if k == key), None)

    def format(self):
        text = SCHEME + self.route_id
        if self.params:
            text += "?" + "&".join(k + "=" + quote(v, safe="") for k, v in self.params)
        return text

    def __str__(self):
        return self.format()


def parse_address(text):
    """Parse ``dd1://route[?k=v&...]``. A bare route id (``hero.viewer``) is accepted too."""
    if not isinstance(text, str):
        raise AddressError("not_text")
    text = text.strip()
    if not text or len(text) > MAX_LENGTH:
        raise AddressError("invalid_length")
    if "://" in text:
        if not text.startswith(SCHEME):
            raise AddressError("invalid_scheme")
        text = text[len(SCHEME):]
    route, _, query = text.partition("?")
    params = []
    if query:
        for part in query.split("&"):
            key, sep, value = part.partition("=")
            if not sep:
                raise AddressError("invalid_param")
            try:
                decoded = unquote(value, errors="strict")
            except UnicodeDecodeError:
                raise AddressError("invalid_param") from None
            params.append((key, decoded))
    return Address(route, tuple(params))
