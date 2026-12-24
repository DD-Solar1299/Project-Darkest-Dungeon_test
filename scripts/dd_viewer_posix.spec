# PyInstaller spec of the Linux folder and the macOS app. Run through scripts/build_posix_gui.py, not by hand.
# The app and dd1-mcp (which AI programs start) share one set of libraries.
from pathlib import Path
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules, copy_metadata

sys.path.insert(0, SPECPATH)
from build_windows_gui import GPL_ONLY_QT
from importlib.metadata import version

GUI, MCP = ("DD Viewer" if sys.platform == "darwin" else "dd-viewer"), "dd1-mcp"
# docx and pptx: their blank document templates. The screens are imported by name.
data = [d for name in ("dd_viewer.frontend", "dd_viewer.modules", "docx", "pptx") for d in collect_data_files(name)]
data += copy_metadata("dd-viewer")
hidden = collect_submodules("dd_viewer")


def analysis(entry):
    found = Analysis([str(Path(SPECPATH) / entry)], datas=data, hiddenimports=hidden, noarchive=False)
    # Left out before signing: a macOS app whose files change afterwards is broken.
    for name in ("binaries", "datas"):
        setattr(found, name, [row for row in getattr(found, name) if not any(q in Path(row[0]).name.lower() or
                q in Path(row[0]).as_posix().lower() and ".framework/" in row[0] for q in names)])
    return found


# Library names differ by system: libQt6Quick3D.so.6, QtQuick3D.framework/..., Qt6Quick3D.dll
names = GPL_ONLY_QT + tuple(n.replace("qt6", "qt") for n in GPL_ONLY_QT if n.startswith("qt6"))
gui, mcp = analysis("windows_gui_entry.py"), analysis("windows_mcp_entry.py")
programs = [EXE(PYZ(a.pure), a.scripts, [], exclude_binaries=True, name=name, console=console, upx=False)
            for a, name, console in ((gui, GUI, False), (mcp, MCP, True))]
folder = COLLECT(*programs, gui.binaries, gui.datas, mcp.binaries, mcp.datas, name="DD Viewer", upx=False)
if sys.platform == "darwin":
    BUNDLE(folder, name="DD Viewer.app", bundle_identifier="io.github.dd-solar1299.ddviewer", version=version("dd-viewer"),
           info_plist={"NSHighResolutionCapable": True, "LSMinimumSystemVersion": "13.0",
                       "CFBundleDevelopmentRegion": "ko", "CFBundleAllowMixedLocalizations": True})
