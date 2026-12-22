"""Reports: every number checked against small files written here."""
import pytest
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.services.analysis.reports import ReportService
from dd_viewer.backend.services.common.index import IndexService
from dd_viewer.backend.services.common.parser import ParserService
from dd_viewer.backend.services.common.scanner import ScannerService
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.result import ResultStatus
from dd_viewer.shared.models.analysis_reports import SCOPE_BUILD, SCOPE_SOURCES, Size, Word
from dd_viewer.shared.models.identity import SourceType
from tests.unit.test_catalog import put, scope

EFFECT = b'effect: .name "%s" .target "target" .chance %s%%\n'


def load(tmp_path):
    base, mod = scope(tmp_path / "base"), scope(tmp_path / "mod", SourceType.LOCAL_MOD)
    put(base.root, "effects/base.effects.darkest", EFFECT % (b"Same", b"10") + EFFECT % (b"Other value", b"20") + EFFECT % (b"Base only", b"30"))
    put(mod.root, "effects/mod.effects.darkest", EFFECT % (b"Same", b"10") + EFFECT % (b"Other value", b"25") + EFFECT % (b"Mod only", b"30"))
    for root, first, second in ((base.root, b"5", b"7"), (mod.root, b"5", b"8")):
        for hero, damage in ((b"crusader", first), (b"vestal", second)):
            put(root, f"heroes/{hero.decode()}/{hero.decode()}.info.darkest", b'combat_skill: .id "hit" .level 0 .type "melee" .atk 80% .dmg ' + damage
                + b'% .crit 5% .launch 1 .target 1 .effect "Same"\ngeneration: .is_generation_enabled True\n')
    put(base.root, "shared/trinkets/a.entries.trinkets.json", b'{"entries":[{"id":"ring","buffs":["gone"],"hero_class_requirements":[],"rarity":"common","price":1,"limit":1,"origin_dungeon":""}]}')
    put(base.root, "shared/buffs/a.buffs.json", b'{"buffs":[{"id":"held","stat_type":"x","stat_sub_type":"","amount":1}]}')
    store = IndexStore()
    for s in (base, mod):
        assert IndexService(ScannerService(), ParserService(), store).refresh(s, expected_revision=0, generation=0)[1]
    return store, (base, mod)


@pytest.fixture
def ask(tmp_path):
    store, scopes = load(tmp_path)

    def ask(kind="status", scope=SCOPE_BUILD, cancelled=lambda: False, **filters):
        if kind == "compare":
            filters = {"base": str(scopes[0].ref.source_id), "other": str(scopes[1].ref.source_id), **filters}
        return ReportService(store).read(Query(scope, "english", filters={"kind": kind, **filters} if scope == SCOPE_BUILD else {}),
            allowed_sources=tuple(s.ref.source_id for s in scopes), scopes=scopes, cancelled=cancelled)
    ask.scopes = scopes
    return ask


def rows(report):
    return {s.name: [tuple(c.key if isinstance(c, Word) else c for c in r.cells) for r in s.rows] for s in report.sections}


def test_status_counts_files_and_definitions(ask):
    found = rows(ask("status").data)
    root = ask.scopes[0].root
    files = [p for p in root.rglob("*") if p.is_file()]
    assert found["sources"][0][1:3] == (len(files), Size(sum(p.stat().st_size for p in files))) and found["sources"][0][4] == "state.ready"
    assert ("type.effect", 6, 4, 2) in found["types"] and [r for r in found["files"] if r[0] == "kind.HERO_INFO"][0][1] == 4


def test_compare_keeps_each_hero_apart(ask):
    report = ask("compare").data
    found = rows(report)
    assert ("type.effect", 1, 1, 1, 1) in found["differences"] and ("type.combat_skill", 1, 0, 0, 1) in found["differences"]
    assert ("type.combat_skill", "vestal · hit", "hit", "dmg") in found["changed"] and ("type.effect", "Other value", "Other value", "chance") in found["changed"]
    assert found["added"] == [("type.effect", "Mod only", "Mod only")]
    assert all(r.address for s in report.sections if s.name in ("changed", "added") for r in s.rows)


def test_relations_and_checks_agree_with_the_files(ask):
    found = rows(ask("relations").data)
    assert found["most_used"][0][:3] == ("Same", "type.effect", 1)         # both heroes call the skill "hit": one name
    assert ("type.buff", 1, 1) in found["unused"] and ("type.effect", 4, 6) in found["unused"]
    report = ask("checks").data
    found = rows(report)
    assert found["missing"] == [("gone", "type.buff", 1, "ring", "shared/trinkets/a.entries.trinkets.json")] and ("status.missing", 1) in found["problems"]
    assert not report.base_missing and not report.incomplete_sources and found["repeated"] == []


def test_wrong_requests_and_cancel(ask):
    one = str(ask.scopes[0].ref.source_id)
    assert ask("compare", other=one).errors[0].message_key.endswith("source_missing")
    assert ask("compare", other="nobody").status is ResultStatus.ERROR
    assert ask("guide").errors[0].message_key.endswith("error.query") and ask("status", extra=1).status is ResultStatus.ERROR
    assert ask("compare", cancelled=lambda: True).status is ResultStatus.CANCELLED
    assert [s.ready for s in ask(scope=SCOPE_SOURCES).data.sources] == [True, True]
