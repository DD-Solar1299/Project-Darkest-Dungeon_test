# DEIDENTIFIED ARCHIVAL SOURCE: replace <GAME_ROOT>, <LOCAL_REPO>, <GIT_EXE> locally before use.
# This copy was not rerun; original executed script remains local.
"""Read-only Qt PNG decoding, atlas candidates and manifest observations."""
import collections, hashlib, json, re, struct, sys
from pathlib import Path
from PySide6.QtGui import QImage
from PySide6.QtWebEngineWidgets import QWebEngineView
GAME=Path('<GAME_ROOT>')
WS=GAME.parents[1]/'workshop/content/262060'
out={'scope':'actual-file static analysis and actual Qt PNG decoding; no Spine rendering','qt_webengine_import':'PASS','inputs':[],'png':{},'atlas':{},'shared_fx':{},'manifest':[]}
def read(p):
    b=p.read_bytes();h=hashlib.sha256(b).hexdigest()
    out['inputs'].append({'path':p.relative_to(GAME).as_posix() if p.is_relative_to(GAME) else 'WORKSHOP/'+p.relative_to(WS).as_posix(),'sha256_before':h,'sha256_after':hashlib.sha256(p.read_bytes()).hexdigest(),'bytes':len(b)})
    return b
png={};errors=[]
for p in sorted((GAME/'heroes').rglob('*.png')):
    b=read(p);im=QImage.fromData(b,'PNG')
    if im.isNull():errors.append(p.relative_to(GAME).as_posix())
    else:png[p]=[im.width(),im.height()]
out['png']={'decoded':len(png),'errors':errors,'decoder':'PySide6.QtGui.QImage.fromData PNG; no Pillow dependency'}
ct=collections.Counter();exceptions=[]
for p in sorted((GAME/'heroes').rglob('*.atlas')):
    text=read(p).decode('utf-8-sig');lines=text.strip().splitlines();page=lines[0].strip();decl=None;regions=[];cur=None
    try:
        for line in lines[1:]:
            if not line.strip():continue
            if ':' not in line:cur={'name':line.strip()};regions.append(cur)
            else:
                k,v=line.strip().split(':',1)
                if cur is None:
                    if k=='size':decl=list(map(int,v.split(',')))
                else:cur[k]=v.strip()
        if any(r['name'].endswith('.png') for r in regions):raise ValueError('multi-page not handled')
        cls=p.relative_to(GAME/'heroes').parts[0];role=p.parent.name
        candidates=[q for q in png if q.name==page and q.parent.name==role and q.is_relative_to(GAME/'heroes'/cls)]
        ct['atlas']+=1;ct['regions']+=len(regions)
        if not candidates:exceptions.append({'atlas':p.relative_to(GAME).as_posix(),'status':'NO_ROLE_TEXTURE_CANDIDATE','page':page})
        for q in candidates:
            ct['pairs']+=1;bad=[]
            for r in regions:
                x,y=map(int,r['xy'].split(','));w,h=map(int,r['size'].split(','))
                if r['rotate']=='true':w,h=h,w
                elif r['rotate']!='false':raise ValueError('rotation unknown')
                ct['region_checks']+=1
                if min(x,y)<0 or min(w,h)<=0 or x+w>png[q][0] or y+h>png[q][1]:bad.append(r['name'])
            if decl!=png[q] or bad:exceptions.append({'atlas':p.relative_to(GAME).as_posix(),'png':q.relative_to(GAME).as_posix(),'declared':decl,'actual':png[q],'rectangular_oob':bad})
    except Exception as e:exceptions.append({'atlas':p.relative_to(GAME).as_posix(),'error':type(e).__name__})
out['atlas']={'counts':dict(ct),'exceptions':exceptions,'limits':'Role and page candidates only; no UV/mesh/attachment binding, no actual animation.'}
for token in ['blood_splatter','mark_target']:
    hits=[]
    for p in sorted((GAME/'fx').rglob('*')):
        if p.is_file() and token in p.name:
            b=read(p);hits.append({'path':p.relative_to(GAME).as_posix(),'bytes':len(b)})
    out['shared_fx'][token]={'filename_candidates':hits,'binding':'UNKNOWN; filename alone is not engine binding'}
for p in sorted(WS.glob('*/modfiles.txt'))[:4]:
    b=read(p);rows=[];missing=[];parse=[];selfref=[];names=[];meta=[]
    for i,line in enumerate(b.decode('utf-8-sig').splitlines(),1):
        m=re.fullmatch(r'(.*?)\s+(\d+)',line)
        if not m:parse.append(i);continue
        name=m[1].strip('"');q=p.parent/name;names.append(name)
        if name.lower() in ['project.xml','modfiles.txt','preview_icon.png']:meta.append(name)
        if name.lower()=='modfiles.txt':selfref.append(i)
        if Path(name).is_absolute() or '..' in Path(name).parts:continue
        if not q.is_file():missing.append({'line':i,'path':name});continue
        actual=q.stat().st_size
        if actual!=int(m[2]):rows.append({'line':i,'path':name,'listed':int(m[2]),'actual':actual})
    out['manifest'].append({'path':'WORKSHOP/'+p.relative_to(WS).as_posix(),'line_parse_failures':parse,'missing':missing,'size_mismatches':rows,'self_reference_lines':selfref,'metadata_names':meta,'duplicate_casefold':sum(v-1 for v in collections.Counter(x.casefold() for x in names).values()),'limits':'Whitespace path+decimal-size hypothesis. Does not establish engine acceptance.'})
print(json.dumps(out,ensure_ascii=True,indent=2))
