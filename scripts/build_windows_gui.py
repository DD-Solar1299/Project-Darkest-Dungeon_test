"""Build a console-free Windows folder distribution in an explicit build directory.

Run in an isolated build venv with the installed project and packaging-windows.lock.
This is a review artifact; signing and creator release approval are separate.
"""
import argparse
from pathlib import Path
import subprocess
import sys
from importlib.metadata import version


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
        '--specpath',str(output),'--collect-data','dd_viewer.frontend','--copy-metadata','dd-viewer',
        str(root/'windows_gui_entry.py')],check=True)


if __name__=='__main__':main()
