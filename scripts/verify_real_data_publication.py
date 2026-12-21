"""Opt-in actual Base Game publication and static hero smoke; no game writes.

Use a clean venv with the wheel built from the exact checkout. This is not a
whole-tree integrity check, a nine-file policy acceptance test, or GUI/UAT.
No game paths, names, raw data or exception messages are emitted.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess
import sys
from time import monotonic


class Blocked(Exception):
    pass


def require(condition, reason):
    if not condition:
        raise Blocked(reason)


def emit(stage, **values):
    print(json.dumps({"stage": stage, **values}, sort_keys=True), flush=True)


def verify(args):
    from dd_viewer import bootstrap
    from dd_viewer.shared.contracts.query import PageRequest, Query
    from dd_viewer.shared.contracts.read_session import ReadCommand, ReadOperation as R
    from dd_viewer.shared.contracts.result import ResultStatus as S
    from dd_viewer.shared.models.identity import SourceType

    require(Path(bootstrap.__file__).resolve().is_relative_to(Path(sys.prefix).resolve()),
            "installed_wheel_required")
    checkout = subprocess.run(
        ["git", "-C", str(Path(__file__).resolve().parent.parent), "rev-parse", "HEAD"],
        check=True, capture_output=True, text=True, timeout=15).stdout.strip()
    require(checkout == args.expected_head, "checkout_mismatch")
    emit("environment", checkout=checkout, python=sys.version.split()[0],
         installed_module=True, wheel_provenance="operator_must_verify")
    session = bootstrap.create_read_session()
    deadline = monotonic() + args.timeout
    allowed = (SourceType.BASE_GAME,)

    def run(op, **fields):
        start = monotonic()
        result = session.execute(ReadCommand(op, **fields), lambda: monotonic() >= deadline)
        emit(op.value, status=result.status.value, seconds=round(monotonic() - start, 3),
             warning_keys=[w.message_key for w in result.warnings],
             error_codes=[e.code.value for e in result.errors])
        return result

    try:
        preview = run(R.PREVIEW, path=str(args.game_root), source_type=allowed[0])
        require(preview.status is S.OK and preview.data is not None, "preview_failed")
        registered = run(R.REGISTER, token=preview.data.token, confirmed=True)
        require(registered.status is S.OK and registered.data is not None
                and registered.data.refresh_ref is not None, "registration_failed")
        source = registered.data.refresh_ref
        refresh = run(R.REFRESH, source_id=source.source_id,
                      source_revision=source.source_revision, confirmed=True)
        require(refresh.data is not None, "refresh_no_result")
        rows = [row for row in refresh.data.rows if row.ref.source_id == source.source_id]
        emit("publication", message_key=refresh.data.message_key,
             scan_state=rows[0].scan_state if len(rows) == 1 else "UNKNOWN",
             committed_files=rows[0].committed_files if len(rows) == 1 else None)
        require(refresh.status is S.OK and refresh.data.message_key == "source.refresh_committed"
                and len(rows) == 1 and rows[0].scan_state == "READY"
                and type(rows[0].committed_files) is int and rows[0].committed_files > 0,
                "index_not_published")

        cursor = None
        revision = total = None
        heroes = []
        seen = set()
        for _ in range(50):
            listing = run(R.VIEW_LIST, query=Query("hero_list", args.language,
                          page_request=PageRequest(24, cursor)), source_types=allowed)
            require(listing.status in (S.OK, S.PARTIAL) and listing.data is not None,
                    "hero_list_failed")
            page = listing.data
            require(page.index_revision > 0 and page.total is not None and page.total > 0,
                    "hero_coverage_unknown")
            if revision is None:
                revision, total = page.index_revision, page.total
            require(page.index_revision == revision and page.total == total,
                    "hero_list_revision_or_total_changed")
            for row in page.items:
                ref = row.record_ref
                require(ref.source_id == source.source_id and ref.source == allowed[0]
                        and ref.entity_type == "hero_class" and ref.record_id not in seen,
                        "hero_identity_mismatch")
                seen.add(ref.record_id)
                heroes.append(ref)
            cursor = page.next_cursor
            if cursor is None:
                break
        require(cursor is None and len(heroes) == total and total > 0, "hero_pagination_incomplete")
        emit("hero_list_coverage", index_revision=revision, count=total)

        art = Counter()
        for ref in heroes[:args.detail_limit]:
            detail = run(R.HERO_DETAIL, record_ref=ref, source_types=allowed,
                         expected_index_revision=revision, hero_language=args.language)
            require(detail.status in (S.OK, S.PARTIAL) and detail.data is not None,
                    "hero_detail_failed")
            data = detail.data
            require(data.detail.record.ref == ref and not data.detail.record.metadata["stale"]
                    and data.projection is not None and detail.revision is not None
                    and detail.revision.index_revision == revision, "hero_detail_not_exact")
            require(data.runtime_status == "BLOCKED_A03", "unexpected_runtime_state")
            art[data.art_status] += 1
        emit("static_detail_sample", checked=min(len(heroes), args.detail_limit),
             total=total, art_status_counts=dict(art), runtime="BLOCKED_A03")
    finally:
        session.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game-root", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--confirm-readonly", action="store_true", required=True)
    parser.add_argument("--language", choices=("english", "koreana"), default="koreana")
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("--detail-limit", type=int, default=3)
    args = parser.parse_args()
    if (not args.game_root.is_absolute() or ".." in args.game_root.parts
            or not 60 <= args.timeout <= 3600 or not 1 <= args.detail_limit <= 24
            or len(args.expected_head) != 40
            or any(c not in "0123456789abcdef" for c in args.expected_head)):
        parser.error("absolute source path, exact SHA and bounded arguments required")
    try:
        verify(args)
    except Blocked as error:
        emit("result", status="BLOCKED", reason=str(error))
        return 1
    except Exception as error:
        emit("result", status="ERROR", exception_type=type(error).__name__)
        return 1
    emit("result", status="PUBLICATION_AND_STATIC_SAMPLE_PASS",
         scope="not_full_policy_or_release_acceptance")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
