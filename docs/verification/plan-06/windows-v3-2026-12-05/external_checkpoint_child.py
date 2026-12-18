# DEIDENTIFIED ARCHIVAL SOURCE: configure placeholders locally. Not rerun in this form.
"""Independent two-file snapshot fixture; pauses for external termination, never product code."""
import os,pathlib,sys
d=pathlib.Path(sys.argv[1]);point=sys.argv[2]
def reach(name):
    if name==point:print('READY:'+name,flush=True);sys.stdin.read();raise SystemExit('unexpected resume')
def durable(p,b):
    with p.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
durable(d/'journal',b'PREPARING');reach('PREPARING')
(d/'staging').mkdir()
for name in ['a','b']:durable(d/'staging'/name,b'new')
reach('staging');durable(d/'journal',b'PREPARED');reach('PREPARED')
(d/'staging').rename(d/'new');reach('promote')
durable(d/'next',b'new');os.replace(d/'next',d/'pointer');reach('pointer')
durable(d/'journal',b'COMMITTED');reach('COMMITTED')
