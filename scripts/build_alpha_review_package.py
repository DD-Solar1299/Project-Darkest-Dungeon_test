"""ENV-08/10/12: test-only FA-08-style package builder. No native installer."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import zipfile

PIN="22de7112d7c45b0f5148e7740747308bbf6e8406"
TARGETS={"windows-x64":("Windows","x64"),"macos-arm64":("Darwin","arm64"),
         "macos-intel":("Darwin","x64"),"linux-x64":("Linux","x64")}
INSTALL= r'''"""Alpha review package helper. Not a release or production authority."""
import argparse
from hashlib import sha256
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import venv

ROOT=Path(__file__).resolve().parent
VENV=ROOT/".venv"
PYTHON=VENV/("Scripts/python.exe" if os.name=="nt" else "bin/python")
TARGETS={"windows-x64":("Windows","x64"),"macos-arm64":("Darwin","arm64"),
         "macos-intel":("Darwin","x64"),"linux-x64":("Linux","x64")}

def require(condition,reason):
    if not condition: raise RuntimeError(reason)

def host():
    machine=platform.machine().lower()
    return platform.system(), {"amd64":"x64","x86_64":"x64","aarch64":"arm64"}.get(machine,machine)

def verify_bundle():
    require(sys.version_info[:3]==(3,14,10),"CPython 3.14.10 required")
    require(platform.python_implementation()=="CPython","CPython required")
    m=json.loads((ROOT/"manifest.json").read_text(encoding="utf-8"))
    require(m["schema"]==1 and m["review_only"] is True,"Unsupported review bundle")
    require(m["candidate"]=="22de7112d7c45b0f5148e7740747308bbf6e8406","Unexpected candidate")
    require(host()==TARGETS[m["target"]],"Wrong OS or Python architecture")
    for name,stamp in m["files"].items():
        require(Path(name).name==name and name not in (".",".."),"Invalid bundle member")
        f=ROOT/name
        require(f.is_file() and not f.is_symlink(),"Missing bundle member: "+name)
        b=f.read_bytes()
        require(len(b)==stamp["bytes"] and sha256(b).hexdigest()==stamp["sha256"],"Checksum mismatch: "+name)
    wheels=list(ROOT.glob("dd_viewer-*.whl"))
    require(len(wheels)==1 and wheels[0].name==m["wheel"],"Unexpected wheel")
    return m,wheels[0]

def run(args,*,env=None):
    e=dict(os.environ) if env is None else dict(env)
    e.pop("PYTHONPATH",None);e.pop("PYTHONHOME",None)
    subprocess.run([str(x) for x in args],cwd=ROOT,env=e,check=True)

def installed_check():
    require(PYTHON.is_file(),"Run setup first")
    script=(
      "import sys,platform; from pathlib import Path; from importlib.metadata import version; "
      "import dd_viewer,PySide6; "
      "assert sys.version_info[:3]==(3,14,10); "
      "assert version('dd-viewer')=='0.1.0'; assert PySide6.__version__=='6.11.3'; "
      "assert Path(dd_viewer.__file__).is_relative_to(Path(sys.prefix)); "
      "assert Path(PySide6.__file__).is_relative_to(Path(sys.prefix)); "
      "print('Installed package/version/Qt verified:',sys.version,platform.machine())")
    run([PYTHON,"-I","-c",script])

def setup():
    m,wheel=verify_bundle()
    require(not VENV.exists() and not VENV.is_symlink(),"Use a fresh extracted folder; existing .venv is not overwritten")
    venv.EnvBuilder(with_pip=True).create(VENV)
    run([PYTHON,"-I","-m","pip","install","--only-binary=:all:","--no-input","-r",ROOT/"runtime-requirements.txt"])
    run([PYTHON,"-I","-m","pip","install","--no-index","--no-deps",wheel])
    run([PYTHON,"-I","-m","pip","check"])
    installed_check()
    print("Setup PASS. Use start-alpha for normal GUI.")

def smoke():
    verify_bundle();installed_check()
    env=dict(os.environ);env["QT_QPA_PLATFORM"]="offscreen"
    run([PYTHON,"-I","-m","dd_viewer","--smoke"],env=env)
    # Existing installed-wheel synthetic read-only data smoke, no checkout imports.
    run([PYTHON,"-I",ROOT/"installed_data_smoke.py"],env=env)
    print("Installed GUI offscreen and data E2E PASS")

def start():
    verify_bundle();installed_check()
    env=dict(os.environ);env.pop("QT_QPA_PLATFORM",None)
    run([PYTHON,"-I","-m","dd_viewer"],env=env)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("mode",choices=("setup","smoke","start"))
    {"setup":setup,"smoke":smoke,"start":start}[p.parse_args().mode]()
'''
def write(root,name,value):
    (root/name).write_bytes(value.encode("utf-8") if isinstance(value,str) else value)

def build(target,source,dist,out):
    expected=TARGETS[target]
    machine=platform.machine().lower()
    actual=(platform.system(),{"amd64":"x64","x86_64":"x64","aarch64":"arm64"}.get(machine,machine))
    assert actual==expected and sys.version_info[:3]==(3,14,10)
    assert subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()==PIN
    wheels=sorted(dist.glob("dd_viewer-*.whl"))
    assert len(wheels)==1
    wheel=wheels[0]
    # Preserve existing PR88 package data; compare all language JSON bytes with source.
    lang=source/"src/dd_viewer/frontend/Languages"
    expected_lang={"dd_viewer/frontend/"+p.relative_to(lang.parent).as_posix():p.read_bytes()
                  for group in ("Default","User","Alpha","More") for p in sorted((lang/group).glob("*.json"))}
    with zipfile.ZipFile(wheel) as z:
        assert z.testzip() is None and expected_lang
        actual_lang={n:z.read(n) for n in z.namelist() if n.startswith("dd_viewer/frontend/Languages/") and n.endswith(".json")}
        assert actual_lang==expected_lang, "Missing or changed language resource in wheel"
    out.mkdir()
    shutil.copyfile(wheel,out/wheel.name)
    shutil.copyfile(source/"scripts/installed_data_smoke.py",out/"installed_data_smoke.py")
    write(out,"alpha_package.py",INSTALL)
    write(out,"runtime-requirements.txt","PySide6==6.11.3\nPySide6_Addons==6.11.3\nPySide6_Essentials==6.11.3\nshiboken6==6.11.3\n")
    if target=="windows-x64":
        for name,mode in (("setup-alpha.cmd","setup"),("start-alpha.cmd","start"),("smoke-alpha.cmd","smoke")):
            write(out,name,"@echo off\r\nsetlocal\r\ncd /d \"%~dp0\"\r\npy -3.14 -I alpha_package.py "+mode+"\r\nexit /b %errorlevel%\r\n")
    else:
        for name,mode in (("setup-alpha.sh","setup"),("start-alpha.sh","start"),("smoke-alpha.sh","smoke")):
            write(out,name,'#!/bin/sh\nset -eu\ncd "$(dirname "$0")"\nexec python3.14 -I alpha_package.py '+mode+'\n')
    instructions=("Windows: run setup-alpha.cmd, then start-alpha.cmd; smoke-alpha.cmd runs an offscreen check."
                  if target=="windows-x64" else
                  "Terminal: sh setup-alpha.sh, then sh start-alpha.sh; sh smoke-alpha.sh runs an offscreen check.")
    write(out,"README-ALPHA.txt",f"""DD1 Alpha FA-08 cross-platform review candidate -- NOT A RELEASE
Target: {target}
Candidate: {PIN}
Requires CPython 3.14.10 ({expected[1]}) installed and available via py -3.14 (Windows) or python3.14 (macOS/Linux).
Internet access for PySide6 6.11.3 runtime wheels. No Python runtime or Qt wheels bundled.
Extract into a new writable folder. {instructions}
No admin rights required for the Python environment. Linux requires compatible Qt system libraries, a desktop display for normal launch, and a compatible wheel/glibc environment.
No game/mod/save data included. Use only an explicitly selected read-only test copy.
This is a wheel + setup/launch scripts, not signed EXE/MSI/DMG/AppImage or a standalone installer.
The prior FA-08 integrated candidate is intentionally fixed; later owner PRs are not included.
Physical writes, Export, actual game recognition and unapproved gates remain unchanged.
The manifest checks package bytes, not publisher signature or security trust.
CI offscreen and synthetic read-only data smoke are not native desktop/user acceptance.
""")
    files={p.name:{"bytes":p.stat().st_size,"sha256":sha256(p.read_bytes()).hexdigest()} for p in sorted(out.iterdir())}
    write(out,"manifest.json",json.dumps({"schema":1,"review_only":True,"candidate":PIN,"target":target,
        "python":"3.14.10","qt":"6.11.3","wheel":wheel.name,"language_json":len(expected_lang),"files":files},
        ensure_ascii=True,sort_keys=True,separators=(",",":")))
    print("Created review bundle",target,"members",len(files)+1,"language JSON",len(expected_lang),
          "wheel SHA256",files[wheel.name]["sha256"])

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("target",choices=tuple(TARGETS))
    p.add_argument("source",type=Path);p.add_argument("dist",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();build(a.target,a.source,a.dist,a.out)
