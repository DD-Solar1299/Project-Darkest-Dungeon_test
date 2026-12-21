"""Cross-host test-only I09/I10 candidate materialization and reopen. Never product export."""
import hashlib
import json
import re
from uuid import UUID
from io import BytesIO
from pathlib import Path
import runpy
import shutil
import sys
from xml.etree import ElementTree as ET
from zipfile import ZipFile

from dd_viewer.backend.services.common.document_pptx import render_pptx
from dd_viewer.backend.services.common.document_xlsx import render_xlsx
from dd_viewer.backend.services.common.document_docx import render_docx
from dd_viewer.backend.services.common.document_txt import render_txt, verify_txt
from dd_viewer.backend.services.common.document_template import DocumentFormat

def digest(raw):
    return hashlib.sha256(raw).hexdigest()

def emit(root):
    root.mkdir(parents=True, exist_ok=False)
    m = runpy.run_path("tests/integration/test_export_staging.py")
    gen = m["scenario"].__wrapped__()
    try:
        scenario = next(gen)
        staging, _, candidate = m["_package_preview"](scenario)
        result = staging.materialize_package_fixture(candidate, confirm=lambda *_: True)
        assert staging.verify_package_fixture(result).matches
        assert not result.export_allowed and result.game_recognition == "NOT_RUN"
        source = staging._root / result.location.folder
        shutil.copytree(source, root / "mod")
        (root / "manifest.json").write_bytes(candidate.manifest)
        assert not (staging._root / staging.destination.folder).exists()
    finally:
        gen.close()
    doc = runpy.run_path("tests/unit/test_document_plan_set.py")
    doc["test_four_format_field_value_parity"]()
    plans = doc["plans"](doc["fixture"]())
    renderers = {DocumentFormat.PPTX: render_pptx, DocumentFormat.XLSX: render_xlsx,
                 DocumentFormat.DOCX: render_docx, DocumentFormat.TXT: render_txt}
    for plan in plans:
        ext = plan.template.format.value.lower()
        out = renderers[plan.template.format](plan)
        (root / ("report." + ext)).write_bytes(out.content)
        print("Actual candidate render/reopen PASS:", ext, len(out.content), digest(out.content))
    print("Actual I09 isolated package materialization and verification PASS")
    project(root)

def mod_projection(root):
    manifest = json.loads((root / "manifest.json").read_bytes())
    assert manifest["kind"] == "I09_FIXTURE_PACKAGE_MANIFEST"
    assert manifest["metadata_profile"] == "TAB_PATH_SIZE_UTF8_FIXTURE_V1"
    assert manifest["output_status"] == "NOT_RUN"
    actual = sorted(p.relative_to(root / "mod").as_posix() for p in (root / "mod").rglob("*") if p.is_file())
    rows = manifest["payload"] + manifest["metadata"]
    assert actual == sorted(row[0] for row in rows)
    for rel, sha, n in rows:
        raw = (root / "mod" / rel).read_bytes()
        assert (digest(raw), len(raw)) == (sha, n)
    # Explicitly exclude only independent fixture identity/provenance fields from equality.
    # Retain every original manifest byte as evidence and validate actual payload against it.
    dynamic = {"workspace_id", "snapshot_sha256", "review_sha256", "stage_sha256"}
    assert str(UUID(manifest["workspace_id"])) == manifest["workspace_id"]
    for key in dynamic - {"workspace_id"}:
        assert re.fullmatch(r"[0-9a-f]{64}", manifest[key]), key
    projected = {k: v for k, v in manifest.items() if k not in dynamic}
    # This scenario selects exactly one independently generated fixture file.
    # Normalize its UUID only, preserving rule type, status, order and all other blockers.
    syntax = [b for b in projected["blockers"] if b.startswith("candidate.syntax.")]
    assert len(syntax) == 1
    match = re.fullmatch(r"candidate\.syntax\.([0-9a-f-]{36}):UNKNOWN", syntax[0])
    assert match and str(UUID(match.group(1))) == match.group(1)
    projected["blockers"] = [
        "candidate.syntax.<fixture-file-id>:UNKNOWN" if b == syntax[0] else b
        for b in projected["blockers"]
    ]
    return projected

def zip_projection(raw):
    out = {}
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        for name in sorted(z.namelist()):
            data = z.read(name)
            if name == "docProps/core.xml":
                node = ET.fromstring(data)
                for tag in ("{http://purl.org/dc/terms/}created", "{http://purl.org/dc/terms/}modified"):
                    for child in node.findall(tag):
                        child.text = "TIME_METADATA_EXCLUDED"
                data = ET.canonicalize(ET.tostring(node, encoding="unicode")).encode("utf-8")
            out[name] = digest(data)
    return out

def project(root):
    from pptx import Presentation
    from openpyxl import load_workbook
    from docx import Document
    doc = runpy.run_path("tests/unit/test_document_plan_set.py")
    plans = {p.template.format.value.lower(): p for p in doc["plans"](doc["fixture"]())}
    from dd_viewer.backend.services.common.document_pptx import slide_text, _check_package as pptx_check
    from dd_viewer.backend.services.common.document_xlsx import build_tables, _check_package as xlsx_check
    from dd_viewer.backend.services.common.document_docx import build_layout, _check_package as docx_check, W
    expected = {"manifest.json", "report.pptx", "report.xlsx", "report.docx", "report.txt", "mod"}
    assert {p.name for p in root.iterdir()} == expected
    proj = {"mod": mod_projection(root), "documents": {}}
    raw = (root / "report.pptx").read_bytes()
    pptx_check(raw)
    prs = Presentation(BytesIO(raw))
    pages = slide_text(plans["pptx"])
    assert tuple(tuple(s.text for s in slide.shapes) for slide in prs.slides) == tuple((p.title, *p.lines) for p in pages)
    proj["documents"]["pptx"] = zip_projection(raw)
    raw = (root / "report.xlsx").read_bytes()
    xlsx_check(raw)
    wb = load_workbook(BytesIO(raw), data_only=False)
    try:
        tables = build_tables(plans["xlsx"])
        assert wb.sheetnames == [t.name for t in tables]
        for t in tables:
            sheet = wb[t.name]
            assert sheet.max_row == len(t.rows) and sheet.max_column == len(t.rows[0])
            assert sheet.freeze_panes == "A2"
            if t.filtered:
                assert sheet.auto_filter.ref == sheet.dimensions
            for cells, values in zip(sheet.iter_rows(), t.rows, strict=True):
                for cell, value in zip(cells, values, strict=True):
                    assert not cell.hyperlink and cell.data_type not in ("f", "e")
                    if type(value) is float:
                        assert type(cell.value) in (int, float) and cell.value == value
                    else:
                        assert type(cell.value) is type(value) and cell.value == value
                    if type(value) is str:
                        assert cell.data_type == "s"
    finally:
        wb.close()
    proj["documents"]["xlsx"] = zip_projection(raw)
    raw = (root / "report.docx").read_bytes()
    docx_check(raw)
    actual = Document(BytesIO(raw))
    layout = build_layout(plans["docx"])
    paragraphs = [layout.title]
    tables = [(("Property", "Value"), *layout.metadata)]
    order = ["p", "tbl"]
    for section in layout.sections:
        paragraphs.extend((section.heading, section.revision))
        tables.append(section.rows)
        order.extend(("p", "p", "tbl"))
    assert [p.text for p in actual.paragraphs] == paragraphs
    assert [tuple(tuple(c.text for c in r.cells) for r in t.rows) for t in actual.tables] == tables
    assert [n.tag[len(W):] for n in actual.element.body if n.tag != W+"sectPr"] == order
    proj["documents"]["docx"] = zip_projection(raw)
    raw = (root / "report.txt").read_bytes()
    verify_txt(raw, plans["txt"])
    proj["documents"]["txt"] = digest(raw)
    print("Transferred package/4 documents verified and reopened:", root.name)
    return proj

def consume(root):
    names = {"exports-windows-x64", "exports-linux-x64", "exports-macos-arm64", "exports-macos-intel"}
    assert {p.name for p in root.iterdir()} == names
    projections = {name: project(root / name) for name in sorted(names)}
    first = next(iter(projections.values()))
    for name, p in projections.items():
        assert p["mod"] == first["mod"], ("mod", name)
        for ext in ("pptx", "xlsx", "docx", "txt"):
            assert p["documents"][ext] == first["documents"][ext], (ext, name)
    print("Four producers x five artifact types: 20 cross-host comparisons PASS")

if __name__ == "__main__":
    cmd, path = sys.argv[1:]
    if cmd == "emit":
        emit(Path(path))
    elif cmd == "consume":
        consume(Path(path))
    else:
        raise ValueError(cmd)
