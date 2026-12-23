"""Colour names of the registered sources and the translations that use them (read only)."""
from collections import Counter
import re
from dd_viewer.backend.parser.colours import is_colours, read
from dd_viewer.backend.resources.media import read_media
from dd_viewer.shared.contracts.result import Result, ResultStatus
from dd_viewer.shared.models.identity import SourceType
from dd_viewer.shared.models.snapshot import Verification
from dd_viewer.shared.models.text_colours import MAX_USES, ColourPage, ColourUse, ColourUses

MAX_FILE = 4 * 1024 * 1024
_TAG = re.compile(r"\{colour_start\|([^{}|]+)\}")


class TextColourService:
    def __init__(self, store):
        self._store = store

    def _language(self, wanted, sources):
        """The asked language when any source has texts in it, else English."""
        wanted = (wanted or "").casefold()
        return wanted if any(wanted in self._store.localization_languages(s) for s, _ in sources) else "english"

    def colours(self, language, sources, scopes, cancelled):
        by_id = {s.ref.source_id: s for s in scopes}
        revision, defs, bad, uses = self._store.revision, [], [], Counter()
        language = self._language(language, sources)
        for source_id, label in sources:
            for entry in self._store.list_inventory(source_id):
                if not is_colours(entry.ref.path):
                    continue
                try:
                    raw = read_media(by_id[source_id], entry.ref, max_bytes=MAX_FILE)
                except (OSError, ValueError):
                    bad.append(entry.ref.path)
                    continue
                defs += read(raw, entry.ref.path, source_id=source_id, source_label=label,
                    base=entry.ref.source is SourceType.BASE_GAME)
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            for _, _, _, text in self._store.localization_rows(source_id, (language,)):
                if "{colour_start|" in text:
                    uses.update(set(_TAG.findall(text)))
        return Result(ResultStatus.OK, ColourPage(tuple(defs), tuple(sorted(uses.items())), language, revision, tuple(bad)),
            verification=Verification.UNVERIFIED)

    def uses(self, name, language, sources, cancelled):
        language, tag = self._language(language, sources), "{colour_start|" + str(name) + "}"
        rows, total = [], 0
        for source_id, label in sources:
            if cancelled():
                return Result(ResultStatus.CANCELLED)
            for path, _, key, text in self._store.localization_rows(source_id, (language,)):
                if tag in text:
                    total += 1
                    if len(rows) < MAX_USES:
                        rows.append(ColourUse(key, text, path, label))
        return Result(ResultStatus.OK, ColourUses(str(name), language, tuple(rows), total), verification=Verification.UNVERIFIED)
