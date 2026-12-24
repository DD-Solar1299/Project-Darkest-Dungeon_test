"""The files of a release, made from build artifacts laid out as GitHub hands them over."""
from hashlib import sha256
import importlib.util
from pathlib import Path
import zipfile
import pytest

spec = importlib.util.spec_from_file_location("make_release_files", Path(__file__).parents[2] / "scripts/make_release_files.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


def artifacts(root):
    for name, raw in {"DD-Viewer-Windows/DD Viewer/DD Viewer.exe": b"exe", "DD-Viewer-Windows/실행방법.txt": b"how",
            **{f"{n}/{n}{e}": n.encode() for n, e in module.POSIX.items()}}.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_bytes(raw)
    return root


def test_release_files_checksums_and_text(tmp_path, capsys):
    module.main(artifacts(tmp_path / "in"), tmp_path / "out")
    version = capsys.readouterr().out.strip().removeprefix("version=")
    files = {p.name: p for p in (tmp_path / "out/files").iterdir()}
    windows = f"DD-Viewer-{version}-windows-x64.zip"
    assert set(files) == {windows, "SHA256SUMS.txt", *(n + e for n, e in module.POSIX.items())}
    assert set(zipfile.ZipFile(files[windows]).namelist()) == {"DD Viewer/DD Viewer.exe", "실행방법.txt"}
    assert files["DD-Viewer-macOS-arm64.zip"].read_bytes() == b"DD-Viewer-macOS-arm64"
    notes = (tmp_path / "out/notes.md").read_text(encoding="utf-8")
    for name, path in files.items():
        if name != "SHA256SUMS.txt":
            assert f"{sha256(path.read_bytes()).hexdigest()}  {name}" in notes and f"`{name}`" in notes
    assert module.PLACE not in notes


def test_a_missing_program_stops_the_release(tmp_path):
    (tmp_path / "in").mkdir()
    with pytest.raises(SystemExit):
        module.main(tmp_path / "in", tmp_path / "out")
