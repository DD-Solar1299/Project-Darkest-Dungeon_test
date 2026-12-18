"""Synthetic display path tests. No game data or production authorization."""
from dataclasses import replace
from io import BytesIO
from uuid import uuid4

import pytest

from dd_viewer.backend.services.common.document_dataset import FieldSpec, ValueForm, project_selected
from dd_viewer.backend.services.common.document_display import (
    DisplayField, DisplayPlan, SourceTitle, display_records, record_lines, visible_text,
)
from dd_viewer.backend.services.common.document_pptx import display_slides, render_display_pptx
from dd_viewer.backend.services.common.document_xlsx import display_tables, render_display_xlsx
from dd_viewer.backend.services.common.document_docx import display_layout, render_display_docx
from dd_viewer.backend.services.common.document_txt import display_lines, render_display_txt
from dd_viewer.shared.contracts.result import RecordSnapshot, Result, ResultStatus
from dd_viewer.shared.models.identity import RecordRef, RevisionContext, SourceType
from dd_viewer.shared.models.snapshot import Verification


def fixture(source=SourceType.STEAM_MOD, name="합성 골동품"):
    ref = RecordRef("curio", uuid4(), "PRIVATE_ID", source, uuid4(), record_revision=2)
    raw = {"name": name, "condition": "기본 조사", "chance": 0, "outcome": "=1+1",
           "flag": False, "empty": "", "unknown": None, "nested": [1, 2],
           "private": "NOT_SELECTED"}
    specs = tuple(FieldSpec(k, ValueForm.RAW, (k,), "%" if k == "chance" else None)
                  for k in ("name", "condition", "chance", "outcome", "flag", "empty",
                            "unknown", "missing", "nested", "private"))
    labels = ("이름", "조사 조건", "선택 확률", "결과", "실제 조건값", "빈값",
              "불확실", "누락", "복합값")
    fields = tuple(DisplayField(s, label, "조사" if i < 4 else "추가 정보",
                   ("condition", "outcome") if s.key == "chance" else ())
                   for i, (s, label) in enumerate(zip(specs, labels)))
    data = project_selected(scope="single", ordered_refs=(ref,),
        results=(Result(ResultStatus.OK, RecordSnapshot(ref, raw_data=raw),
            revision=RevisionContext(1, 7, 2), verification=Verification.UNVERIFIED),),
        index_revision=7, language="koreana", field_catalog=specs,
        selected_keys=tuple(s.key for s in specs[:-1]))
    return DisplayPlan(data, fields, "name", (SourceTitle(ref.source_id, source, 1, "합성 모드"),))


def test_common_display_values():
    r, = display_records(fixture())
    assert (r.name, r.source, r.title) == ("합성 골동품", "Steam 모드", "합성 모드")
    assert r.warning == "검증 미완료"
    assert [c.text for c in r.cells] == ["기본 조사", "0 %", "=1+1", "false",
        "[빈 문자열]", "[미확인]", "[미기록]", "[미지원]"]
    assert record_lines(r)[0] == "[조사]"
    assert "NOT_SELECTED" not in str(r) and "PRIVATE_ID" not in str(r)


@pytest.mark.parametrize("source, label", [
    (SourceType.BASE_GAME, "원본 게임"), (SourceType.LOCAL_MOD, "로컬 모드"),
    (SourceType.STEAM_MOD, "Steam 모드"), (SourceType.USER_CUSTOM, "커스텀 모드"),
])
def test_source_labels(source, label):
    r, = display_records(fixture(source))
    assert r.source == label
    assert r.title == ("Darkest Dungeon" if source is SourceType.BASE_GAME else "합성 모드")


def test_title_fallback_and_stale():
    p = fixture()
    assert display_records(replace(p, sources=()))[0].title == "모드명 미확인"
    title, = p.sources
    assert "폴더명" in display_records(replace(p, sources=(replace(title, title=None, folder="folder"),)))[0].title
    with pytest.raises(ValueError, match="stale"):
        display_records(replace(p, sources=(replace(title, revision=2),)))
    with pytest.raises(ValueError, match="folder"):
        display_records(replace(p, sources=(replace(title, folder="C:\\secret"),)))


def test_allowlist_and_dependencies():
    p = fixture()
    with pytest.raises(ValueError, match="unapproved"):
        display_records(replace(p, fields=p.fields[:-1]))
    selected = tuple(s for s in p.dataset.selected_fields if s.key != "condition")
    rows = tuple(replace(r, fields=tuple(f for f in r.fields if f.spec.key != "condition"))
                 for r in p.dataset.rows)
    with pytest.raises(ValueError, match="context"):
        display_records(replace(p, dataset=replace(p.dataset, selected_fields=selected, rows=rows)))
    with pytest.raises(ValueError, match="name"):
        display_records(fixture(name=" "))


def test_control_characters():
    assert visible_text("a\nb\\c\u202e") == r"a\u000ab\\c\u202e"
    with pytest.raises(UnicodeError):
        visible_text("\ud800")


def test_four_format_layouts():
    p = fixture()
    slides = display_slides(p)
    x = display_tables(p)
    d = display_layout(p)
    t = display_lines(p)
    joined = [str(slides), str(x), str(d), str(t)]
    assert all("합성 모드" in v and "선택 확률" in v and "미확인" in v for v in joined)
    assert all("NOT_SELECTED" not in v and "PRIVATE_ID" not in v and "Source revision" not in v
               and "PRESENT" not in v for v in joined)
    assert x[1].rows[2][6] == 0 and type(x[1].rows[2][6]) is int
    assert x[1].rows[4][6] is False
    from dd_viewer.backend.services.common.document_pptx import LINES_PER_SLIDE
    assert all(all(i < LINES_PER_SLIDE for i, _ in s.positions) for s in slides)
    assert len(slides) == 1
    assert all("합성 모드" in "".join(s.lines) for s in slides)
    assert all(s.roles[-1] == "value" for s in slides)
    assert [line for s in slides for line, role in zip(s.lines, s.roles) if role == "label"] == [
        c.label for c in display_records(p)[0].cells]


def test_txt_real_bytes():
    p = fixture()
    output = render_display_txt(p)
    assert output.content.decode("utf-8").splitlines() == list(display_lines(p))
    assert b"\r" not in output.content and not output.content.startswith(b"\xef\xbb\xbf")


@pytest.mark.parametrize("library, renderer", [
    ("pptx", render_display_pptx), ("openpyxl", render_display_xlsx), ("docx", render_display_docx),
])
def test_optional_real_file(library, renderer):
    pytest.importorskip(library)
    output = renderer(fixture())
    assert output.content.startswith(b"PK") and output.record_count == 1


def test_pptx_long_display_name_and_source_repeat():
    from dd_viewer.backend.services.common.document_pptx import display_slides
    p = fixture(name="한글" * 45)
    p = replace(p, sources=(replace(p.sources[0], title="모드" * 25),))
    slides = display_slides(p)
    assert slides
    for s in slides:
        context = "".join(line for line, role in zip(s.lines, s.roles) if role == "context")
        assert "한글" * 45 in context and "모드" * 25 in context
        assert "레코드" in s.title
