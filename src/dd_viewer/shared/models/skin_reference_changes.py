"""HS-07-07 supplied reference-change review, not a parser or rewrite plan.

Only explicit, current, source-bound endpoints and lexical rule evidence.
No inference of game reference syntax, native resolution, effective membership,
automatic edits or A14 authority.
"""
from dataclasses import dataclass,replace
from dd_viewer.shared.models.skin_integrity import IntegrityRequest,IntegrityTarget,require_integrity_request
from dd_viewer.shared.models.file_ref import _relative_path,ReadStatus
from dd_viewer.shared.models.skin_merge_destinations import ReferenceReview

@dataclass(frozen=True,slots=True)
class ReferenceEvidence:
    request: IntegrityRequest
    origin: IntegrityTarget
    target: IntegrityTarget
    declaration: str
    resolution: str # supplied SOURCE_RELATIVE / OWNER_RELATIVE / UNKNOWN
    evidence: tuple[str,...]

@dataclass(frozen=True,slots=True)
class ReferenceImpact:
    evidence: ReferenceEvidence
    owner_destination: str|None
    target_destination: str|None
    unchanged_resolution: str|None
    status: str

@dataclass(frozen=True,slots=True)
class ReferenceChangeInspection:
    request: IntegrityRequest
    impacts: tuple[ReferenceImpact,...]
    moved_files: tuple[ReferenceReview,...]
    unexamined_files: tuple[IntegrityTarget,...]
    blockers: tuple[str,...]
    status: str="DRAFT_BLOCKED"
    @property
    def automatic_rewrite_allowed(self):return False
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def inspect_reference_changes(request,evidence=()):
    require_integrity_request(request)
    if not isinstance(evidence,tuple):raise ValueError("explicit reference evidence tuple required")
    rows={}
    for row in request.destinations.rows:
        key=(row.source,row.resource.ref)
        if key in rows:raise ValueError("ambiguous mapped resource")
        rows[key]=row
    known=set(request.targets)
    hard_collision_rows={row for collision in request.destinations.collisions
        if collision.status!="SAME_CONTENT_DUPLICATE_CANDIDATE" for row in collision.claims}
    seen=set()
    examined=set()
    impacts=[]
    blockers=["REFERENCE_GRAPH_AUTHORITY_UNVERIFIED","REFERENCE_COVERAGE_UNVERIFIED",
        "NATIVE_RESOLUTION_RULE_UNVERIFIED","AUTOMATIC_REFERENCE_REWRITE_DISABLED","A14_VALIDATION_REQUIRED"]
    if not evidence:blockers.append("REFERENCE_EVIDENCE_PROVIDER_UNAVAILABLE")
    def resolved(owner,declaration,mode):
        if mode=="SOURCE_RELATIVE":return declaration
        parent=owner.rpartition("/")[0]
        return parent+"/"+declaration if parent else declaration
    def mapped(t):
        return rows.get((t.source,t.file))
    def excluded(row):
        return row is not None and row.status in ("FX_LOWER_DUPLICATE","FX_LOWER_EXCLUDED")
    for ev in evidence:
        if (not isinstance(ev,ReferenceEvidence) or ev.request!=request or
            not isinstance(ev.origin,IntegrityTarget) or not isinstance(ev.target,IntegrityTarget) or
            ev.origin not in known or ev.target not in known or ev.resolution not in ("SOURCE_RELATIVE","OWNER_RELATIVE","UNKNOWN") or
            not isinstance(ev.declaration,str) or not ev.declaration.strip() or
            not isinstance(ev.evidence,tuple) or not ev.evidence or any(not isinstance(x,str) or not x.strip() for x in ev.evidence)):
            raise ValueError("exact current reference endpoints and explicit evidence required")
        key=(ev.origin,ev.declaration)
        if key in seen:raise ValueError("duplicate or ambiguous declaration")
        seen.add(key)
        # Unknown syntax is preserved as text only, never normalized/resolved.
        if ev.resolution!="UNKNOWN":
            if not _relative_path(ev.declaration):raise ValueError("unsupported or unsafe declaration syntax")
            # Local lexical modes cannot establish a cross-source original binding.
            if ev.origin.source!=ev.target.source or resolved(ev.origin.file.path,ev.declaration,ev.resolution)!=ev.target.file.path:
                raise ValueError("supplied original lexical binding mismatch")
        origin=mapped(ev.origin)
        target=mapped(ev.target)
        op=origin.path if origin else None
        tp=target.path if target else None
        expected=None
        if excluded(origin):
            status="OWNER_EXCLUDED_REVIEW_REQUIRED"
        elif excluded(target):
            status="TARGET_EXCLUDED_REVIEW_REQUIRED"
        elif origin in hard_collision_rows or target in hard_collision_rows or any(
            row is not None and row.status=="FX_UNRESOLVED" for row in (origin,target)):
            status="REFERENCE_DESTINATION_CONFLICT"
        elif any(t.file.read_status is not ReadStatus.PRESENT or t.file.fingerprint is None for t in (ev.origin,ev.target)):
            status="REFERENCE_SOURCE_UNVERIFIED"
        elif op is None or tp is None:
            status="REFERENCE_DESTINATION_UNRESOLVED"
        elif ev.resolution=="UNKNOWN":
            status="REFERENCE_RESOLUTION_UNKNOWN"
        else:
            expected=resolved(op,ev.declaration,ev.resolution)
            status="SUPPLIED_LEXICAL_REFERENCE_UNCHANGED" if expected==tp else "REFERENCE_CHANGE_REQUIRED"
        examined.add(ev.origin)
        impacts.append(ReferenceImpact(ev,op,tp,expected,status))
        if status!="SUPPLIED_LEXICAL_REFERENCE_UNCHANGED":blockers.append(status)
    # One supplied edge never proves all declarations in the owning file.
    unexamined=tuple(t for t in request.targets if t not in examined)
    if request.destinations.references:blockers.append("MOVED_FILE_REFERENCE_REVIEW_REQUIRED")
    if unexamined:blockers.append("UNEXAMINED_REFERENCE_OWNERS")
    return ReferenceChangeInspection(request,tuple(impacts),request.destinations.references,unexamined,tuple(dict.fromkeys(blockers)))
