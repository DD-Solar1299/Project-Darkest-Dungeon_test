import pytest
from dd_viewer.backend.services.common.glossary import GlossaryService
from dd_viewer.shared.models.glossary import Term, TermFinder


def term(source, target, reference="english", language="koreana", **more):
    return Term(reference, language, source, target, **more)


def test_finder():
    lady, crusader, vow, dot = term("The lady", "숙녀"), term("Crusader", "성전사"), term("Crusader Vow", "성전사의 맹세"), term("+1 Speed", "속도 +1")
    finder = TermFinder((lady, crusader, vow, dot), "english")
    assert finder.find("the {colour_start|x}Lady{colour_end} and the crusader's CRUSADER VOW") == (lady, crusader, vow)
    assert finder.find("Crusaders, ladylike: gives +1 speed.") == (dot,) and finder.find("") == ()
    assert finder.missing("The Lady, Crusader", "숙녀와 {colour_start|x}성전사{colour_end}") == ()
    assert finder.missing("The Lady, Crusader", "여자와 성전사") == (lady,)
    # Korean adds particles to a word; Japanese has no spaces at all.
    assert TermFinder((term("성전사", "Crusader", "koreana", "english"),), "koreana").find("이 성전사는")
    assert TermFinder((term("騎士", "Knight", "japanese", "english"),), "japanese").find("古い騎士の剣")


def test_list_and_files(tmp_path):
    service = GlossaryService(tmp_path)
    first = term("Bone", "뼈", fixed=True, note="적")
    service.put(first)
    service.put(term("Bones", "뼈들"), first)
    assert [t.source for t in service.terms("English", "koreana")] == ["Bones"]
    assert service.add_new((term("BONES", "다른 말"), term("=A1", "식"), term("x", "y", language="german"))) == 2
    assert [(t.source, t.target) for t in GlossaryService(tmp_path).terms("english", "koreana")] == [("=A1", "식"), ("Bones", "뼈들")]
    raw = service.export_csv("english", "koreana")
    assert b"'=A1" in raw
    terms, bad = service.read_csv(raw + 'only,\r\n"a, b",가,1,메모\r\n'.encode(), "english", "koreana")
    assert [(t.source, t.target, t.fixed, t.note) for t in terms] == [("=A1", "식", False, ""), ("Bones", "뼈들", False, ""), ("a, b", "가", True, "메모")]
    assert bad == 1
    service.remove(service.terms("english", "koreana"))
    assert not service.terms("english", "koreana") and service.terms("english", "german")
    (tmp_path / "glossary.json").write_text("{broken")
    broken = GlossaryService(tmp_path)
    with pytest.raises(OSError):
        broken.put(first)
    assert broken.load_failed and (tmp_path / "glossary.json").read_text() == "{broken"
