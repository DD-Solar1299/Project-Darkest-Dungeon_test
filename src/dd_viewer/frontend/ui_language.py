"""Read-only bundled Alpha UI catalogs, independent of game language."""
from functools import lru_cache
from importlib.resources import files
import json
LANGUAGE_IDS=("en","ko","ja","zh-CN","zh-TW","fr","de","es-ES","it","ru","pl","cs","pt-BR","ko-x-project")
ALIASES={"english":"en","koreana":"ko"}
@lru_cache(maxsize=14)
def _catalog(language):
    if language not in LANGUAGE_IDS:
        return {}
    path=("User","ko2.json") if language=="ko-x-project" else ("Default",language+".json")
    try:
        data=json.loads(files("dd_viewer.frontend").joinpath("Languages",*path).read_text(encoding="utf-8"))
        if data["schema_version"]!=1 or data["language_id"]!=language or not isinstance(data["keys"],dict):
            return {}
        return data["keys"]
    except (OSError,ValueError,KeyError,TypeError):
        return {}
@lru_cache(maxsize=14)
def _delta(language):
    if language not in LANGUAGE_IDS:
        return {}
    try:
        data=json.loads(files("dd_viewer.frontend").joinpath("Languages","Alpha","delta.json").read_text(encoding="utf-8"))
        if data["schema_version"]!=1:
            return {}
        entries=data["languages"][language]
        if not isinstance(entries,dict) or any(not k.startswith("alpha.") or k in _catalog(language) or not isinstance(v,str) or not v for k,v in entries.items()):
            return {}
        return entries
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return {}

_module_tables={}     # "ko"/"en" -> (the modules it was made from, table): every word on screen is looked up here

def _module(language):
    """Screen-module strings and menu names (dd_viewer.modules): Korean for ko*, English otherwise."""
    from dd_viewer import modules as registry
    language="ko" if language in ("ko","ko-x-project") else "en"
    found=registry.modules()
    made_from,table=_module_tables.get(language,(None,None))
    if made_from is not found:
        try:
            table={**registry.menu_names(language),**registry.strings(language)}
        except (OSError,ValueError,KeyError,TypeError):
            table={}
        _module_tables[language]=(found,table)
    return table

@lru_cache(maxsize=14)
def _more(language):
    """Languages/More: wording for newer screens in the languages the module files do not carry."""
    if language not in LANGUAGE_IDS:
        return {}
    try:
        data=json.loads(files("dd_viewer.frontend").joinpath("Languages","More",language+".json").read_text(encoding="utf-8"))
        if data["schema_version"]!=1 or data["language_id"]!=language or not isinstance(data["keys"],dict):
            return {}
        return data["keys"]
    except (OSError,ValueError,KeyError,TypeError):
        return {}

_user={}     # language -> {key: text}: the user's own wording, checked before it is set here

def set_user_words(language,words):
    _user[ALIASES.get(language,language)]=dict(words)

def user_words(language):
    return dict(_user.get(ALIASES.get(language,language),{}))

@lru_cache(maxsize=1)
def english_words():
    """Every key of the program's screens with its English text."""
    return {**_module("en"),**_delta("en"),**_catalog("en")}

@lru_cache(maxsize=14)
def shipped_words(language):
    """The program's own wording in this language. Text left in English is not counted as translated."""
    language=ALIASES.get(language,language)
    english=english_words()
    own={**(_module(language) if language in ("en","ko","ko-x-project") else {}),**_delta(language),**_catalog(language),**_more(language)}
    if language in ("en","ko","ko-x-project"):
        return own
    return {k:v for k,v in own.items() if k in _more(language) or v!=english.get(k) or not any(c.isalpha() for c in v)}

def ui_text(language,key):
    language=ALIASES.get(language,language)
    value=(_user.get(language) or {}).get(key) or _more(language).get(key) or _catalog(language).get(key) or _delta(language).get(key) or _module(language).get(key)
    if isinstance(value,str) and value:
        return value
    value=_catalog("en").get(key) or _delta("en").get(key) or _module("en").get(key)
    return value if isinstance(value,str) and value else key


def relabel_choice(combo,data,text):
    """Change displayed text only, preserving data, selection and signal state."""
    index=combo.findData(data)
    if index<0:
        return
    prior=combo.blockSignals(True)
    try:
        combo.setItemText(index,text)
    finally:
        combo.blockSignals(prior)
