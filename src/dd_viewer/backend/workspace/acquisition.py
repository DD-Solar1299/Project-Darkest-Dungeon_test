"""I08 synthetic planning and isolated staging. No disk access or authority.

A trusted future A13 adapter must own approval, source observation, receipt
attestation, final validation and publication. These pure helpers are not
wired to bootstrap/UI/MCP and cannot commit or register anything.
"""
from dataclasses import dataclass,replace
from hashlib import sha256
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.workspace import WorkspaceDraft,WorkspaceFile,validated_files,files_fingerprint
from dd_viewer.shared.models.acquisition import (CopyMode,CopyStatus,ConflictKind,CopyRequest,CopyPlan,
    CopyDecision,ObservedInput,ArchiveReceipt,StagedItem,StagingReport)

MAX_ITEMS=1000
MAX_INPUT_BYTES=64*1024*1024


def _exact(draft,request):
    if not isinstance(draft,WorkspaceDraft) or not isinstance(request,CopyRequest):
        raise TypeError("typed draft/request required")
    if (draft.workspace_id,draft.base_ref,draft.generation,draft.fingerprint)!=(
        request.workspace_id,request.base_ref,request.generation,request.draft_fingerprint):
        raise ValueError("stale or unrelated draft")


def path_conflict(a,b):
    if a==b:
        return ConflictKind.PATH
    if a.casefold()==b.casefold():
        return ConflictKind.CASE
    aa,bb=a.split("/"),b.split("/")
    for x,y in zip(aa,bb):
        if x.casefold()!=y.casefold():
            return None
        if x!=y:
            return ConflictKind.CASE
    return ConflictKind.PREFIX


def plan_copy(draft,request):
    """Detect conflicts globally, not first-input-wins. Default never overwrites.
    Explicit groups only; support/type/physical identity must come from adapter.
    """
    _exact(draft,request)
    items=[(g.group_id,i) for g in request.groups for i in g.items]
    if len(items)>MAX_ITEMS or sum(i.selected.size for _,i in items)>MAX_INPUT_BYTES:
        raise ValueError("synthetic staging limit exceeded")
    conflicts={}
    for gid,i in items:
        for file in draft.files:
            conflict=ConflictKind.IDENTITY if i.copy_id==file.file_id else path_conflict(i.destination,file.path)
            if conflict is not None:
                conflicts[i.copy_id]=conflict
                break
    for n,(_,a) in enumerate(items):
        for _,b in items[n+1:]:
            conflict=path_conflict(a.destination,b.destination)
            if conflict is not None:
                conflicts.setdefault(a.copy_id,conflict)
                conflicts.setdefault(b.copy_id,conflict)
    # Duplicate exact registered origin may legitimately be copied to separate
    # paths; identical content/DataID does not authorize merging or replacing.
    decisions=[]
    for group in request.groups:
        blocked=any(i.copy_id in conflicts for i in group.items)
        for item in group.items:
            conflict=conflicts.get(item.copy_id)
            if conflict is not None:
                decisions.append(CopyDecision(group.group_id,item,CopyStatus.CONFLICT,"destination_conflict_skip",conflict))
            elif blocked:
                decisions.append(CopyDecision(group.group_id,item,CopyStatus.SKIPPED,"atomic_group_conflict"))
            else:
                decisions.append(CopyDecision(group.group_id,item,CopyStatus.READY,"candidate_only"))
    return CopyPlan(request,tuple(decisions))


@dataclass(frozen=True,slots=True)
class IsolatedStage:
    """Unpublished staged files only; no draft mutation or registry update."""
    plan: CopyPlan
    files: tuple[WorkspaceFile,...]
    report: StagingReport


def stage_copy(draft,plan,*,observe,attest_archive=None,cancelled=lambda:False):
    """Recompute preview, verify exact observed identity and bytes, group isolation.
    observe(selected) -> ObservedInput. For EXTERNAL, attest_archive(plan,item)
    -> (ArchiveReceipt, ObservedInput for registered archive). Both are trusted
    synthetic callbacks, not caller-provided success booleans.
    No external acquisition effect; staged archive evidence must already exist.
    """
    if not isinstance(plan,CopyPlan) or plan_copy(draft,plan.request)!=plan:
        raise ValueError("stale or forged plan")
    staged=[]
    reports=[]
    stopped=False
    archive_keys=set()
    for group in plan.request.groups:
        decisions=tuple(d for d in plan.decisions if d.group_id==group.group_id)
        if any(d.status is not CopyStatus.READY for d in decisions):
            reports.extend(StagedItem(d.group_id,d.item,d.status,d.reason) for d in decisions)
            continue
        temporary=[]
        rows=[]
        group_failed=False
        for d in decisions:
            item=d.item
            receipt=None
            if stopped or cancelled():
                stopped=True
                group_failed=True
                rows.append(StagedItem(group.group_id,item,CopyStatus.CANCELLED,"cancelled_before_stage"))
                continue
            try:
                observed=observe(item.selected)
                if not isinstance(observed,ObservedInput) or observed.selected!=item.selected or not _matches(observed,item.selected):
                    raise ValueError("input changed")
                origin=item.selected.origin
                if plan.request.mode is CopyMode.EXTERNAL:
                    if attest_archive is None:
                        rows.append(StagedItem(group.group_id,item,CopyStatus.BLOCKED,"archive_registration_required"))
                        group_failed=True
                        continue
                    receipt,archive=attest_archive(plan,item)
                    if (not isinstance(receipt,ArchiveReceipt) or receipt.operation_id!=plan.request.operation_id or
                        receipt.plan_fingerprint!=plan.fingerprint or receipt.input!=item.selected):
                        raise ValueError("archive receipt mismatch")
                    origin=receipt.archived_origin
                    key=(origin.source_ref.source_id,origin.file_ref.path.casefold())
                    if key in archive_keys:
                        raise ValueError("archive reuse requires separate confirmed receipt policy")
                    archive_keys.add(key)
                    if (not isinstance(archive,ObservedInput) or archive.selected.origin!=origin or
                        archive.selected.size!=item.selected.size or archive.selected.fingerprint!=item.selected.fingerprint or
                        not _matches(archive,archive.selected)):
                        raise ValueError("archive bytes changed")
                    observed=archive
                temporary.append(WorkspaceFile(item.copy_id,item.destination,observed.content,origin))
                rows.append(StagedItem(group.group_id,item,CopyStatus.STAGED,"synthetic_stage_only",receipt))
            except Exception:
                group_failed=True
                rows.append(StagedItem(group.group_id,item,CopyStatus.ERROR,"input_or_archive_unverified",receipt if isinstance(receipt,ArchiveReceipt) and receipt.operation_id==plan.request.operation_id and receipt.plan_fingerprint==plan.fingerprint and receipt.input==item.selected else None))
        if not stopped and cancelled():
            stopped=True
            group_failed=True
        if group_failed:
            reports.extend(replace(row,status=CopyStatus.CANCELLED if stopped else CopyStatus.SKIPPED,
                reason="atomic_group_not_staged") if row.status is CopyStatus.STAGED else row for row in rows)
        else:
            validated_files((*draft.files,*staged,*temporary))
            staged.extend(temporary)
            reports.extend(rows)
    files=validated_files(tuple(staged))
    return IsolatedStage(plan,files,StagingReport(plan.fingerprint,tuple(reports),files_fingerprint(files),stopped))


def _matches(observed,selected):
    return len(observed.content)==selected.size and sha256(observed.content).hexdigest()==selected.fingerprint.digest


def project_staged(draft,stage):
    """Synthetic candidate projection only; no authority, publication or undo.
    Final effect consumer must verify trusted approval, observation, validation,
    storage safety and actual manifest independently. Not exposed in product.
    """
    if not isinstance(stage,IsolatedStage) or plan_copy(draft,stage.plan.request)!=stage.plan:
        raise ValueError("stale or forged staging")
    if stage.report.plan_fingerprint!=stage.plan.fingerprint or files_fingerprint(stage.files)!=stage.report.staged_fingerprint:
        raise ValueError("staging digest mismatch")
    if stage.report.cancelled or any(row.status is CopyStatus.CANCELLED for row in stage.report.items):
        raise ValueError("cancelled staging cannot project")
    if len(stage.report.items)!=len(stage.plan.decisions):
        raise ValueError("incomplete staging report")
    expected={}
    archive_keys=set()
    for d,r in zip(stage.plan.decisions,stage.report.items):
        if (d.group_id,d.item)!=(r.group_id,r.item):
            raise ValueError("staging report mismatch")
        if d.status is not CopyStatus.READY and r.status is not d.status:
            raise ValueError("planned skip or conflict changed")
        if r.status not in (CopyStatus.STAGED,CopyStatus.SKIPPED,CopyStatus.CONFLICT,CopyStatus.ERROR,CopyStatus.BLOCKED):
            raise ValueError("invalid terminal staging state")
        if r.status is CopyStatus.STAGED:
            if d.status is not CopyStatus.READY:
                raise ValueError("conflicting item staged")
            origin=d.item.selected.origin
            if stage.plan.request.mode is CopyMode.EXTERNAL:
                receipt=r.archive
                if (not isinstance(receipt,ArchiveReceipt) or receipt.operation_id!=stage.plan.request.operation_id or
                    receipt.plan_fingerprint!=stage.plan.fingerprint or receipt.input!=d.item.selected):
                    raise ValueError("missing exact acquisition evidence")
                origin=receipt.archived_origin
                key=(origin.source_ref.source_id,origin.file_ref.path.casefold())
                if key in archive_keys:
                    raise ValueError("archive reuse not approved")
                archive_keys.add(key)
            expected[d.item.copy_id]=(d.item,origin)
    for group in stage.plan.request.groups:
        count=sum(i.copy_id in expected for i in group.items)
        if count not in (0,len(group.items)):
            raise ValueError("partial atomic group")
    if set(expected)!={f.file_id for f in stage.files}:
        raise ValueError("unexpected staged files")
    for f in stage.files:
        item,origin=expected[f.file_id]
        if (f.path,f.origin,f.fingerprint,len(f.content))!=(item.destination,origin,item.selected.fingerprint,item.selected.size):
            raise ValueError("staged file mismatch")
    return replace(draft,generation=draft.generation+1,files=(*draft.files,*stage.files)) if stage.files else draft
