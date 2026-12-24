"""Turn the downloaded build artifacts into the files of a release: python make_release_files.py <packages> <empty output>

Writes output/files/* (what people download, with SHA256SUMS.txt) and output/notes.md; prints version=<number>.
"""
from hashlib import sha256
from pathlib import Path
import shutil
import sys
import tomllib
import zipfile

ROOT = Path(__file__).resolve().parents[1]
POSIX = {"DD-Viewer-Linux-x86_64": ".tar.gz", "DD-Viewer-macOS-arm64": ".zip", "DD-Viewer-macOS-x86_64": ".zip"}
PLACE = "(올릴 때 채움)"


def main(packages, output):
    version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
    text = (ROOT / "docs/release/RELEASE-NOTES.md").read_text(encoding="utf-8").replace("{version}", version)
    notes = text.split("\n---\n", 1)[1].strip() + "\n"   # above the first line: how to use the draft
    if PLACE not in notes:
        sys.exit("No place for the checksums in the release text")
    files = output / "files"
    files.mkdir(parents=True)
    windows = packages / "DD-Viewer-Windows"
    if not (windows / "DD Viewer" / "DD Viewer.exe").is_file():
        sys.exit("Windows program missing")
    with zipfile.ZipFile(files / f"DD-Viewer-{version}-windows-x64.zip", "w", zipfile.ZIP_DEFLATED) as target:
        for path in sorted(windows.rglob("*")):
            if path.is_file():
                target.write(path, path.relative_to(windows).as_posix())
    for name, ending in POSIX.items():
        # Already packed with its permissions and signature: copied as it is, never packed again.
        shutil.copy2(packages / name / (name + ending), files / (name + ending))
    sums = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(files.iterdir()))
    (files / "SHA256SUMS.txt").write_text(sums, encoding="utf-8", newline="\n")
    (output / "notes.md").write_text(notes.replace(PLACE, sums.strip()), encoding="utf-8", newline="\n")
    print(f"version={version}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
