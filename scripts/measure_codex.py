"""Read-only timing of one base-game folder. Usage (from the test repo root):
   python measure_codex.py "<game folder>" [out.json]
The session is in memory; nothing is written except the optional result file."""
import json,statistics,sys,time
from pathlib import Path
sys.path.insert(0,str(Path.cwd()/"src"))
from dd_viewer.bootstrap import create_read_session
from dd_viewer.shared.contracts.query import Query
from dd_viewer.shared.contracts.read_session import ReadCommand,ReadOperation as R
from dd_viewer.shared.models.identity import SourceType
BASE=(SourceType.BASE_GAME,)
def main():
    root=Path(sys.argv[1]); out={}
    s=create_read_session()
    def run(c,label):
        t=time.perf_counter(); r=s.execute(c,lambda:False); d=time.perf_counter()-t
        if r.data is None: print(label,"FAILED",r.status,r); raise SystemExit(1)
        return r,d
    try:
        p,a=run(ReadCommand(R.PREVIEW,path=str(root),source_type=SourceType.BASE_GAME),"preview")
        g,b=run(ReadCommand(R.REGISTER,token=p.data.token,confirmed=True),"register")
        ref=g.data.refresh_ref
        f,c=run(ReadCommand(R.REFRESH,source_id=ref.source_id,source_revision=ref.source_revision,confirmed=True),"refresh")
        out["registration"]={"preview_s":round(a,1),"register_s":round(b,1),"refresh_s":round(c,1),"total_s":round(a+b+c,1),
            "preview":repr(p.data)[:600].replace(str(root),"<game>"),"refresh_status":str(f.status),"refresh":repr(f.data)[:1500].replace(str(root),"<game>"),
            "warnings":len(f.warnings),"errors":len(f.errors)}
        print(json.dumps(out["registration"],ensure_ascii=False,indent=1),flush=True)
        for kind in ("skill","buff","affliction","effect","quirk","trinket"):
            r,d=run(ReadCommand(R.CATALOG_LIST,query=Query("catalog."+kind,"koreana"),source_types=BASE),kind)
            items=r.data.items
            pick=items[::max(1,len(items)//40)][:40]
            times=[]
            for i in pick:
                x,t=run(ReadCommand(R.CATALOG_DETAIL,query=Query("catalog.detail","koreana"),record_ref=i.ref,source_types=BASE),i.data_id)
                times.append((round(t,3),i.data_id))
            row={"list_s":round(d,2),"shown":len(items),"total":r.data.total,"truncated":r.data.truncated,"sampled":len(times)}
            if times:
                v=[t for t,_ in times]
                row.update(first_s=v[0],median_s=round(statistics.median(v),3),max_s=max(times)[0],slowest=max(times)[1])
            out[kind]=row; print(kind,json.dumps(row,ensure_ascii=False),flush=True)
    finally: s.close()
    if len(sys.argv)>2: Path(sys.argv[2]).write_text(json.dumps(out,ensure_ascii=False,indent=1),encoding="utf-8")
main()
