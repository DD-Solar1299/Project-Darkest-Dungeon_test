"""The Windows build carries license notices and leaves out GPL-only Qt parts."""
import importlib.util
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location("build_windows_gui",ROOT/"scripts"/"build_windows_gui.py")
build=importlib.util.module_from_spec(spec)
spec.loader.exec_module(build)


def test_gpl_only_qt_is_removed_and_the_rest_is_kept(tmp_path):
    plugins=tmp_path/"_internal"/"PySide6"/"plugins"
    gone=[plugins/"platforminputcontexts"/"qtvirtualkeyboardplugin.dll",
        tmp_path/"_internal"/"PySide6"/"Qt6VirtualKeyboard.dll",tmp_path/"_internal"/"PySide6"/"Qt6Quick3D.dll"]
    kept=[plugins/"platforms"/"qwindows.dll",tmp_path/"_internal"/"PySide6"/"Qt6Core.dll",
        tmp_path/"_internal"/"PySide6"/"Qt6Network.dll",tmp_path/"_internal"/"PySide6"/"Qt6Quick.dll"]
    for path in gone+kept:
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(b"x")
    removed=build.remove_gpl_only_qt(tmp_path)
    assert sorted(removed)==sorted(path.relative_to(tmp_path).as_posix() for path in gone)
    assert all(path.is_file() for path in kept)


def test_every_license_named_in_the_notices_is_shipped(tmp_path):
    build.add_notices(tmp_path,ROOT)
    named=set(re.findall(r"`([A-Z0-9.\-]+\.txt)`",(tmp_path/"THIRD_PARTY_NOTICES.md").read_text(encoding="utf-8")))
    shipped={path.name for path in (tmp_path/"licenses").iterdir()}
    assert named and named==shipped
    assert (tmp_path/"LICENSE").is_file()


def test_mcp_program_joins_the_app_folder_without_replacing_its_files(tmp_path):
    package,built=tmp_path/"app",tmp_path/"mcp"
    for path,data in ((package/"_internal"/"a.dll",b"app"),(built/"_internal"/"a.dll",b"mcp"),(built/"_internal"/"x"/"b.dll",b"b"),(built/"dd1-mcp.exe",b"exe")):
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_bytes(data)
    build.add_mcp(package,built)
    assert (package/"_internal"/"a.dll").read_bytes()==b"app" and (package/"_internal"/"x"/"b.dll").is_file() and (package/"dd1-mcp.exe").is_file()
