"""T02-01A: canonical model package and migration-only regression."""
import ast
import subprocess
import sys
from pathlib import Path

import pytest

from dd_viewer.shared.models import DataRecord, HeroData, FileRef, Relation, SourceType, SpineResourceSet

def test_canonical_model_identity():
    from backend.discovery import source_discovery
    from backend.index import store
    from backend.services import hero_service
    from backend.processing import normalizer
    assert source_discovery.FileRef is FileRef
    assert store.HeroData is HeroData
    assert store.Relation is Relation
    assert hero_service.HeroData is HeroData
    assert normalizer.HeroData is HeroData
    for cls in (DataRecord, HeroData, FileRef, Relation, SpineResourceSet):
        assert cls.__module__.startswith("dd_viewer.shared.models.")


def test_no_legacy_model_package_or_imports():
    root = Path(__file__).resolve().parents[2]
    assert not (root / "backend" / "models").exists()
    for folder in (root / "backend", root / "src", root / "tests"):
        for file in folder.rglob("*.py"):
            for node in ast.walk(ast.parse(file.read_text(encoding="utf-8"))):
                names = (
                    [a.name for a in node.names] if isinstance(node, ast.Import)
                    else [node.module or ""] if isinstance(node, ast.ImportFrom)
                    else []
                )
                assert not any(n == "backend.models" or n.startswith("backend.models.") for n in names), file


def test_shared_models_import_in_isolated_process(tmp_path):
    # Existing environment installs dd_viewer with pip before pytest.
    # -I and a temporary cwd prevent checkout/PYTHONPATH from masking packaging errors.
    code = (
        "import sys; "
        "from dd_viewer.shared.models import HeroData; "
        "assert HeroData(data_id='crusader').data_id == 'crusader'; "
        "assert not any(n.split('.')[0] in "
        "{'backend','PySide6','PyQt6','sqlite3'} for n in sys.modules)"
    )
    subprocess.run([sys.executable, "-I", "-c", code], cwd=tmp_path, check=True)


def test_legacy_discovery_does_not_register_save_scope(tmp_path):
    from backend.discovery.source_discovery import SourceDiscovery
    with pytest.raises(ValueError):
        SourceDiscovery().register_root(SourceType.SAVE, tmp_path)
