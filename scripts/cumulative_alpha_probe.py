"""Verification-only cumulative Alpha snapshot, exact blobs, no merge or product edits."""
import hashlib,io,json,subprocess
from pathlib import Path

PINS={
 "base":"81e21c07e6b7ed2a9e4f441281ff7e138d186443",
 "fa08":"22de7112d7c45b0f5148e7740747308bbf6e8406",
 "persist":"84fa4c2f79d7eca8b61662da4291a2009e83dd3d",
 "frontend":"d0f7104ad4c8c5d2e505779f362e501de571213e",
 "document":"3bbf22c2ebd5b4a51ee03a7541148758b18e7eb9"}
OVERRIDES={
 "persist":{
 "docs/architecture/T02-CLOSEOUT.md",
 "src/dd_viewer/backend/index/store.py",
 "src/dd_viewer/backend/index/persistence.py",
 "src/dd_viewer/backend/index/protected_storage.py",
 "src/dd_viewer/backend/workspace/durable_backup.py",
 "src/dd_viewer/backend/workspace/durable_coordination.py",
 "src/dd_viewer/backend/workspace/durable_retention.py",
 "src/dd_viewer/backend/workspace/durable_staging.py",
 "tests/integration/test_i08_durable_backup.py",
 "tests/integration/test_i08_durable_coordination.py",
 "tests/integration/test_i08_durable_retention.py",
 "tests/unit/test_workspace_durable_staging.py"},
 "document":{
 "docs/architecture/I10-GENERIC-DETAIL-LAYOUT-REVIEW.md",
 "src/dd_viewer/backend/services/common/document_pptx.py",
 "tests/unit/test_document_display.py",
 "tests/unit/test_document_pptx.py"},
 "frontend":set()}
def git(root,*args):
    return subprocess.check_output(["git","-C",str(root),*args])
def tree(root):
    result={}
    for item in git(root,"ls-tree","-r","-z","HEAD").split(b"\0"):
        if not item:continue
        info,name=item.split(b"\t",1);mode,kind,sha=info.decode().split()
        assert kind=="blob" and mode in ("100644","100755")
        result[name.decode("utf-8")]=(mode,sha)
    return result
def content(root,entries):
    # Read raw objects directly; git archive can apply checkout attributes.
    # One binary batch per pin, not a shell command per file.
    keys=sorted({v[1] for v in entries.values()})
    stream=io.BytesIO(subprocess.check_output(
        ["git","-C",str(root),"cat-file","--batch"],
        input=("".join(k+"\n" for k in keys)).encode("ascii")))
    payload={}
    for wanted in keys:
        sha,kind,size=stream.readline().decode("ascii").strip().split()
        assert sha==wanted and kind=="blob"
        data=stream.read(int(size))
        assert len(data)==int(size) and stream.read(1)==b"\n"
        assert blob(data)==wanted
        payload[wanted]=data
    assert not stream.read(1)
    return {p:payload[v[1]] for p,v in entries.items()}
def blob(b):return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
def main():
    maps={};payload={}
    for name,sha in PINS.items():
        root=Path("pin-"+name)
        assert git(root,"rev-parse","HEAD").decode().strip()==sha
        maps[name]=tree(root);payload[name]=content(root,maps[name])
        assert set(payload[name])==set(maps[name])
        assert all(blob(b)==maps[name][p][1] for p,b in payload[name].items())
    base=maps["base"];final=dict(base);owners={p:"base" for p in base}
    changed=set();collisions={}
    for name in ("fa08","persist","frontend","document"):
        m=maps[name];assert set(base)<=set(m)
        delta={p for p,v in m.items() if base.get(p)!=v}
        conflicts={p for p in delta if p in changed and final[p]!=m[p]}
        assert conflicts==OVERRIDES.get(name,set()),(name,sorted(conflicts))
        collisions[name]=sorted(conflicts)
        for p in delta: final[p]=m[p];owners[p]=name
        changed|=delta
    assert len(changed)==160
    root=Path("cumulative");root.mkdir()
    for p,(mode,sha) in final.items():
        path=root/p
        assert path.resolve().is_relative_to(root.resolve())
        path.parent.mkdir(parents=True,exist_ok=True)
        b=payload[owners[p]][p];assert blob(b)==sha
        path.write_bytes(b)
        if mode=="100755":path.chmod(0o755)
    assert set(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())==set(final)
    assert all(blob((root/p).read_bytes())==v[1] for p,v in final.items())
    report={"verification_only":True,"pins":PINS,"changed_paths":len(changed),
            "total_blobs":len(final),"collisions":collisions,
            "tree":{p:{"mode":v[0],"blob":v[1],"owner":owners[p]} for p,v in sorted(final.items())}}
    Path("cumulative-manifest.json").write_text(json.dumps(report,sort_keys=True,ensure_ascii=True,indent=2),encoding="utf-8")
    print("Cumulative exact blob union PASS:",len(final),"files",len(changed),"changed paths")
if __name__=="__main__":main()
