"""Gate truth table on explicitly synthetic catalog and evidence, not product AC."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import WorkspaceRef
from dd_viewer.shared.models.validation import (ValidationContext,ValidationScope,RuleSpec,RuleObservation,
    RuleVerification,BlockingPolicy)
from dd_viewer.shared.errors import Severity
from dd_viewer.backend.validation.policy import evaluate,is_current

DIGEST=Fingerprint("a"*64)


def fixture():
    uid=uuid4()
    context=ValidationContext(uid,WorkspaceRef(uid,0),None,DIGEST,1,"synthetic-1",ValidationScope.FINAL)
    safety=RuleSpec("synthetic.safe","1","snapshot",context.scope,True,BlockingPolicy.SAVE_BLOCK)
    game=RuleSpec("synthetic.game","1","snapshot",context.scope,True,BlockingPolicy.EXPORT_BLOCK)
    optional=RuleSpec("synthetic.optional","1","snapshot",context.scope,False,BlockingPolicy.WARNING)
    rules=(safety,game,optional)
    observations=tuple(RuleObservation(r,RuleVerification.PASS,Severity.INFO,(DIGEST,)) for r in rules)
    return context,rules,observations


@pytest.mark.parametrize("verification",[RuleVerification.FAIL,RuleVerification.UNKNOWN,RuleVerification.NOT_RUN])
def test_safety_vs_game_gate_independent_of_severity(verification):
    context,rules,obs=fixture()
    assert evaluate(context,rules,obs,catalog_complete=True).export_allowed
    safety=evaluate(context,rules,(replace(obs[0],verification=verification),*obs[1:]),catalog_complete=True)
    assert not safety.save_allowed and not safety.export_allowed
    game=evaluate(context,rules,(obs[0],replace(obs[1],verification=verification),obs[2]),catalog_complete=True)
    assert game.save_allowed and not game.export_allowed
    optional=evaluate(context,rules,(*obs[:2],replace(obs[2],verification=verification,severity=Severity.ERROR)),catalog_complete=True)
    assert optional.export_allowed


def test_missing_duplicate_catalog_and_mismatched_rule_fail_closed():
    context,rules,obs=fixture()
    assert not evaluate(context,rules,obs).save_allowed
    assert not evaluate(context,(),(),catalog_complete=True).save_allowed
    assert not evaluate(context,rules,obs[1:],catalog_complete=True).save_allowed
    assert not evaluate(context,rules,obs+(obs[0],),catalog_complete=True).save_allowed
    assert not evaluate(context,rules+(rules[0],),obs,catalog_complete=True).save_allowed
    changed=replace(obs[0],spec=replace(rules[0],version="2"))
    assert not evaluate(context,rules,(changed,*obs[1:]),catalog_complete=True).save_allowed
    assert not evaluate(context,rules,(replace(obs[0],evidence=()),*obs[1:]),catalog_complete=True).save_allowed
    assert evaluate(context,rules,(obs[0],obs[2]),catalog_complete=True).save_allowed
    assert not evaluate(context,rules,(obs[0],obs[2]),catalog_complete=True).export_allowed


def test_na_requires_trusted_exclusion_and_evidence():
    context,rules,obs=fixture()
    na=replace(obs[1],verification=RuleVerification.NOT_APPLICABLE,reason="synthetic exclusion")
    assert not evaluate(context,rules,(obs[0],na,obs[2]),catalog_complete=True).export_allowed
    assert evaluate(context,rules,(obs[0],na,obs[2]),catalog_complete=True,verified_exclusions=(rules[1].rule_id,)).export_allowed
    assert not evaluate(context,rules,(obs[0],replace(na,evidence=()),obs[2]),catalog_complete=True,
        verified_exclusions=(rules[1].rule_id,)).export_allowed


def test_report_context_binding_and_draft_nonfinal_export():
    context,rules,obs=fixture()
    report=evaluate(context,rules,obs,catalog_complete=True)
    assert is_current(report,context)
    for stale in (replace(context,index_revision=2),replace(context,ruleset_version="synthetic-2"),
        replace(context,input_fingerprint=Fingerprint("b"*64)),replace(context,draft_generation=0),
        replace(context,committed_ref=WorkspaceRef(context.workspace_id,1)),replace(context,scope=ValidationScope.DOMAIN)):
        assert not is_current(report,stale)
    draft=replace(context,draft_generation=0)
    result=evaluate(draft,rules,obs,catalog_complete=True)
    assert result.save_allowed and not result.export_allowed
    assert not evaluate(replace(context,scope=ValidationScope.DOMAIN),rules,obs,catalog_complete=True).export_allowed
