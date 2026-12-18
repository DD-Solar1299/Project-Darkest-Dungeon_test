"""A13 local worker adapter over existing I08 volatile draft collection.

No second store, registry registration or disk write. Read scans are supplied
by the same read session; no caller-supplied validation or OS authority.
"""
from dataclasses import replace
from uuid import UUID,uuid4
from dd_viewer.shared.contracts.skin_plan_session import SkinPlanIntent,SkinPlanRow,SkinPlanView,SkinPlanWorkspaceRow
from dd_viewer.shared.models.skin_config import (capture_skin_config,decode_config,config_path,
    prepare_config_file,prepare_load)
from dd_viewer.shared.models.skin_config_restore import project_restored_intents
from dd_viewer.backend.workspace.draft import new_draft

class SkinPlanDraftSession:
    def __init__(self,drafts,editors,*,revision,clock,max_drafts,max_bytes,ttl):
        self._drafts,self._editors=drafts,editors
        self._revision,self._clock=revision,clock
        self._max_drafts,self._max_bytes,self._ttl=max_drafts,max_bytes,ttl
        self._pending=None

    def cancel(self):
        self._pending=None

    def rows(self):
        rows=[]
        for d in self._drafts.values():
            if d.base_ref is not None:continue
            for f in d.files:
                if f.origin is not None or not f.path.startswith("skin-plans/") or not f.path.endswith(".json"):continue
                try:
                    pid=UUID(f.path[11:-5])
                    if f.path!=config_path(pid):continue
                except (ValueError,TypeError):continue
                parsed=decode_config(f.content)
                doc=parsed.config
                status=parsed.status
                if doc is not None and (doc.workspace_id!=d.workspace_id or doc.plan_id!=pid or doc.base_revision is not None or doc.draft_generation>=d.generation):
                    doc=None
                    status="WORKSPACE_CONTEXT_MISMATCH"
                rows.append(SkinPlanRow(d.workspace_id,d.generation,pid,f.file_id,f.fingerprint,
                    doc.pack_name if doc else str(pid),parsed.schema_version,status,len(doc.heroes) if doc else 0,
                    d.workspace_id in self._editors))
        return tuple(rows)

    def workspace_targets(self):
        # Existing ordinary drafts only. An open editor owns its snapshot;
        # do not bypass it. A reserved namespace collision is not an empty slot.
        return tuple(SkinPlanWorkspaceRow(d.workspace_id,d.generation,d.fingerprint,
            sum(f.origin is not None for f in d.files))
            for d in self._drafts.values()
            if d.base_ref is None and d.workspace_id not in self._editors
            and any(f.origin is not None for f in d.files)
            and not any(f.path.casefold().split("/")[0]=="skin-plans" for f in d.files))

    def _workspace_target(self,row):
        if row not in self.workspace_targets():
            raise ValueError("unknown, occupied, editing or stale Workspace target")
        return self._drafts[row.workspace_id]

    def _view(self,status,**kw):
        return SkinPlanView(self.rows(),self._revision(),status,
            workspace_targets=self.workspace_targets(),**kw)

    def _target(self,row):
        if row not in self.rows() or row.editing_opened or row.read_status!="PARSED_RECHECK_REQUIRED":
            raise ValueError("unknown, unsupported or stale plan target")
        d=self._drafts[row.workspace_id]
        f=next(f for f in d.files if f.file_id==row.file_id)
        return d,f,decode_config(f.content).config

    def _check_inputs(self,intent,scan,cancelled):
        rev=self._revision()
        for i in intent.inputs:
            if cancelled() or i.report.index_revision!=rev:
                raise ValueError("cancelled or stale plan revision")
            ids=tuple(s.source.source_id for s in i.report.sources)
            if scan(i.report.hero_ref,ids,rev)!=i.report:
                raise ValueError("changed committed skin observation")
        if cancelled() or self._revision()!=rev:raise ValueError("cancelled or stale scan")
        return rev

    def _budget(self,before,after,new):
        if new and len(self._drafts)>=self._max_drafts:raise ValueError("draft limit")
        total=sum(len(f.content) for d in self._drafts.values() for f in d.files)
        delta=sum(len(f.content) for f in after.files)-(0 if new else sum(len(f.content) for f in before.files))
        if total+delta>self._max_bytes:raise ValueError("draft byte limit")

    def execute(self,intent,*,scan,cancelled):
        if not isinstance(intent,SkinPlanIntent):raise TypeError("typed skin plan intent required")
        if cancelled():raise ValueError("cancelled")
        op=intent.operation
        if op=="LIST":
            self.cancel()
            return self._view("LISTED")
        if op=="CANCEL":
            if self._pending is None or self._pending[0]!=intent.preview_id:raise ValueError("unknown preview")
            self.cancel()
            return self._view("CANCELLED")
        if op=="PREVIEW_SAVE":
            self.cancel()
            rev=self._check_inputs(intent,scan,cancelled)
            if intent.target is None:
                before=new_draft(uuid4())
                pid,fid,old=uuid4(),uuid4(),None
            elif isinstance(intent.target,SkinPlanWorkspaceRow):
                before=self._workspace_target(intent.target)
                pid,fid,old=uuid4(),uuid4(),None
            else:
                before,f,_=self._target(intent.target)
                pid,fid,old=intent.target.plan_id,f.file_id,f.fingerprint
            doc=capture_skin_config(before.workspace_id,pid,None,before.generation,intent.pack_name,intent.inputs)
            proposed=prepare_config_file(before,doc,fid,expected_existing=old)
            after=replace(before,generation=before.generation+1,
                files=tuple(f for f in before.files if f.path!=proposed.path)+(proposed,))
            self._budget(before,after,intent.target is None)
            token=uuid4()
            self._pending=(token,intent,before,after,doc,rev,self._clock()+self._ttl)
            return self._view("SAVE_PREVIEW_ONLY",preview_id=token,config=doc)
        if op=="APPLY_SAVE":
            pending=self._pending
            self.cancel()
            if pending is None or pending[0]!=intent.preview_id:raise ValueError("unknown or consumed preview")
            _,request,before,after,doc,rev,expires=pending
            if self._clock()>expires or self._check_inputs(request,scan,cancelled)!=rev:
                raise ValueError("expired or stale preview")
            new=request.target is None
            if new:
                if before.workspace_id in self._drafts:raise ValueError("target draft changed")
            else:
                latest=(self._workspace_target(request.target) if isinstance(request.target,SkinPlanWorkspaceRow)
                    else self._target(request.target)[0])
                if latest!=before:raise ValueError("target draft changed")
            self._budget(before,after,new)
            if cancelled() or self._revision()!=rev or self._clock()>expires:
                raise ValueError("cancelled, expired or stale preview")
            # Build the resulting row before publication, so a projection
            # exception cannot turn a successful mutation into a failed reply.
            file=next(f for f in after.files if f.path==config_path(doc.plan_id))
            if decode_config(file.content).config!=doc:
                raise ValueError("configuration readback mismatch")
            row=SkinPlanRow(after.workspace_id,after.generation,doc.plan_id,file.file_id,
                file.fingerprint,doc.pack_name,doc.schema_version,"PARSED_RECHECK_REQUIRED",len(doc.heroes))
            rows=tuple(replace(r,generation=after.generation) if r.workspace_id==after.workspace_id else r
                for r in self.rows() if (r.workspace_id,r.plan_id)!=(row.workspace_id,row.plan_id))+(row,)
            targets=tuple(t for t in self.workspace_targets() if t.workspace_id!=after.workspace_id)
            result=SkinPlanView(rows,rev,"VOLATILE_DRAFT_UPDATED",selected=row,config=doc,
                workspace_targets=targets)
            if cancelled() or self._revision()!=rev or self._clock()>expires:
                raise ValueError("cancelled, expired or stale preview")
            self._drafts[after.workspace_id]=after
            return result
        self.cancel()
        before,_,doc=self._target(intent.target)
        rev=self._revision()
        reports=[]
        for h in doc.heroes:
            if cancelled():raise ValueError("cancelled")
            report=scan(h.hero,None,rev)
            if report is not None:
                if report.index_revision!=rev or report.hero_ref.record_id!=h.hero.record_id:
                    raise ValueError("unexpected restore observation")
                reports.append(report)
        if cancelled() or self._revision()!=rev or self._target(intent.target)[0]!=before:
            raise ValueError("restore context changed")
        reports=tuple(reports)
        proposal=prepare_load(doc,doc,doc,reports)
        restored=project_restored_intents(proposal,doc,doc,reports,confirmed=True)
        return self._view(restored.status,selected=intent.target,config=doc,restored=restored)
