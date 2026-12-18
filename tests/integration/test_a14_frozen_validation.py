"""Actual parser/serializer/A14/I05/I08 composition, synthetic memory only."""
from dataclasses import replace
from uuid import uuid4
from dd_viewer.bootstrap import create_frozen_validator
from dd_viewer.backend.index.store import IndexStore
from dd_viewer.backend.workspace.transaction import MemoryTransactionStore
from dd_viewer.backend.workspace.draft import new_draft
from dd_viewer.backend.services.common.validation import RULESET_VERSION
from dd_viewer.shared.models.workspace import WorkspaceFile,WorkspaceRef,WorkspaceSnapshot
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.models.validation import ValidationContext,ValidationScope,RuleVerification as V
from dd_viewer.shared.models.transaction import JournalState
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.contracts.context import RequestContext

def staged(draft):
    base=draft.base_ref
    return WorkspaceSnapshot(WorkspaceRef(draft.workspace_id,0 if base is None else base.revision+1),
        None if base is None else base.revision,uuid4(),draft.files)

def ctx(snap,index,draft=None,scope=ValidationScope.INTEGRATION):
    return ValidationContext(snap.ref.workspace_id,snap.ref if draft is None else draft.base_ref,
        None if draft is None else draft.generation,snap.fingerprint,index.revision,RULESET_VERSION,scope)

def rows(report):
    return {r.spec.rule_id:r for r in report.results}

def test_actual_parser_rules_fixed_snapshot_and_unverified_gates():
    store=MemoryTransactionStore()
    index=IndexStore()
    try:
        validator=create_frozen_validator(store,index)
        good=WorkspaceFile(uuid4(),"project.xml",b"<project><Title>name</Title></project>")
        bad=WorkspaceFile(uuid4(),"a.json",b'{"a":NaN}')
        opaque=WorkspaceFile(uuid4(),"new.loc2",b"opaque")
        draft=new_draft(uuid4(),(good,bad,opaque))
        snap=staged(draft)
        c=ctx(snap,index,draft)
        report=validator.validate(snap,c)
        r=rows(report)
        assert r["candidate.snapshot.context"].verification is V.PASS
        assert r["candidate.path.logical"].verification is V.PASS
        assert r["candidate.context.index"].verification is V.PASS
        assert r["candidate.syntax."+str(good.file_id)].verification is V.PASS
        assert r["candidate.serialize."+str(good.file_id)].verification is V.PASS
        assert r["candidate.syntax."+str(bad.file_id)].verification is V.FAIL
        assert r["candidate.syntax."+str(opaque.file_id)].verification is V.UNKNOWN
        assert r["candidate.serialize."+str(opaque.file_id)].verification is V.UNKNOWN
        assert r["candidate.physical.safety"].verification is V.UNKNOWN
        assert r["candidate.game.references"].verification is V.UNKNOWN
        assert not report.save_allowed and not report.export_allowed
        assert report.context==c and store.current(draft.workspace_id) is None
        assert r["candidate.syntax."+str(good.file_id)].evidence==(snap.fingerprint,good.fingerprint)
    finally:
        index.close()

def test_frozen_snapshot_change_and_index_revision_mismatch():
    store=MemoryTransactionStore()
    index=IndexStore()
    try:
        validator=create_frozen_validator(store,index)
        f=WorkspaceFile(uuid4(),"a.json",b'{"name":"ok"}')
        d=new_draft(uuid4(),(f,))
        snap=staged(d)
        c=ctx(snap,index,d)
        changed=replace(snap,files=(replace(f,content=b'{"name":"changed"}'),))
        assert rows(validator.validate(changed,c))["candidate.snapshot.context"].verification is V.FAIL
        assert rows(validator.validate(snap,replace(c,index_revision=c.index_revision+1)))["candidate.context.index"].verification is V.FAIL
        assert rows(validator.validate(snap,replace(c,ruleset_version="other")))["candidate.snapshot.context"].verification is V.FAIL
    finally:
        index.close()

def test_real_validator_is_commit_callback_and_refuses_unknown_physical_gate():
    store=MemoryTransactionStore()
    index=IndexStore()
    try:
        validator=create_frozen_validator(store,index)
        f=WorkspaceFile(uuid4(),"a.effects.darkest",b'effect: .name hit')
        d=new_draft(uuid4(),(f,))
        seen=[]
        def validate(snapshot,c):
            report=validator.validate(snapshot,c)
            seen.append(report)
            return report
        request=RequestContext("synthetic-local","workspace.commit",str(d.workspace_id),uuid4(),uuid4())
        result=store.commit(d,request,index_revision=index.revision,ruleset_version=RULESET_VERSION,
            authorize=lambda _:True,confirm=lambda *_:True,validate=validate,
            observe_context=lambda:(index.revision,RULESET_VERSION),refresh=lambda _:True)
        assert result.state is JournalState.ABORTED and not result.saved and store.registry()==()
        assert len(seen)==1 and seen[0].context.draft_generation==d.generation
        assert rows(seen[0])["candidate.serialize."+str(f.file_id)].verification is V.PASS
        assert "candidate.physical.safety:UNKNOWN" in seen[0].save_blockers
        assert d.files[0]==f and d.dirty
    finally:
        index.close()
