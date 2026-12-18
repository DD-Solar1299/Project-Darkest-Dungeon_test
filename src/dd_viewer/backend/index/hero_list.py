"""I05 pure final-set list projection. No filesystem, preference writes or A06 import."""
from decimal import Decimal,InvalidOperation
from dataclasses import replace
from functools import cmp_to_key
import hashlib,json
from dd_viewer.shared.contracts.query import Page,PageCursor
from dd_viewer.shared.models.identity import Fingerprint,SourceType
from dd_viewer.shared.models.preferences import Pin
from dd_viewer.backend.index.store import StaleCursor

MAX_CANDIDATES=1000
SORT_FIELDS=("name","data_id","source","hp","dmg","protection","dodge","spd","acc","crit","virtue",
             "trinkets","buffs","debuffs","dialogues","skins")

# DATA-HERO-NAME-001 (2026-11-26); IDs corroborated by supplied 15 info paths.
# Search-only defaults for base definitions; never substitute for game localization.
REGISTERED_BASE_NAMES={
    "crusader":("성전사","Crusader","레이널드","Reynauld"),
    "jester":("광대","Jester","사르멘티","Sarmenti"),
    "abomination":("괴인","Abomination","빅비","Bigby"),
    "leper":("나병환자","Leper","보두앵","Baldwin"),
    "highwayman":("노상강도","Highwayman","디스마스","Dismas"),
    "grave_robber":("도굴꾼","Grave Robber","오드리","Audrey"),
    "arbalest":("석궁사수","Arbalest","미산데이","Missandei"),
    "vestal":("성녀","Vestal","주니아","Junia"),
    "occultist":("신비학자","Occultist","알하즈레드","Alhazred"),
    "hellion":("야만인","Hellion","부디카","Boudica"),
    "plague_doctor":("역병 의사","Plague Doctor","파라켈수스","Paracelsus"),
    "antiquarian":("유물수집상","Antiquarian","조세핀","Josephine"),
    "houndmaster":("조련사","Houndmaster","윌리엄","William"),
    "man_at_arms":("중보병","Man-At-Arms","바리스탄","Barristan"),
    "bounty_hunter":("현상금 사냥꾼","Bounty Hunter","타디프","Tardif"),
}

def validate_query(query):
    if query.scope!="hero_list" or query.source_filter is None or set(query.filters)-{"reference_language","pins","preference_revision"}:
        raise ValueError("unsupported hero list query")
    ref=query.filters.get("reference_language")
    if ref is not None and (not isinstance(ref,str) or not ref.strip() or len(ref)>64):
        raise ValueError("invalid reference language")
    pins=query.filters.get("pins",())
    rev=query.filters.get("preference_revision",0)
    if not isinstance(pins,tuple) or len(pins)>MAX_CANDIDATES or any(
        not isinstance(p,Pin) or p.view!="hero.list" or p.record_ref.entity_type!="hero_class"
        or p.record_ref.record_revision is None for p in pins) or len({p.key for p in pins})!=len(pins):
        raise ValueError("invalid hero pins")
    if type(rev) is not int or rev<0:
        raise ValueError("invalid preference revision")
    sort=query.sort or ("name",)
    if len(sort)!=1 or sort[0].removeprefix("-") not in SORT_FIELDS:
        raise ValueError("unsupported hero sort")
    limit=query.page_request.limit if query.page_request else 24
    if limit>100 or len(query.text or "")>256:
        raise ValueError("hero query bounds")
    return pins,rev,sort[0],limit

def identity(ref):
    return (str(ref.source_id),str(ref.record_id),ref.entity_type,ref.data_id,ref.source.value,ref.source_mod_id or "")

def _registered(row):
    ref=row.record_ref
    return REGISTERED_BASE_NAMES.get(ref.data_id,()) if ref is not None and ref.source is SourceType.BASE_GAME else ()

def _tie(row):
    ref=row.record_ref
    return ((row.display_name or row.candidate.candidate_name).casefold(),
        ref.data_id.casefold() if ref else "", row.candidate.info_ref.source.value,
        str(row.candidate.info_ref.source_id),str(ref.record_id) if ref else "",row.candidate.info_ref.path)

def _metric(row,key):
    if row.record_ref is None or row.candidate.stale:
        return None
    if key=="name":
        return (row.display_name or row.record_ref.data_id).casefold()
    if key=="data_id":
        return row.record_ref.data_id.casefold()
    if key=="source":
        return (row.record_ref.source.value,(row.record_ref.source_mod_id or '').casefold(),str(row.record_ref.source_id))
    # Only raw rank-zero numeric observations; do not calculate effective SPD/ACC,
    # virtue or relation counts without verified coverage.
    label={"hp":"Max HP","dmg":"DMG","protection":"Protection","dodge":"DODGE","crit":"CRIT"}.get(key)
    found=[r for r in row.stat_fields if r[0]==label and r[-1]=="RAW_OBSERVED"]
    if len(found)!=1:
        return None
    try:
        nums=tuple(Decimal(v.removesuffix("%")) for v in found[0][2])
        if not nums or not all(n.is_finite() for n in nums):
            return None
        return sum(nums)/len(nums)
    except (InvalidOperation,ValueError):
        return None

def finalize(query,rows,*,index_revision,complete,instance_id):
    pins,revision,sort,limit=validate_query(query)
    if len(rows)>MAX_CANDIDATES:
        raise ValueError("hero candidate budget exceeded")
    allowed=set(query.source_filter)
    if any(row.candidate.info_ref.source_id not in allowed for row in rows):
        raise ValueError("hero scope mismatch")
    pinned={identity(p.record_ref) for p in pins}
    needle=(query.text or "").casefold()
    selected=[]
    for row in rows:
        ref=row.record_ref
        names=_registered(row)
        # Unbound candidates remain visible by candidate name/path only; no fake DataID.
        values=(ref.data_id,*row.search_names,*names) if ref is not None else (
            row.candidate.candidate_name,row.candidate.info_ref.path)
        if not needle or any(needle in v.casefold() for v in values):
            selected.append(replace(row,pinned=ref is not None and identity(ref) in pinned,
                registered_names=names))
        elif needle and ref is not None and not row.search_complete:
            # A missing match is not definitive when name coverage is unknown.
            complete=False
    key=sort.removeprefix("-")
    desc=sort.startswith("-")
    # Missing metrics always last INSIDE each pin group. Fixed ascending tie order.
    def compare(a,b):
        if a.pinned!=b.pinned:
            return -1 if a.pinned else 1
        av,bv=_metric(a,key),_metric(b,key)
        if (av is None)!=(bv is None):
            return 1 if av is None else -1
        if av is not None and av!=bv:
            return (1 if av<bv else -1) if desc else (-1 if av<bv else 1)
        at,bt=_tie(a),_tie(b)
        return (at>bt)-(at<bt)
    selected.sort(key=cmp_to_key(compare))
    fp=Fingerprint(hashlib.sha256(json.dumps({"instance":str(instance_id),"sources":sorted(map(str,allowed)),
        "language":query.language,"reference":query.filters.get("reference_language"),"text":query.text,
        "sort":sort,"limit":limit,"preference_revision":revision,"pins":sorted(pinned),
        "rows":[[str(row.candidate.info_ref.source_id),row.candidate.info_ref.path,
            row.candidate.info_ref.fingerprint.digest,row.candidate.source_revision,row.candidate.stale] for row in rows],
        "complete":complete},ensure_ascii=False,sort_keys=True,separators=(",",":")).encode("utf-8")).hexdigest())
    cursor=query.page_request.cursor if query.page_request else None
    offset=0
    if cursor is not None:
        if not cursor.matches(index_revision,fp) or not cursor.token.isascii() or not cursor.token.isdecimal():
            raise StaleCursor("stale hero list cursor")
        offset=int(cursor.token)
        if offset<1 or offset>=len(selected) or offset%limit:
            raise StaleCursor("invalid hero list cursor")
    items=tuple(selected[offset:offset+limit])
    end=offset+len(items)
    next_cursor=PageCursor(str(end),index_revision,fp) if end<len(selected) else None
    return Page(items,index_revision,len(selected) if complete else None,next_cursor)
