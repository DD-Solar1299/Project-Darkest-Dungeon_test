"""A10: preference identities only. Never resolves records or calls index/A09."""
from dataclasses import replace
from datetime import datetime,timezone
from dd_viewer.shared.models.preferences import FavoriteTarget,FavoriteKind,FavoriteEntry,Pin
from dd_viewer.shared.models.identity import require_revision,require_text
from dd_viewer.shared.contracts.result import Result,ResultStatus
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity


def error(code,key):
    return Result(ResultStatus.ERROR,errors=(ErrorInfo(code,ErrorCategory.IDENTITY,Severity.ERROR,key),))


class FavoriteService:
    def __init__(self,storage,*,menu_routes=()):
        self._storage=storage
        self._menu_routes=frozenset(menu_routes)

    def snapshot(self):
        return Result(ResultStatus.OK,self._storage.favorites())

    def list(self,kind=None):
        if kind is not None and not isinstance(kind,FavoriteKind):
            return error(ErrorCode.INVALID_INPUT,"favorites.kind")
        return Result(ResultStatus.OK,tuple(e for e in self._storage.favorites().entries if kind is None or e.target.kind is kind))

    def _edit(self,target,expected_revision,add):
        prior=self._storage.favorites()
        if type(expected_revision) is not int or prior.revision!=expected_revision:
            return error(ErrorCode.STALE_REVISION,"favorites.stale")
        if not isinstance(target,FavoriteTarget):
            return error(ErrorCode.INVALID_INPUT,"favorites.target")
        entries=prior.entries
        exists=any(e.target.key==target.key for e in entries)
        if add:
            if target.kind is FavoriteKind.MENU_ROUTE and target.route_id not in self._menu_routes:
                return error(ErrorCode.UNSUPPORTED,"favorites.route")
            if not exists:
                entries=(*entries,FavoriteEntry(target,datetime.now(timezone.utc).isoformat()))
        else:
            entries=tuple(e for e in entries if e.target.key!=target.key)
        if entries==prior.entries:
            return Result(ResultStatus.OK,prior)
        try:
            updated=replace(prior,revision=prior.revision+1,entries=entries)
            self._storage.replace_favorites(prior,updated)
        except (ValueError,OSError):
            return error(ErrorCode.CONFLICT,"favorites.not_applied")
        return Result(ResultStatus.OK,updated)

    def add(self,target,*,expected_revision):
        return self._edit(target,expected_revision,True)

    def remove(self,target,*,expected_revision):
        return self._edit(target,expected_revision,False)

    def set_pin(self,pin,enabled,*,expected_revision):
        prior=self._storage.favorites()
        if type(expected_revision) is not int or prior.revision!=expected_revision:
            return error(ErrorCode.STALE_REVISION,"pins.stale")
        if not isinstance(pin,Pin) or type(enabled) is not bool:
            return error(ErrorCode.INVALID_INPUT,"pins.invalid")
        if enabled:
            pins=prior.pins if any(p.key==pin.key for p in prior.pins) else (*prior.pins,pin)
        else:
            pins=tuple(p for p in prior.pins if p.key!=pin.key)
        if pins==prior.pins:
            return Result(ResultStatus.OK,prior)
        try:
            updated=replace(prior,revision=prior.revision+1,pins=pins)
            self._storage.replace_favorites(prior,updated)
        except (ValueError,OSError):
            return error(ErrorCode.CONFLICT,"pins.not_applied")
        return Result(ResultStatus.OK,updated)

    def list_pins(self,view):
        if not isinstance(view,str) or not view.strip():
            return error(ErrorCode.INVALID_INPUT,"pins.view")
        return Result(ResultStatus.OK,tuple(p for p in self._storage.favorites().pins if p.view==view))
