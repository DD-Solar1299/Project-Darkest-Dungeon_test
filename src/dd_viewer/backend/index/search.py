"""I05 bounded literal search, distinct record and translation scopes.
No engine precedence, guessed localization binding, regex or FTS claim.
"""
import json
import sqlite3
from uuid import UUID
from dd_viewer.shared.contracts.query import Query, Page, PageCursor
from dd_viewer.shared.models.identity import SourceType, require_uuid
from dd_viewer.shared.models.localization import LocalizationEntry
from dd_viewer.shared.models.search import SearchHit, SearchMatch

MAX_TEXT = 256
MAX_TERMS = 16


def _terms(text, mode):
    if not isinstance(text, str) or len(text) > MAX_TEXT:
        raise ValueError("search text limit")
    text = text.strip()
    values = (text,) if mode == "exact" else tuple(text.split())
    if len(values) > MAX_TERMS:
        raise ValueError("search term limit")
    return tuple(t.casefold() for t in values if t)


def _predicate(column, mode):
    if mode == "exact":
        return "dd_casefold(" + column + ")=?"
    if mode == "prefix":
        return "instr(dd_casefold(" + column + "),?)=1"
    return "instr(dd_casefold(" + column + "),?)>0"


def _highlights(text, terms, mode):
    folded, positions = [], []
    for i,c in enumerate(text):
        f = c.casefold()
        folded.append(f)
        positions.extend([i]*len(f))
    folded = "".join(folded)
    result = []
    for term in terms:
        if mode == "exact" and folded != term or mode == "prefix" and not folded.startswith(term):
            continue
        pos = folded.find(term)
        if pos >= 0:
            result.append((positions[pos],positions[pos+len(term)-1]+1))
    return tuple(sorted(set(result)))


def search_page(store, query, *, allowed_sources):
    from dd_viewer.backend.index.store import ENTITY_TYPES, StaleCursor, _digest
    if not isinstance(query,Query):
        raise TypeError("typed Query required")
    allowed = tuple(allowed_sources)
    for sid in allowed:
        require_uuid(sid,"allowed source")
    if len(set(allowed)) != len(allowed):
        raise ValueError("duplicate allowed source")
    requested = set(allowed if query.source_filter is None else query.source_filter)
    if not requested <= set(allowed):
        raise ValueError("source outside caller scope")
    if query.scope not in ("GLOBAL","VIEWER","EFFECT","BUFF","TRANSLATION"):
        raise ValueError("search scope unsupported")
    filters = query.filters
    if set(filters)-{"entity_type","source_type","field","match_mode","operator","exclude"} or any(type(v) is not str for v in filters.values()):
        raise ValueError("unsupported search filter")
    mode, operator = filters.get("match_mode","contains"),filters.get("operator","AND")
    if mode not in ("contains","prefix","exact") or operator not in ("AND","OR"):
        raise ValueError("unsupported match mode")
    translation = query.scope == "TRANSLATION"
    field = filters.get("field","all" if translation else "data_id")
    if field not in (("all","key","text") if translation else ("all","data_id","raw")):
        raise ValueError("unsupported search field")
    entity = filters.get("entity_type")
    if query.scope in ("EFFECT","BUFF"):
        expected = query.scope.lower()
        if entity not in (None,expected):
            raise ValueError("conflicting entity filter")
        entity = expected
    if entity is not None and (translation or entity not in ENTITY_TYPES):
        raise ValueError("unsupported entity")
    if query.scope == "VIEWER" and entity is None:
        raise ValueError("viewer requires entity filter")
    source_type = filters.get("source_type")
    if source_type is not None:
        SourceType(source_type)
    if query.sort not in ((),("data_id",),("-data_id",)):
        raise ValueError("unsupported search sort")
    limit = query.page_request.limit if query.page_request else 50
    if limit > 500:
        raise ValueError("page limit")
    terms, excludes = _terms(query.text or "",mode), _terms(filters.get("exclude",""),"contains")
    db = store._db
    ids = sorted(str(sid) for sid in requested)
    if len(ids) > min(4096, db.getlimit(sqlite3.SQLITE_LIMIT_VARIABLE_NUMBER)-256):
        raise ValueError("search scope limit")
    states = {r["source_id"]:(r["source_revision"],r["generation"],r["stale"],r["pending"],r["retired"]) for r in db.execute("SELECT * FROM source_state")}
    complete = all(sid in states and not states[sid][2] and not states[sid][4] for sid in ids)
    if translation and ids:
        if db.execute("SELECT 1 FROM localization_files WHERE source_id IN ("+",".join("?" for _ in ids)+") AND status!='OK' LIMIT 1",ids).fetchone():
            complete = False
    fingerprint = _digest({"search":1,"instance":str(store._instance_id),"scope":query.scope,"language":query.language.casefold(),
        "sources":ids,"text":query.text,"filters":dict(filters),"sort":query.sort,"limit":limit,
        "states":[(sid,states.get(sid)) for sid in ids]})
    revision = store.revision
    cursor = query.page_request.cursor if query.page_request else None
    if cursor is not None and not cursor.matches(revision,fingerprint):
        raise StaleCursor("search cursor stale")
    if not ids:
        return Page((),revision,0),True
    placeholders = ",".join("?" for _ in ids)
    alias = "l" if translation else "r"
    conditions,params = [alias+".source_id IN ("+placeholders+")"],list(ids)
    if source_type is not None:
        conditions.append(("f" if translation else "r")+".source_type=?")
        params.append(source_type)
    if entity is not None:
        conditions.append("r.data_type=?")
        params.append(entity)
    if translation:
        conditions.append("l.language=?")
        params.append(query.language.casefold())
        from_sql = "localization_entries l JOIN files f ON l.source_id=f.source_id AND l.path=f.path"
        columns = ("dd_casefold(l.entry_key)","l.entry_key","l.source_id","l.path","l.language","l.occurrence")
        key_names = ("entry_key","entry_key","source_id","path","language","occurrence")
        select = "l.*,f.entry_payload,f.fingerprint,f.source_type,f.source_revision"
        def condition(term,method):
            cols = ("l.entry_key","l.text") if field=="all" else ("l.entry_key",) if field=="key" else ("l.text",)
            return "("+" OR ".join(_predicate(c,method) for c in cols)+")",[term]*len(cols)
    else:
        from_sql = "records r"
        columns = ("dd_casefold(r.data_id)","r.data_id","r.data_type","r.source_id","r.record_id")
        key_names = ("data_id","data_id","data_type","source_id","record_id")
        select = "r.*"
        field_clause = "" if field=="all" else " AND v.field_name='data_id'" if field=="data_id" else " AND v.field_name!='data_id'"
        def condition(term,method):
            return "EXISTS(SELECT 1 FROM search_values v WHERE v.record_id=r.record_id"+field_clause+" AND "+_predicate("v.value",method)+")",[term]
    if not translation and field == "raw":
        conditions.append("EXISTS(SELECT 1 FROM search_values v WHERE v.record_id=r.record_id"+field_clause+")")
    if not translation and field in ("raw","all"):
        # Raw search indexes Darkest tokens, not arbitrary JSON field values.
        json_conditions = list(conditions[:1]) + ["r.data_type IN ('buff','upgrade_tree','upgrade_requirement')"]
        json_params = list(ids)
        if source_type is not None:
            json_conditions.append("r.source_type=?")
            json_params.append(source_type)
        if entity is not None:
            json_conditions.append("r.data_type=?")
            json_params.append(entity)
        if db.execute("SELECT 1 FROM records r WHERE "+" AND ".join(json_conditions)+" LIMIT 1",json_params).fetchone():
            complete = False
    if terms:
        predicates = [condition(term,mode) for term in terms]
        conditions.append("(" + (" "+operator+" ").join(p[0] for p in predicates) + ")")
        for _,args in predicates:
            params.extend(args)
    for term in excludes:
        expr,args = condition(term,"contains")
        conditions.append("NOT "+expr)
        params.extend(args)
    where = " AND ".join(conditions)
    total = db.execute("SELECT COUNT(*) FROM "+from_sql+" WHERE "+where,params).fetchone()[0] if complete else None
    descending = query.sort==("-data_id",)
    if cursor is not None:
        try:
            anchor = json.loads(cursor.token)
            if type(anchor) is not list or len(anchor)!=len(columns) or any(type(v) is not str for v in anchor[:-1]) or type(anchor[-1]) is not (int if translation else str):
                raise ValueError
        except (ValueError,TypeError):
            raise StaleCursor("invalid search cursor") from None
        equality = "(" + ",".join(columns) + ")=(" + ",".join("?" for _ in columns)+")"
        if not db.execute("SELECT 1 FROM "+from_sql+" WHERE "+where+" AND "+equality,(*params,*anchor)).fetchone():
            raise StaleCursor("unknown search cursor")
        where += " AND ("+",".join(columns)+")"+("<" if descending else ">")+"("+",".join("?" for _ in columns)+")"
        params.extend(anchor)
    order = ",".join(c+(" DESC" if descending else " ASC") for c in columns)
    rows = db.execute("SELECT "+select+" FROM "+from_sql+" WHERE "+where+" ORDER BY "+order+" LIMIT ?",(*params,limit+1)).fetchall()
    current, hits = rows[:limit],[]
    # DataID has one canonical indexed value per record. Batch the page only;
    # raw/all still stream per record to retain the existing highlight bound.
    id_values = {}
    if not translation and field == "data_id" and current:
        for value in db.execute("SELECT * FROM search_values WHERE field_name='data_id' AND record_id IN (" +
                                ",".join("?" for _ in current) + ") ORDER BY record_id,ordinal",
                                tuple(row["record_id"] for row in current)):
            id_values.setdefault(value["record_id"], []).append(value)
    for row in current:
        stale = bool(states[row["source_id"]][2])
        matches=[]
        if translation:
            ref = store._file_entry(row).ref
            entry = LocalizationEntry(ref,row["language_raw"],row["language"],row["entry_key"],row["occurrence"],row["text"],row["span"],ref.fingerprint)
            for name,value in (("key",entry.key),("text",entry.text)):
                if field not in ("all",name):
                    continue
                spans = _highlights(value,terms,mode)
                if spans or not terms:
                    matches.append(SearchMatch(name,value,value,entry.span,spans))
            hits.append(SearchHit(None,entry,ref,entry.key,tuple(matches),entry.language,stale,False))
        else:
            ref, _, file, _ = store._decode(row)
            values = (id_values.get(row["record_id"], ()) if field == "data_id" else
                      db.execute("SELECT * FROM search_values v WHERE record_id=?"+field_clause+
                                 " ORDER BY ordinal", (row["record_id"],)))
            for value in values:
                spans = _highlights(value["value"],terms,mode)
                if spans or (not terms and not matches):
                    matches.append(SearchMatch(value["field_name"],value["value"],value["raw"],value["span"],spans))
                if len(matches)>32:
                    break
            hits.append(SearchHit(ref,None,file,ref.data_id,tuple(matches[:32]),None,stale,True,
                matches_truncated=len(matches)>32))
    next_cursor = None
    if len(rows)>limit:
        last=current[-1]
        key=[last[k] for k in key_names]
        key[0]=key[0].casefold()
        next_cursor=PageCursor(json.dumps(key,ensure_ascii=False,separators=(",",":")),revision,fingerprint)
    return Page(tuple(hits),revision,total,next_cursor),complete
