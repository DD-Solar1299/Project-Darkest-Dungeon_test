"""Synthetic normalized event mappings only, not a native file grammar."""
from dataclasses import replace
from uuid import uuid4
import pytest
from dd_viewer.shared.models.hero_special_events import SpecialEventCategory as C,SpecialEventCoverage as S
from dd_viewer.backend.services.common.codex_special_events import SpecialEventMapping,inspect_special_events
from dd_viewer.shared.models.identity import RecordRef,SourceType,RevisionContext,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef
from dd_viewer.shared.models.evidence import Evidence,EvidenceType
from dd_viewer.shared.models.related import RelatedItem,RelationRef,RelationDirection as D,RelationStatus as RS
from dd_viewer.shared.contracts.query import Page
from dd_viewer.shared.contracts.result import Result,ResultStatus,RecordSnapshot
from dd_viewer.shared.errors import ErrorInfo,ErrorCode,ErrorCategory,Severity

def fixture():
    source=uuid4()
    rev=RevisionContext(index_revision=7)
    hero=RecordRef("hero_class",uuid4(),"alpha",SourceType.LOCAL_MOD,source,record_revision=0)
    event=RecordRef("synthetic_event",uuid4(),"sample",hero.source,source,record_revision=0)
    f=FileRef("synthetic/event.json",source=hero.source,source_id=source,exists=True,fingerprint=Fingerprint("a"*64))
    proof=Evidence(source,f,"events[0].class","alpha",EvidenceType.DIRECT_ID)
    edge=RelationRef(event,"hero_class","alpha",hero,(hero,),RS.RESOLVED,proof,7)
    record=RecordSnapshot(event,parsed_data={"span":"events[0]","definition":{"object_pairs":(("class","alpha"),("title","Title"),("condition",{"object_pairs":(("value",2),)}),("result","raw-result"))}},metadata={"stale":False},related_files=(f,),evidence=(proof,))
    mapping=SpecialEventMapping(C.CAMPING,"synthetic_event","class",(("name","title"),("trigger","condition"),("result","result")),"synthetic normalized contract only",True)
    class Index:
        def get_record(self,ref,**kwargs):
            return Result(ResultStatus.OK,record,revision=rev)
    class Relations:
        rows=(RelatedItem(D.INCOMING,edge),)
        fail=False
        def get_relations(self,ref,**kwargs):
            if self.fail:return Result(ResultStatus.ERROR,errors=(ErrorInfo(ErrorCode.UNSUPPORTED,ErrorCategory.RELATION,Severity.ERROR,"synthetic.failure"),))
            rows=self.rows if kwargs["direction"] is D.INCOMING else ()
            return Result(ResultStatus.OK,Page(rows,7,len(rows)),revision=rev)
    return hero,event,rev,mapping,Index(),Relations()

def test_no_native_mapping_is_not_absence():
    hero,event,rev,mapping,index,relations=fixture()
    report=inspect_special_events(index,relations,hero,(hero.source_id,),rev)
    assert report.coverage=="UNSUPPORTED_SCHEMA"
    assert len(report.sections)==3
    assert all(s.coverage is S.UNSUPPORTED_SCHEMA and not s.hide_when_empty for s in report.sections)
    with pytest.raises(InterruptedError):inspect_special_events(index,relations,hero,(hero.source_id,),rev,lambda:True)

def test_explicit_normalized_projection_and_coverage():
    hero,event,rev,mapping,index,relations=fixture()
    def read(m=mapping):return inspect_special_events(index,relations,hero,(hero.source_id,),rev,mappings=(m,)).sections[0]
    observed=read()
    assert observed.coverage is S.OBSERVED and not observed.hide_when_empty
    row=observed.observations[0]
    assert row.ref==event and row.association_evidence.raw_value=="alpha"
    assert row.fields[0]==("name","title","Title") and row.fields[2]==("result","result","raw-result")
    assert not row.runtime_verified
    edge=relations.rows[0].edge
    relations.rows=(RelatedItem(D.INCOMING,replace(edge,evidence=replace(edge.evidence,evidence_type=EvidenceType.PATTERN))),)
    assert read().coverage is S.ANALYSIS_PARTIAL and not read().observations
    relations.rows=(RelatedItem(D.INCOMING,replace(edge,evidence=replace(edge.evidence,span="wrong"))),)
    assert read().coverage is S.ANALYSIS_PARTIAL and not read().observations
    relations.rows=(RelatedItem(D.INCOMING,replace(edge,index_revision=8)),)
    with pytest.raises(ValueError):read()
    relations.rows=()
    assert read().coverage is S.NOT_OBSERVED and read().hide_when_empty
    assert read(replace(mapping,complete_scope=False)).coverage is S.ANALYSIS_PARTIAL
    relations.fail=True
    assert read().coverage is S.ANALYSIS_UNAVAILABLE and not read().hide_when_empty

def test_special_event_panel_preserves_status_and_exact_links(monkeypatch):
    monkeypatch.setenv("QT_QPA_PLATFORM","offscreen")
    from PySide6.QtWidgets import QApplication
    from dd_viewer.frontend.app.special_event_panel import SpecialEventPanel
    app=QApplication.instance() or QApplication([])
    hero,event,rev,mapping,index,relations=fixture()
    panel=SpecialEventPanel()
    panel.present(inspect_special_events(index,relations,hero,(hero.source_id,),rev))
    assert panel.categories.count()==3 and "UNSUPPORTED_SCHEMA" in panel.details.toPlainText()
    assert not panel.inspect.isEnabled()
    panel.present(inspect_special_events(index,relations,hero,(hero.source_id,),rev,mappings=(mapping,)))
    assert panel.events.count()==1
    panel.events.setCurrentRow(0)
    assert "events[0].class" in panel.details.toPlainText() and panel.details.isReadOnly()
    panel.links.setCurrentIndex(1)
    refs=[]
    panel.inspect_requested.connect(refs.append)
    panel.inspect.click()
    assert refs==[event]
    panel.show_exact_detail("Exact detail")
    assert panel.exact_detail.isReadOnly() and not panel.exact_detail.isHidden()
    panel.clear_detail()
    assert panel.exact_detail.isHidden() and panel.events.currentRow()==0 and panel.selected_ref()==event
    panel.links.addItem("Unrelated injected ref",hero)
    panel.links.setCurrentIndex(panel.links.count()-1)
    assert panel.selected_ref() is None and not panel.inspect.isEnabled()
    panel.links.setCurrentIndex(1)
    panel.set_current(False)
    assert not panel.inspect.isEnabled()
    relations.rows=()
    panel.present(inspect_special_events(index,relations,hero,(hero.source_id,),rev,mappings=(mapping,)))
    assert panel.categories.count()==2
    panel.close()
