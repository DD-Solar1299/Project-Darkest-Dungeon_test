from dd_viewer.frontend.ui_language import LANGUAGE_IDS,_catalog,ui_text
from dd_viewer.backend.services.common.navigation import RouteRegistry
def test_alpha_catalogs_and_route_keys():
    groups=RouteRegistry().groups()
    routes=[r.route_id for g in groups for r in g.routes]
    assert len(groups)==9 and len(routes)==51
    keys={"menu."+r for r in routes}|{"menu."+g.group_id for g in groups}|{"menu.home","menu.settings"}
    for language in LANGUAGE_IDS:
        assert len(_catalog(language))==1189
        assert set(_catalog(language))==set(_catalog("en"))
        assert keys<=set(_catalog(language))
        assert all(ui_text(language,k)!=k for k in keys)
    assert ui_text("english","menu.hero")==ui_text("en","menu.hero")
    assert ui_text("koreana","menu.hero")==ui_text("ko","menu.hero")
    assert ui_text("unknown","menu.hero")==ui_text("en","menu.hero")
    assert ui_text("unknown","missing.key")=="missing.key"


def test_alpha_delta_is_separate_complete_and_resolvable():
    from dd_viewer.frontend.ui_language import _delta,_more
    keys=set(_delta("en"))
    # Floor, not exact: new screens add strings in their own module file (dd_viewer.modules),
    # so this shared test no longer changes with every screen.
    assert len(keys)>=590
    for language in LANGUAGE_IDS:
        assert set(_delta(language))==keys
        assert keys.isdisjoint(_catalog(language))
        assert len(_catalog(language))==1189
        for key in keys:
            assert ui_text(language,key)==(_more(language).get(key) or _delta(language)[key])
            assert ui_text(language,key)!=key
    assert ui_text("unknown","alpha.skin.merge_gated")==_delta("en")["alpha.skin.merge_gated"]
    assert ui_text("ko-x-project","alpha.loc.not_approval")=="읽기 전용 · 번역 승인 아님"


def test_standard_catalog_placeholder_contract():
    import re
    from dd_viewer.frontend.ui_language import _delta
    tokens=lambda value: sorted(re.findall(r"\{([^{}]+)\}",value))
    for language in LANGUAGE_IDS:
        for catalog,reference in ((_catalog(language),_catalog("en")),(_delta(language),_delta("en"))):
            assert set(catalog)==set(reference)
            for key,value in catalog.items():
                assert isinstance(value,str) and value.strip(),(language,key)
                assert tokens(value)==tokens(reference[key]),(language,key)
    assert ui_text("ko","action.request_cancel")!=ui_text("ko","state.taskstate.cancel_requested")
    assert ui_text("ko","action.reset_base")!=ui_text("ko","common.reset_to_default")
    assert ui_text("en","action.workspace_copy")!=ui_text("en","common.workspace_copy")


def test_alpha_direct_ui_keys_resolve_and_no_bilingual_display_calls():
    import ast
    from pathlib import Path
    from dd_viewer.frontend.ui_language import _delta
    root=Path(__file__).resolve().parents[1]/"src"/"dd_viewer"/"frontend"
    from dd_viewer.modules import strings
    available=set(_catalog("en"))|set(_delta("en"))|set(strings("en"))   # screen-module strings too
    issues=[]
    for path in root.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"),filename=str(path))):
            if not isinstance(node,ast.Call):continue
            name=node.func.id if isinstance(node.func,ast.Name) else node.func.attr if isinstance(node.func,ast.Attribute) else ""
            if name in ("t","tr_pair") and node.args:
                # Retain the compatibility forwarding methods (ko, en) only.
                # Any literal pair, unpacked pair or other actual use is actionable.
                forwarded=(len(node.args)==2 and all(isinstance(a,ast.Name) and a.id==n for a,n in zip(node.args,("ko","en"))))
                if not forwarded:issues.append((path.name,node.lineno,"legacy bilingual display"))
            if name not in ("ui","ui_text"):continue
            i=1 if name=="ui_text" else 0
            if len(node.args)<=i:continue
            key=node.args[i]
            if isinstance(key,ast.Constant) and isinstance(key.value,str) and key.value not in available:
                issues.append((path.name,node.lineno,key.value))
    assert not issues,issues
