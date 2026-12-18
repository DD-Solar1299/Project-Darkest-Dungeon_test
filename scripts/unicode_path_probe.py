"""ENV-10 diagnostic only: Unicode names, collision policy and isolated export.
No product policy change. No game assets, native export or user-root writes.
"""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys
import tempfile
import unicodedata as ud
from uuid import UUID

from dd_viewer.shared.models.file_ref import _relative_path
from dd_viewer.shared.models.workspace import WorkspaceFile, validated_files, files_fingerprint
from dd_viewer.backend.workspace.acquisition import path_conflict
from dd_viewer.backend.discovery.manifest import compare_manifest
from dd_viewer.backend.io_readonly import checked_path
from local_real_export_probe import run

def canonical(obj):
    return json.dumps(obj, ensure_ascii=True, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")

def portable_key(part):
    # Candidate only; do not rewrite source spelling.
    return ud.normalize("NFC", ud.normalize("NFC", part).casefold())

def candidate_conflict(a,b):
    for x,y in zip(a.split("/"), b.split("/")):
        if portable_key(x) != portable_key(y):
            return False
        if x != y:
            return True
    return True

def workspace_accept(paths):
    try:
        files=validated_files(tuple(WorkspaceFile(UUID(int=i+1),p,b"x") for i,p in enumerate(paths)))
        files_fingerprint(files)
        return True
    except (ValueError, UnicodeError):
        return False

def logical():
    ko="한글"
    kd=ud.normalize("NFD",ko)
    ca="café"
    cd=ud.normalize("NFD",ca)
    pairs=[
        ("case-file","hero/A.txt","hero/a.txt",True),
        ("case-dir","Hero/a.txt","hero/b.txt",True),
        ("prefix","hero/a","hero/a/b.txt",True),
        ("exact","hero/a.txt","hero/a.txt",True),
        ("casefold-expansion","hero/Straße.txt","hero/STRASSE.txt",True),
        ("hangul-file",f"hero/{ko}.txt",f"hero/{kd}.txt",True),
        ("hangul-dir",f"{ko}/a.txt",f"{kd}/b.txt",True),
        ("accent-file",f"hero/{ca}.txt",f"hero/{cd}.txt",True),
        ("accent-dir",f"{ca}/a.txt",f"{cd}/b.txt",True),
        ("normalization-prefix",f"hero/{ca}",f"hero/{cd}/b.txt",True),
        ("distinct","hero/한글.txt","hero/한글2.txt",False),
        ("shared-dir","hero/한글.txt","hero/日本語.txt",False),
        ("no-compat-fold","hero/Ａ.txt","hero/A.txt",False),
    ]
    result=[]
    for name,a,b,expected in pairs:
        candidate=candidate_conflict(a,b)
        assert candidate==expected,name
        acq=path_conflict(a,b)
        workspace=workspace_accept((a,b))
        result.append({"case":name,"paths":[a,b],"candidate_reject":candidate,
                       "workspace_accept":workspace,"acquisition_conflict":None if acq is None else acq.name,
                       "gap":expected and (workspace or acq is None)})
    assert all(not r["workspace_accept"] and r["acquisition_conflict"] is not None for r in result[:5])
    assert all(r["workspace_accept"] and r["acquisition_conflict"] is None for r in result[-3:])
    invalid=["../a","a/../b","/a","a//b","a\\b","C:/a","a:stream","a/CON.txt","NUL","a/LPT¹.bin",
             "a/COM²","a/CONIN$","a/CONOUT$","a/trailing.","a/trailing ","a/x?y","a/x*y","a/x<y","a/x>y",
             'a/x"y',"a/x|y","a/\x00","a/\n"]
    assert all(not _relative_path(p) and not workspace_accept((p,)) for p in invalid)
    # Manifest declarations-only; no real directory access for invalid names.
    manifest=compare_manifest((("hero/A.txt",1),("hero/a.txt",1),
                               (f"hero/{ca}.txt",1),(f"hero/{cd}.txt",1)),(),coverage_complete=True)
    return {"pairs":result,"invalid_rejected":len(invalid),
            "manifest":[{"path":m.path,"status":m.status.value} for m in manifest]}

def physical(root):
    # Never create a reserved/device/traversal name. Each pair uses its own
    # temporary directory, first file created exclusively, second never overwrites.
    pairs=[("ascii-case","Name.txt","name.txt"),
           ("hangul-nfc-nfd","한글.txt",ud.normalize("NFD","한글")+".txt"),
           ("accent-nfc-nfd","café.txt",ud.normalize("NFD","café")+".txt")]
    out=[]
    for label,a,b in pairs:
        d=root/label
        d.mkdir()
        with (d/a).open("xb") as f:
            f.write(b"first")
        try:
            with (d/b).open("xb") as f:
                f.write(b"second")
            status="DISTINCT"
        except FileExistsError:
            status="ALIAS"
        assert (d/a).read_bytes()==b"first"
        if status=="DISTINCT":
            assert (d/b).read_bytes()==b"second"
        else:
            assert (d/b).read_bytes()==b"first"
        observed=sorted(x.name for x in d.iterdir())
        out.append({"case":label,"status":status,"observed_names":observed,
                    "first_spelling_preserved":a in observed,
                    "second_spelling_preserved":b in observed})
    return out

def fixture(root):
    # Separate unrelated components so no collision is intentionally written.
    files={
        "heroes/한글/스킨.txt":"한글\r\n".encode("utf-8"),
        "heroes/日本語/café.txt":b"accent NFC\n",
        "heroes/other/"+ud.normalize("NFD","é")+".txt":b"accent NFD\n",
        "heroes/skin/모양😀.txt":b"emoji\n",
        "localization/한글.string_table.xml":('<root><language id="koreana"><entry id="probe">시험</entry></language></root>').encode("utf-8"),
        "localization/한글.loc2":b"synthetic-opaque-not-a-real-loc2\x00",
    }
    root.mkdir()
    for p,b in files.items():
        f=root/p
        f.parent.mkdir(parents=True,exist_ok=True)
        with f.open("xb") as handle:
            handle.write(b)
    evidence=run(root,sorted(files))
    assert {x["path"]:x["sha256"] for x in evidence["payload"]}=={p:sha256(b).hexdigest() for p,b in files.items()}
    assert {x["path"]:x["status"] for x in evidence["localization"]}=={
        "localization/한글.string_table.xml":"OK","localization/한글.loc2":"UNSUPPORTED"}
    assert evidence["output_status"]=="NOT_RUN" and evidence["game_recognition"]=="NOT_RUN"
    return evidence

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("report",type=Path)
    args=parser.parse_args()
    assert sys.version_info[:3]==(3,14,10)
    with tempfile.TemporaryDirectory(prefix="dd-unicode-probe-") as tmp:
        root=checked_path(Path(tmp),directory=True)
        observation=physical(root)
        result={"schema":1,"host":{"system":platform.system(),"machine":platform.machine(),
                 "python":platform.python_version(),"unicode_db":ud.unidata_version},
                "logical":logical(),"physical":observation}
        try:
            result["fixture"]=fixture(root/"input")
            result["fixture_status"]="PASS"
        except Exception as exc:
            # Diagnostic status, not hidden success. Aggregate step rejects failed positive fixtures.
            result["fixture_status"]="FAIL"
            result["error_type"]=type(exc).__name__
            result["error"]=str(exc)
            print("Fixture failed:",type(exc).__name__,str(exc))
        args.report.write_bytes(canonical(result))
        print("Logical gaps:",[r["case"] for r in result["logical"]["pairs"] if r["gap"]])
        print("Physical observations:",canonical(observation).decode("ascii"))
        print("Fixture:",result["fixture_status"])
        print("Logical digest:",sha256(canonical(result["logical"])).hexdigest())
        if result["fixture_status"]=="PASS":
            print("Fixture digest:",sha256(canonical(result["fixture"])).hexdigest())
        else:
            raise SystemExit(1)

if __name__=="__main__":
    main()
