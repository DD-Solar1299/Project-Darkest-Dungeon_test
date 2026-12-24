"""Copy the publishable part of this repository into an empty folder (for the public DD-Viewer repository).

    python scripts/make_public_source.py <empty folder>

Only tracked files are copied. Research notes, internal plans and old probes stay out; the copy is refused
when a file still names an internal place.
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
KEEP_FOLDERS = ("src/", "tests/", "licenses/", "docs/api/", ".github/ISSUE_TEMPLATE/")
KEEP_FILES = {
    ".gitignore", ".python-version", "LICENSE", "THIRD_PARTY_NOTICES.md", "pyproject.toml", "requirements.txt",
    "requirements-windows.lock", "packaging-windows.lock", "packaging-posix.lock",
    ".github/workflows/ci.yml", ".github/workflows/windows-package.yml", ".github/workflows/posix-package.yml",
    ".github/workflows/release.yml", "docs/release/RELEASE-NOTES-0.2.0.md",
    *(f"scripts/{name}" for name in (
        "build_posix_gui.py", "build_theme_images.py", "build_windows_gui.py", "check_mcp_program.py",
        "check_test_parts.py", "dd_viewer_posix.spec", "make_release_files.py", "verify_installed_wheel.py", "windows_gui_entry.py",
        "windows_mcp_entry.py")),
}
# These test the old backend/ folder and this script, which stay here.
LEFT_OUT = {"tests/test_phase1_not_implemented.py", "tests/unit/test_shared_package_boundary.py",
            "tests/unit/test_public_source.py"}
RENAMED = {"docs/release/PUBLIC-README.md": "README.md"}
INTERNAL = re.compile(r"Project-Darkest-Dungeon|DD1-Mod-Tool-Research|notion\.(?:com|so)|claude\.ai/|@gmail\.com", re.I)


def chosen(names):
    """{tracked name: name in the copy}"""
    return {n: RENAMED.get(n, n) for n in names
            if n not in LEFT_OUT and (n in RENAMED or n in KEEP_FILES or n.startswith(KEEP_FOLDERS))}


def internal_mentions(path):
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return []
    return [number for number, line in enumerate(lines, 1) if INTERNAL.search(line)]


def main(target):
    names = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT, check=True, capture_output=True).stdout.decode().split("\0")
    files = chosen(filter(None, names))
    missing = (KEEP_FILES | set(RENAMED)) - set(files)
    found = [f"{name}:{line}" for name in files for line in internal_mentions(ROOT / name)]
    if missing or found:
        sys.exit("Not copied. Missing: " + (", ".join(sorted(missing)) or "-") + " / internal names: " + (", ".join(found) or "-"))
    if target.exists() and any(p.name != ".git" for p in target.iterdir()):
        sys.exit(f"Not empty: {target}")
    for name, new in files.items():
        (target / new).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, target / new)
    print(f"{len(files)} files copied to {target}")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
