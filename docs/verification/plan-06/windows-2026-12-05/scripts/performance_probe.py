# DEIDENTIFIED ARCHIVAL SOURCE: replace <GAME_ROOT>, <LOCAL_REPO>, <GIT_EXE> locally before use.
# This copy was not rerun; original executed script remains local.
"""Bounded synthetic snapshot I/O observation, no acceptance thresholds."""
import hashlib,json,os,pathlib,shutil,tempfile,time,tracemalloc
root=pathlib.Path(tempfile.mkdtemp(prefix='dd-plan06-perf-'))
out={'scope':'synthetic data on actual Windows NTFS; not representative product benchmark','measurements':[],'gui_response':'NOT_RUN','cpu_gpu_handles':'NOT_RUN','threshold':'UNDEFINED'}
if shutil.disk_usage(root).free<1024**3:out['status']='BLOCKED: less than 1 GiB free'
else:
    for label,count,size in [('small',10,4096),('medium',100,16384),('large',1000,16384)]:
        src=root/label;src.mkdir();data=b'x'*size
        for i in range(count):(src/str(i)).write_bytes(data)
        tracemalloc.start();start=time.perf_counter();dst=root/(label+'-snapshot');shutil.copytree(src,dst)
        for p in dst.iterdir():
            with p.open('rb') as f:hashlib.file_digest(f,'sha256')
        elapsed=time.perf_counter()-start;peak=tracemalloc.get_traced_memory()[1];tracemalloc.stop()
        out['measurements'].append({'label':label,'files':count,'source_bytes':count*size,'snapshot_bytes':sum(p.stat().st_size for p in dst.iterdir()),'copy_and_sha256_seconds':elapsed,'python_tracemalloc_peak_bytes':peak,'limits':'No fsync/journal/GUI; traced allocations are not process RSS. Sizes are probe choices, not approved representative workloads.'})
print(json.dumps(out,ensure_ascii=True,indent=2))
