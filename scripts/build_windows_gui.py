"""Build a console-free Windows folder distribution in an explicit build directory.

Run in an isolated build venv with the installed project and packaging-windows.lock.
This is a review artifact; signing and creator release approval are separate.
"""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys
from importlib.metadata import version

# Qt add-ons offered under GPL-3.0 or a commercial license only, never LGPL
# (https://doc.qt.io/qt-6.11/licensing.html). PyInstaller collects some of them as plugins even
# though this program does not use them.
GPL_ONLY_QT=("virtualkeyboard","qt6canvaspainter","qt6coap","qt6graphs","qt6grpc","qt6httpserver",
    "qt6lottie","qt6mqtt","qt6networkauth","qt6qmlcompiler","qt6quick3d","qt6quicktimeline",
    "qt6waylandcompositor")


def remove_gpl_only_qt(package):
    """Delete GPL-only Qt libraries from the built folder. Returns the removed relative paths."""
    removed=[]
    for path in sorted(Path(package).rglob("*")):
        if (path.is_file() or path.is_symlink()) and any(name in path.name.lower() for name in GPL_ONLY_QT):
            removed.append(path.relative_to(package).as_posix())
            path.unlink()
    return removed


def add_notices(package,repository):
    """Put the license notices next to the executable, where the recipient can find them."""
    for name in ("LICENSE","THIRD_PARTY_NOTICES.md"):
        shutil.copy2(Path(repository)/name,Path(package)/name)
    shutil.copytree(Path(repository)/"licenses",Path(package)/"licenses",dirs_exist_ok=True)


START_NOTE="""DD Viewer 실행 방법

1. 받은 ZIP 파일을 마우스 오른쪽 단추로 누르고 "압축 풀기"를 고릅니다.
   (ZIP 안에서 바로 실행하면 켜지지 않습니다.)
2. 풀린 "DD Viewer" 폴더를 엽니다.
3. "DD Viewer.exe"를 두 번 누릅니다. Python이나 다른 설치는 필요 없습니다.

- "Windows의 PC 보호" 창이 나오면 "추가 정보" > "실행"을 누릅니다.
  아직 서명하지 않은 프로그램이라 나오는 안내입니다.
- "_internal" 폴더는 프로그램 부품입니다. exe만 따로 옮기지 마세요.
- 바탕 화면에서 켜려면 "DD Viewer.exe"의 바로 가기를 만드세요.
- 게임, 모드, 세이브 원본은 읽기만 합니다.
- 오류가 나면 이 파일을 보내 주세요: %LOCALAPPDATA%\\DDViewer\\logs\\dd-viewer.log
- 지우려면 폴더를 삭제합니다. 설정과 작업 사본은 %LOCALAPPDATA%\\DDViewer 에 남습니다.

버전 {version} / 코드 {commit}
"""


def add_start_note(folder,app_version,commit):
    """Write the how-to-start note beside the program folder (BOM so old Notepad reads it)."""
    (Path(folder)/"실행방법.txt").write_text(START_NOTE.format(version=app_version,commit=commit),encoding="utf-8-sig")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--commit',default='unknown',help='source commit written in the start note')
    args=parser.parse_args()
    if sys.platform!='win32' or sys.version_info[:3]!=(3,14,10):
        parser.error('Use Windows x64 CPython 3.14.10')
    if version('PySide6')!='6.11.3' or version('pyinstaller')!='6.22.3':
        parser.error('Install the pinned packaging requirements')
    root=Path(__file__).resolve().parent
    output=args.output.absolute()
    output.mkdir(parents=True,exist_ok=True)
    subprocess.run([sys.executable,'-m','PyInstaller','--noconfirm','--windowed','--onedir','--noupx',
        '--name','DD Viewer','--distpath',str(output/'dist'),'--workpath',str(output/'work'),
        '--specpath',str(output),'--collect-data','dd_viewer.frontend',
        '--collect-data','dd_viewer.modules','--collect-submodules','dd_viewer',  # screens are imported by name
        '--collect-data','docx','--collect-data','pptx',  # their blank document templates
        '--copy-metadata','dd-viewer',
        str(root/'windows_gui_entry.py')],check=True)
    package=output/'dist'/'DD Viewer'
    for name in remove_gpl_only_qt(package):
        print('Removed GPL-only Qt file:',name)
    add_notices(package,root.parent)
    add_start_note(package.parent,version('dd-viewer'),args.commit)


if __name__=='__main__':main()
