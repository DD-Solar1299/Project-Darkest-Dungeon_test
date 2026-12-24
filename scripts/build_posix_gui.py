"""Build the Linux folder (.tar.gz) or the macOS app (.zip) in an explicit build directory.

Run in an isolated build venv with the installed project and packaging-posix.lock, on the system the package is for.
A review artifact without a developer signature; release approval is separate.
"""
import argparse
from importlib.metadata import version
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build_windows_gui import GPL_ONLY_QT, add_notices

LINUX_NOTE = """DD Viewer 실행 방법 (리눅스)

1. 압축을 풉니다: tar xzf DD-Viewer-Linux-*.tar.gz
2. 풀린 "DD Viewer" 폴더의 dd-viewer를 실행합니다. Python은 필요 없습니다.

- 켜지지 않으면 터미널에서 ./dd-viewer 를 실행해 나오는 글을 확인하세요.
  Ubuntu·Debian에서 "xcb" 오류가 나오면: sudo apt install libxcb-cursor0
- 한글이 네모로 보이면 한글 글꼴을 설치하세요: sudo apt install fonts-noto-cjk
- glibc 2.35 이상(Ubuntu 22.04 이후)이 필요합니다.
- "_internal" 폴더는 프로그램 부품이니 함께 두세요. dd1-mcp는 AI 프로그램이 부르는 연결 프로그램입니다.
- 게임, 모드, 세이브 원본은 읽기만 합니다.
- 설정, 작업 사본, 오류 기록(logs/dd-viewer.log): ~/.local/share/DDViewer
- DLL 모드는 Proton으로 켠 Windows용 게임에서만 동작합니다.

How to start: extract the archive and run dd-viewer in the "DD Viewer" folder. It needs glibc 2.35 or newer;
if it reports an "xcb" problem, install libxcb-cursor0. Settings and logs are in ~/.local/share/DDViewer.

버전 {version} / 코드 {commit}
"""
MAC_NOTE = """DD Viewer 실행 방법 (macOS 13 이상)

1. ZIP을 풀고 "DD Viewer"를 응용 프로그램 폴더로 옮깁니다.
2. 두 번 누릅니다. Apple에 등록하지 않은 프로그램이라 처음에는 "확인할 수 없음" 창이 나옵니다.
   창을 닫고 시스템 설정 > 개인정보 보호 및 보안 > "그래도 열기"를 누르세요. 한 번만 하면 됩니다.

- macOS판은 시험용입니다. 자동 시험에서 켜지는 것까지만 확인했고, Mac에 설치한 실제 게임으로는 확인하지 못했습니다.
- Apple 칩 Mac은 arm64, Intel Mac은 x86_64 묶음을 받으세요.
- 게임, 모드, 세이브 원본은 읽기만 합니다.
- 설정, 작업 사본, 오류 기록(logs/dd-viewer.log): ~/Library/Application Support/DDViewer
- DLL 모드는 Windows용 게임에서만 동작합니다.

How to start: move "DD Viewer" to Applications and open it. The first time macOS says it cannot verify the
program: close the message, then System Settings > Privacy & Security > Open Anyway.
Experimental: automatic tests only start it; it was not tried with a real game on a Mac.

버전 {version} / 코드 {commit}
"""


def gpl_only_left(package):
    """GPL-only Qt parts still in the package (none is allowed)."""
    names = GPL_ONLY_QT + tuple(n.replace("qt6", "qt") for n in GPL_ONLY_QT if n.startswith("qt6"))
    return [p for p in Path(package).rglob("*") if any(n in p.name.lower() for n in names)]


def add_system_notices(package):
    """Linux packages carry libraries of the build system; put the copyright file of each beside the other licenses."""
    target, listed = Path(package) / "licenses" / "system-libraries", {}
    for path in sorted((Path(package) / "_internal").glob("*.so*")):
        found = subprocess.run(["dpkg", "-S", "*/" + path.name], capture_output=True, text=True).stdout
        owner = re.match(r"([a-z0-9.+-]+)(:\w+)?: ", found)
        text = Path("/usr/share/doc") / owner[1] / "copyright" if owner else None
        if text is not None and text.is_file():
            target.mkdir(parents=True, exist_ok=True)
            shutil.copy2(text.resolve(), target / (owner[1] + ".txt"))
            listed[path.name] = owner[1]
        else:
            print("No system package for", path.name)
    if listed:
        (target / "LIST.txt").write_text("".join(f"{lib}: {owner}.txt\n" for lib, owner in listed.items()), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--commit", default="unknown", help="source commit written in the start note")
    args = parser.parse_args()
    if sys.platform not in ("linux", "darwin") or sys.version_info[:2] != (3, 14):
        parser.error("Use CPython 3.14 on Linux or macOS")
    if version("PySide6") != "6.11.3" or version("pyinstaller") != "6.22.3":
        parser.error("Install the pinned packaging requirements")
    scripts, output, mac = Path(__file__).resolve().parent, args.output.absolute(), sys.platform == "darwin"
    built, ready = output / "built", output / "package"
    ready.mkdir(parents=True)
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--distpath", str(built),
                    "--workpath", str(output / "work"), str(scripts / "dd_viewer_posix.spec")], check=True)
    name = "DD Viewer.app" if mac else "DD Viewer"
    shutil.move(built / name, ready / name)
    left = gpl_only_left(ready)
    if left:
        raise SystemExit(f"GPL-only Qt parts in the package: {left[:5]}")
    add_notices(ready if mac else ready / name, scripts.parent)    # beside the app: its signature covers what is inside
    note = (MAC_NOTE if mac else LINUX_NOTE).format(version=version("dd-viewer"), commit=args.commit)
    (ready / "실행방법.txt").write_text(note, encoding="utf-8")
    if mac:
        subprocess.run(["codesign", "--verify", "--deep", "--strict", str(ready / name)], check=True)
        archive = output / f"DD-Viewer-macOS-{platform.machine()}.zip"
        subprocess.run(["ditto", "-c", "-k", "--norsrc", str(ready), str(archive)], check=True)    # keeps links and modes
    else:
        add_system_notices(ready / name)
        archive = output / f"DD-Viewer-Linux-{platform.machine()}.tar.gz"
        subprocess.run(["tar", "-C", str(ready), "-czf", str(archive), name, "실행방법.txt"], check=True)
    print("Package:", archive, archive.stat().st_size)


if __name__ == "__main__":
    main()
