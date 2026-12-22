"""Resource browser on real files, read only: counts, unresolved references and timings.

    python -X utf8 scripts/resource_browser_probe.py --game <DarkestDungeon folder> [--mods <mods folder>]

Reads through the program's own scanner and ResourceBrowserService and keeps everything in memory.
Nothing is written. Output is a short summary: counts and paths relative to their source, never
absolute paths or file contents.
"""
import argparse
from collections import Counter
from pathlib import Path
import random
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.resource_browser import ResourceBrowserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.backend.services.common.source import SourceService
from dd_viewer.backend.settings.registration import RegistrationRepository, encode_registration
from dd_viewer.shared.contracts.query import PageRequest, Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.identity import SourceStatus, SourceType
from dd_viewer.shared.models.registration import RegistrationSnapshot

EXAMPLES = 12


class _Memory:
    def __init__(self):
        self.data = encode_registration(RegistrationSnapshot(0, ()))

    def load(self):
        return self.data

    def compare_and_swap(self, expected, updated):
        if self.data.fingerprint != expected:
            raise ValueError("stale storage")
        self.data = updated


def timed(call):
    start = time.perf_counter()
    result = call()
    return result, time.perf_counter() - start


def suffix(path):
    name = path.casefold().rsplit("/", 1)[-1]
    return "." + name.split(".", 1)[1] if name.endswith((".darkest", ".json", ".xml")) and "." in name \
        else Path(name).suffix or "(none)"


def main():
    args = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    args.add_argument("--game", type=Path, required=True)
    args.add_argument("--mods", type=Path, help="folder whose direct sub-folders are mods")
    args = args.parse_args()
    roots = [(args.game, SourceType.BASE_GAME, "game")]
    if args.mods:
        roots += [(p, SourceType.LOCAL_MOD, p.name) for p in sorted(args.mods.iterdir()) if p.is_dir()]
    sources, store = SourceService(RegistrationRepository(_Memory())), IndexStore()
    index, names, scopes = IndexService(ScannerService(), ParserService(), store), {}, {}
    for root, kind, name in roots:
        try:
            candidate = sources.preview(root, kind)
            if candidate.status not in (SourceStatus.CANDIDATE, SourceStatus.EMPTY):
                print(f"SOURCE {name}: {candidate.status.value} as {kind.value}, read as a user folder instead")
                candidate = sources.preview(root, SourceType.USER_CUSTOM)
            scope = sources.apply_selected(candidate, confirmed=True)[0]
            (report, committed), seconds = timed(lambda: index.refresh(scope,
                expected_revision=scope.ref.source_revision, generation=0))
        except Exception as error:         # one unreadable source must not hide the others
            print(f"SOURCE {name}: FAILED {type(error).__name__}: {str(error)[:120]}")
            continue
        sid = scope.ref.source_id
        names[sid], scopes[sid] = name, scope
        print(f"SOURCE {name}: committed={committed} files={len(store.list_inventory(sid))} scan={seconds:.1f}s status={report.status.value}")
    service = ResourceBrowserService(store)
    labels = tuple(names.items())

    def ask(**filters):
        result = service.list(Query("resource.list", "english", filters=filters, page_request=PageRequest(1000)), sources=labels)
        if result.status is not ResultStatus.OK:
            sys.exit(f"LIST FAILED {result.status} {result.errors}")
        return result.data

    page, first = timed(ask)
    _, second = timed(ask)
    print(f"LIST files={page.files_total} issues={page.issues_total} first={first:.2f}s again={second:.2f}s")
    print("GROUPS", dict(page.counts))
    everything = [r for offset in range(0, page.files_total, 1000) for r in ask(offset=offset).rows]
    print("OTHER types", Counter(suffix(r.path) for r in everything if r.group == "OTHER").most_common(25))
    print("DATA types", Counter(suffix(r.path) for r in everything if r.group == "DATA").most_common(15))
    for source_id, name in labels:
        found = Counter(r.issue for r in everything if r.source_id == source_id and r.issue)
        if found:
            print(f"ISSUES {name}", dict(found))
    pick = random.Random(1)
    for issue in sorted({r.issue for r in everything if r.issue}):
        rows = [r for r in everything if r.issue == issue]
        print(f"-- {issue}: {len(rows)}; folders", Counter("/".join(r.path.split("/")[:2]) for r in rows).most_common(8))
        for row in pick.sample(rows, min(EXAMPLES, len(rows))):
            missing = ""
            if issue == "PAGE_NOT_FOUND":
                detail = service.detail(row.path, sources=labels, source_id=row.source_id).data
                pages = [r[0] for s in detail.sections if s.title_key.endswith("pages") for r in s.rows if r[1] == "∅"]
                inventory = service._inventory(labels, lambda: False)
                missing = " | " + "; ".join(f"{p} elsewhere: {[f.path for f in inventory.by_name.get(p.casefold(), ())][:3]}"
                    for p in pages[:3])
            print(f"   {names[row.source_id]}: {row.path}{missing}")
    slow, previews, failed = 0.0, Counter(), 0
    for row in pick.sample(everything, min(200, len(everything))):
        query = Query("resource.detail", "english", filters={"path": row.path, "source": str(row.source_id)})
        result, seconds = timed(lambda: service.read(query, allowed_sources=tuple(names), scopes=tuple(scopes.values()),
            cancelled=lambda: False))
        slow, failed = max(slow, seconds), failed + (result.status is not ResultStatus.OK)
        if result.status is ResultStatus.OK and result.data.image is not None:
            previews[result.data.image.status] += 1
    print(f"DETAIL sample=200 failed={failed} slowest={slow:.2f}s previews={dict(previews)}")
    store.close()


if __name__ == "__main__":
    main()
