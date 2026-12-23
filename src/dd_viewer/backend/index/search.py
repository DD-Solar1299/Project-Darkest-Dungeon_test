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
from dd_viewer.shared.models.catalog import CATEGORIES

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


# Key prefix of the in-game name -> record types it names (key patterns: shared catalog).
NAME_KEYS = (("hero_class_name_", ("hero_class",)),) + tuple(
    (c.name_key.partition("{id}")[0], c.entity_types) for c in CATEGORIES if c.name_key and c.name_key.endswith("{id}"))
SKILL_KEY = "combat_skill_name_"   # + <hero folder>_<skill id>


def _name_key(row):
    """Localization key of one record's in-game name, else None."""
    if row["data_type"] == "combat_skill":
        folders = json.loads(row["payload"])["path"].split("/")
        hero = folders[folders.index("heroes")+1] if "heroes" in folders[:-2] else None
        return SKILL_KEY+hero+"_"+row["data_id"] if hero else None
    return next((prefix+row["data_id"] for prefix,types in NAME_KEYS if row["data_type"] in types), None)


def _languages(language):
    return tuple(dict.fromkeys((language.casefold(), "english")))


def _named_records(db, ids, language, term, mode):
    """Record ids whose in-game name (chosen language or English) matches one term."""
    marks, languages = ",".join("?" for _ in ids), _languages(language)
    keys = {r[0] for r in db.execute("SELECT DISTINCT entry_key FROM localization_entries WHERE source_id IN ("+marks+
        ") AND language IN ("+",".join("?" for _ in languages)+") AND "+_predicate("text",mode),(*ids,*languages,term))}
    keys = {k for k in keys if k.startswith((SKILL_KEY,*(prefix for prefix,_ in NAME_KEYS)))}
    if not keys:
        return []
    types = {t for prefix,named in NAME_KEYS for t in named if any(k.startswith(prefix) for k in keys)}
    if any(k.startswith(SKILL_KEY) for k in keys):
        types.add("combat_skill")
    rows = db.execute("SELECT record_id,data_type,data_id,CASE data_type WHEN 'combat_skill' THEN payload END AS payload "
        "FROM records WHERE source_id IN ("+marks+") AND data_type IN ("+",".join("?" for _ in types)+")",(*ids,*sorted(types)))
    return [r["record_id"] for r in rows if _name_key(r) in keys]


def _page_names(db, ids, language, rows):
    """{record_id: (name, span)}: own source first, chosen language before English."""
    keys = {r["record_id"]:(_name_key(r),r["source_id"]) for r in rows}
    wanted, languages = sorted({k for k,_ in keys.values() if k}), _languages(language)
    if not wanted:
        return {}
    found = {}
    for e in db.execute("SELECT source_id,language,entry_key,text,span FROM localization_entries WHERE source_id IN ("+
            ",".join("?" for _ in ids)+") AND language IN ("+",".join("?" for _ in languages)+") AND entry_key IN (SELECT value FROM json_each(?))",
            (*ids,*languages,json.dumps(wanted))):
        if e["text"].strip():
            found.setdefault(e["entry_key"],[]).append(e)
    names = {}
    for record_id,(key,source_id) in keys.items():
        choices = found.get(key,())
        if choices:
            best = min(choices,key=lambda e:(e["source_id"]!=source_id,languages.index(e["language"]),e["source_id"]))
            names[record_id] = (best["text"].strip(),best["span"])
    return names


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
        if field == "all":  # what a person types is usually the name shown in the game
            by_value = condition
            def condition(term,method):
                expr,args = by_value(term,method)
                return "("+expr+" OR r.record_id IN (SELECT value FROM json_each(?)))",[*args,json.dumps(_named_records(db,ids,query.language,term,method))]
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
    names = _page_names(db,ids,query.language,current) if not translation and field == "all" else {}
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
            name,name_span = names.get(row["record_id"],(None,""))
            if name and terms and (spans := _highlights(name,terms,mode)):
                matches.append(SearchMatch("name",name,name,name_span,spans))
            for value in values:
                spans = _highlights(value["value"],terms,mode)
                if spans or (not terms and not matches):
                    matches.append(SearchMatch(value["field_name"],value["value"],value["raw"],value["span"],spans))
                if len(matches)>32:
                    break
            hits.append(SearchHit(ref,None,file,name or ref.data_id,tuple(matches[:32]),None,stale,name is None,
                matches_truncated=len(matches)>32))
    next_cursor = None
    if len(rows)>limit:
        last=current[-1]
        key=[last[k] for k in key_names]
        key[0]=key[0].casefold()
        next_cursor=PageCursor(json.dumps(key,ensure_ascii=False,separators=(",",":")),revision,fingerprint)
    return Page(tuple(hits),revision,total,next_cursor),complete
