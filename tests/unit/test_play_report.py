"""Play and challenge reports: synthetic saves only (tmp_path)."""
import pytest
from dd_viewer.backend.save.dson import string_hash
from dd_viewer.backend.services.analysis.play_report import PlayReportService, SaveFolderError
from dd_viewer.backend.services.common.resume import MISSION_EVENT_RTTI
from dd_viewer.shared.models.analysis_reports import Change, ReportKind, Word
from dd_viewer.shared.models.play_report import ChallengeRule, judge
from tests.unit._dson_writer import B, I, S, encode
from tests.unit.test_save_resume import campaign, estate, hero, roster, write_profile


def game(mode="base", mods=("Mod A", "Mod B")):
    return encode({"base_root": {"estatename": S("Our Estate"), "game_mode": S(mode),
        "applied_ugcs_1_0": {str(i): {"name": S(n), "source": S("Steam")} for i, n in enumerate(mods)}}})


def later_campaign():
    event = lambda place, won, *heroes: {"rtti": I(MISSION_EVENT_RTTI), "dungeon_type": I(string_hash(place)), "difficulty": I(3), "length": I(1),
        "start": B(False), "success": B(won), "heroes": {str(i): {"name": S(n), "died": B(d)} for i, (n, d) in enumerate(heroes)}}
    return encode({"base_root": {"total_weeks": I(20), "chapters": {"0": {"0": event("weald", True, ("Reynauld", False), ("Paras", True))},
        "1": {"0": event("weald", False, ("Reynauld", False)), "1": event("some_mod_place", True, ("Reynauld", False))}}}})


def save(folder, **files):
    folder.parent.mkdir(exist_ok=True)
    return write_profile(folder, **{"persist.roster.json": roster(), "persist.estate.json": estate(), "persist.campaign_log.json": campaign(),
        "persist.game.json": game(), **{k.replace("_json", ".json").replace("persist_", "persist."): v for k, v in files.items()}})


def rows(report):
    return {s.name: [tuple(c.key if isinstance(c, Word) else c for c in r.cells) for r in s.rows] for s in report.sections}


def test_play_counts_and_compares_two_saves(tmp_path):
    first, second = save(tmp_path / "a" / "profile_0"), save(tmp_path / "b" / "profile_0", persist_campaign_log_json=later_campaign(),
        persist_game_json=game(mods=("Mod B",)))
    before = {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()}
    report = PlayReportService().make(ReportKind.PLAY, [str(first), str(second)])
    found = rows(report)
    assert report.sources == ("a/profile_0", "b/profile_0") and report.index_revision is None
    overview = {r[0]: r[1:] for r in found["save_overview"]}
    assert overview["save.estate"] == ("Our Estate", "Our Estate") and overview["save.weeks"] == (17, Change(20, 3))
    assert overview["save.expeditions"] == (1, Change(3, 2)) and overview["save.failures"] == (0, Change(1, 1))
    assert overview["save.living"] == (3, Change(3, 0)) and overview["save.deaths"] == (1, Change(1, 0))
    places = [r for r in found["save_places"] if r[0] == "b/profile_0"]
    assert places == [("b/profile_0", "weald", 2, 1, 1, 0, 1), ("b/profile_0", f"#{string_hash('some_mod_place')}", 1, 1, 0, 0, 0)]
    assert found["save_missions"][1][:2] == ("b/profile_0", 3) and found["save_missions"][3][6] == "Reynauld, Paras †"
    assert ("b/profile_0", "Reynauld", 3, 0) in found["save_party"]
    assert found["save_resources"][0] == ("gold", 4250, Change(4250, 0))
    assert found["save_mods"] == [("Mod A", "save.used", "save.not_used"), ("Mod B", "save.used", "save.used")]
    assert {p: p.read_bytes() for p in tmp_path.rglob("*") if p.is_file()} == before


def test_missing_values_stay_unknown_and_modes_are_not_compared(tmp_path):
    first = save(tmp_path / "one")
    second = save(tmp_path / "two", persist_game_json=game("radiant"), persist_campaign_log_json=b"broken")
    found = rows(PlayReportService().make(ReportKind.PLAY, [str(first), str(second)]))
    overview = {r[0]: r[1:] for r in found["save_overview_modes"]}
    assert overview["save.weeks"] == (17, "save.unknown") and overview["save.living"] == (3, 3)     # no difference between modes
    assert ("two", "persist.campaign_log.json", "file_state.unreadable") in [r[:3] for r in found["save_files"]]
    empty = tmp_path / "empty"
    empty.mkdir()
    for folder in (empty, tmp_path / "nowhere"):
        with pytest.raises(SaveFolderError):
            PlayReportService().make(ReportKind.PLAY, [str(folder)])
    with pytest.raises(ValueError):
        PlayReportService().make(ReportKind.PLAY, [str(first), str(first)])


def test_challenge_verdicts(tmp_path):
    service = PlayReportService()
    state = service.load(str(save(tmp_path / "p")))
    verdict = lambda rule, value, s=state: judge(s, ChallengeRule(rule, value))
    assert verdict("weeks", 17) == ("met", 17) and verdict("weeks", 16) == ("broken", 17)
    assert verdict("roster", 2) == ("broken", 3) and verdict("same_class", 1) == ("met", 1)
    assert verdict("no_classes", ("Crusader",)) == ("broken", "crusader")
    # One hero's class is only a number here, so a clean result cannot be claimed.
    assert verdict("no_classes", ("vestal",))[0] == "unknown" and verdict("only_classes", ("crusader", "highwayman"))[0] == "unknown"
    assert verdict("only_classes", ("crusader",)) == ("broken", "highwayman")
    assert verdict("deaths", 0) == ("broken", 1) and verdict("failures", 0) == ("met", 0)
    assert verdict("successes", 1) == ("reached", 1) and verdict("successes", 5) == ("going", 1)
    (tmp_path / "p" / "persist.campaign_log.json").unlink()
    (tmp_path / "p" / "persist.roster.json").write_bytes(encode({"base_root": {"heroes": {"1": hero("A", "crusader", 1.0, 0.0, status=99)}}}))
    unknown = service.load(str(tmp_path / "p"))
    assert {verdict(r, 0, unknown) for r in ("weeks", "deaths", "failures", "successes", "roster")} <= {("unknown", None), ("met", 0)}
    assert verdict("roster", 0, unknown)[0] == verdict("weeks", 0, unknown)[0] == "unknown"
    found = rows(service.make(ReportKind.CHALLENGE, [str(tmp_path / "p")], (ChallengeRule("weeks", 3),)))
    assert found["challenge_total"] == [("p", 0, 0, 1, 0, "save.unknown")]


def test_rule_sets_live_in_app_data(tmp_path):
    rules = (ChallengeRule("weeks", 80), ChallengeRule("no_classes", ("vestal",)))
    service = PlayReportService(tmp_path / "app")
    assert service.keep_rules(" Mine ", rules) and not service.keep_rules("", rules)
    assert PlayReportService(tmp_path / "app").rule_sets() == {"Mine": rules}
    assert service.keep_rules("Mine", ()) and not PlayReportService(tmp_path / "app").rule_sets()
    next((tmp_path / "app").rglob("*.json")).write_text('{"schema_version":1,"sets":{"x":{"weeks":"many"}}}')
    assert not PlayReportService(tmp_path / "app").rule_sets()
    for rule in (("weeks", -1), ("weeks", True), ("none", 1), ("no_classes", ())):
        with pytest.raises(ValueError):
            ChallengeRule(*rule)
