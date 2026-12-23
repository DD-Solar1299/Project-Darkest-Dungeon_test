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


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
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


if __name__=='__main__':main()
