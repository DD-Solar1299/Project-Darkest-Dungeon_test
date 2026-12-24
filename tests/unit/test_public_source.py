"""The public copy leaves research and internal plans out."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "make_public_source.py"
spec = spec_from_file_location("make_public_source", SCRIPT)
public = module_from_spec(spec)
spec.loader.exec_module(public)


def test_only_publishable_files_are_chosen():
    names = ["README.md", "AGENTS.md", "docs/architecture/x.md", "docs/release/PUBLIC-README.md", "docs/api/a.md",
             "src/dd_viewer/a.py", "scripts/skin_probe.py", "scripts/build_windows_gui.py", ".github/workflows/ipc-probe.yml"]
    assert public.chosen(names) == {"docs/release/PUBLIC-README.md": "README.md", "docs/api/a.md": "docs/api/a.md",
                                    "src/dd_viewer/a.py": "src/dd_viewer/a.py", "scripts/build_windows_gui.py": "scripts/build_windows_gui.py"}


def test_internal_names_are_found(tmp_path):
    page = tmp_path / "a.md"
    page.write_text("fine\nsee https://claude.ai/" + "x\n", encoding="utf-8")
    assert public.internal_mentions(page) == [2]
