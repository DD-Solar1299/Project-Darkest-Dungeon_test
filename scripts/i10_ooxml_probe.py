"""Verification-only harness. Synthetic fixtures; no production publishing."""
import hashlib
import importlib.metadata
import json
import platform
import runpy
import sys
from pathlib import Path
from zipfile import ZipFile
from xml.etree import ElementTree as ET

from docx import Document
from openpyxl import load_workbook
from pptx import Presentation
from dd_viewer.backend.services.common.document_pptx import (
    render_pptx, slide_text, render_display_pptx, display_slides)
from dd_viewer.backend.services.common.document_xlsx import (
    render_xlsx, build_tables, render_display_xlsx, display_tables)
from dd_viewer.backend.services.common.document_docx import (
    render_docx, build_layout, render_display_docx, display_layout)
from dd_viewer.backend.services.common.document_compound import build_compound_batch

BASE = "3bbf22c2ebd5b4a51ee03a7541148758b18e7eb9"
ROOT = Path("i10-ooxml-probe-output")

def fixture(module):
    return runpy.run_path("tests/unit/test_document_" + module + ".py")

def package(path):
    with ZipFile(path) as z:
        names = z.namelist()
        assert len(names) == len(set(names)), "duplicate members"
        assert z.testzip() is None, "CRC failure"
        assert "[Content_Types].xml" in names
        for name in names:
            low = name.lower()
            assert not any(x in low for x in ("vbaproject", "/embeddings/", "/activex/", "/externallinks/", "afchunk")), name
            if low.endswith((".xml", ".rels")):
                root = ET.fromstring(z.read(name))
                if low.endswith(".rels"):
                    assert all(e.get("TargetMode", "").lower() != "external" for e in root), name
        return len(names)

def reopen_pptx(path, expected):
    prs = Presentation(path)
    assert (prs.slide_width, prs.slide_height) == (18288000, 10287000)
    actual = tuple(tuple(s.text for s in slide.shapes) for slide in prs.slides)
    assert actual == tuple((p.title, *p.lines) for p in expected)
    for slide, page in zip(prs.slides, expected, strict=True):
        assert [s.name for s in slide.shapes] == ["I10:title", *("I10:" + role for role in page.roles)]
        assert all(s.left >= 0 and s.top >= 0 and s.left+s.width <= prs.slide_width
                   and s.top+s.height <= prs.slide_height for s in slide.shapes)
        for i, a in enumerate(slide.shapes):
            for b in list(slide.shapes)[i+1:]:
                assert (a.top+a.height <= b.top or b.top+b.height <= a.top
                        or a.left+a.width <= b.left or b.left+b.width <= a.left)
    return {"slides": len(actual), "text_shapes": sum(map(len, actual)), "geometry": "PASS"}

def reopen_xlsx(path, expected):
    book = load_workbook(path, data_only=False)
    try:
        assert book.sheetnames == [t.name for t in expected]
        count = 0
        for t in expected:
            ws = book[t.name]
            assert ws.max_row == len(t.rows)
            assert ws.max_column == len(t.rows[0])
            assert ws.freeze_panes == "A2"
            if t.filtered:
                assert ws.auto_filter.ref == ws.dimensions
            for cells, values in zip(ws.iter_rows(), t.rows, strict=True):
                for cell, value in zip(cells, values, strict=True):
                    assert not cell.hyperlink and cell.data_type not in ("f", "e")
                    actual = cell.value
                    if type(value) is float:
                        assert type(actual) in (int, float) and actual == value
                    else:
                        assert type(actual) is type(value) and actual == value
                    if type(value) is str:
                        assert cell.data_type == "s"
                    count += 1
        return {"sheets": len(expected), "cells": count}
    finally:
        book.close()

def reopen_docx(path, expected):
    doc = Document(path)
    paragraphs = [expected.title]
    tables = [(("Property", "Value"), *expected.metadata)]
    order = ["p", "tbl"]
    for s in expected.sections:
        paragraphs.extend((s.heading, s.revision))
        tables.append(s.rows)
        order.extend(("p", "p", "tbl"))
    assert [p.text for p in doc.paragraphs] == paragraphs
    assert [tuple(tuple(c.text for c in r.cells) for r in t.rows) for t in doc.tables] == tables
    tags = [x.tag.rsplit("}", 1)[-1] for x in doc.element.body]
    assert [x for x in tags if x != "sectPr"] == order
    return {"paragraphs": len(paragraphs), "tables": len(tables)}

def main():
    tests = list(ET.parse("i10-ooxml-junit.xml").getroot().iter("testcase"))
    assert len(tests) >= 561
    assert not any(t.find(k) is not None for t in tests for k in ("skipped", "error", "failure"))
    ROOT.mkdir(exist_ok=False)
    formats = {
        "pptx": (render_pptx, slide_text, render_display_pptx, display_slides, reopen_pptx),
        "xlsx": (render_xlsx, build_tables, render_display_xlsx, display_tables, reopen_xlsx),
        "docx": (render_docx, build_layout, render_display_docx, display_layout, reopen_docx),
    }
    compound = fixture("compound")
    town = fixture("town")["fixtures"]()
    plans = {
        "display": fixture("display")["fixture"](),
        "compound": compound["plan"](compound["skill"](), ("effects",)),
        "batch": fixture("batch")["batch"](),
        "town": build_compound_batch(ordered_refs=tuple(r.data.ref for r in town),
                                    results=town, index_revision=7, language="koreana"),
    }
    files = []
    for name in ("generic", *plans):
        for ext, (render, layout, display_render, display_layout_fn, reopen) in formats.items():
            if name == "generic":
                plan = fixture(ext)["fixture"]()
                result, expected = render(plan), layout(plan)
            else:
                plan = plans[name]
                result, expected = display_render(plan), display_layout_fn(plan)
            target = ROOT / (name + "." + ext)
            target.write_bytes(result.content)
            contents = target.read_bytes()
            assert contents == result.content
            count = package(target)
            structure = reopen(target, expected)
            item = {"scenario": name, "format": ext, "file": target.name,
                    "bytes": len(contents), "sha256": hashlib.sha256(contents).hexdigest(),
                    "records": result.record_count, "zip_members": count, "structure": structure,
                    "crc": "PASS", "readback": "PASS", "package_safety": "PASS"}
            files.append(item)
            print(json.dumps(item, ensure_ascii=True))
    assert len(files) == 15
    manifest = {"scope": "SYNTHETIC ONLY; no product release or Office visual verification",
                "source_commit": BASE, "python": sys.version, "platform": platform.platform(),
                "versions": {p: importlib.metadata.version(p) for p in ("python-pptx","openpyxl","python-docx","pytest")},
                "tests": {"passed": len(tests), "failed": 0, "skipped": 0},
                "files": files}
    (ROOT / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("I10_OOXML_DISK_REOPEN_PASS=15/15")

if __name__ == "__main__":
    main()
