"""HS-16 resource integrity evidence, not an A14 authorization.

Observed candidates and explicitly supplied required files are distinct.
No filesystem access, trusted required-set inference or write permission.
"""
from dataclasses import dataclass
from dd_viewer.shared.models.identity import SourceRef,Fingerprint
from dd_viewer.shared.models.file_ref import FileRef,ReadStatus
from dd_viewer.shared.models.skin_merge_plan import HeroMergeDraft
from dd_viewer.shared.models.skin_merge_destinations import DestinationInspection,DestinationRule,ExplicitDestination,inspect_destinations

@dataclass(frozen=True,slots=True)
class IntegrityTarget:
    source: SourceRef
    file: FileRef
    required: bool=False

@dataclass(frozen=True,slots=True)
class IntegrityRequest:
    draft: HeroMergeDraft
    destinations: DestinationInspection
    mappings: tuple[ExplicitDestination,...]
    required: tuple[IntegrityTarget,...]
    targets: tuple[IntegrityTarget,...]

@dataclass(frozen=True,slots=True)
class ResourceProbe:
    request: IntegrityRequest
    target: IntegrityTarget
    status: str
    fingerprint: Fingerprint|None=None

@dataclass(frozen=True,slots=True)
class IntegrityRow:
    target: IntegrityTarget
    existence: str
    readability: str
    digest: str
    path_safety: str
    observed: Fingerprint|None
    issues: tuple[str,...]

@dataclass(frozen=True,slots=True)
class IntegrityFinding:
    code: str
    severity: str
    target: IntegrityTarget|None=None

@dataclass(frozen=True,slots=True)
class IntegrityInspection:
    request: IntegrityRequest
    rows: tuple[IntegrityRow,...]
    findings: tuple[IntegrityFinding,...]
    blockers: tuple[str,...]
    status: str="DRAFT_BLOCKED"
    @property
    def baseline_invalidated(self):
        return any(f.code in ("ORIGINAL_DIGEST_CHANGED","BASELINE_EXISTENCE_CHANGED","UNSAFE_OR_CHANGED") for f in self.findings)
    @property
    def recheck_required(self):return True
    @property
    def staging_allowed(self):return False
    @property
    def merge_allowed(self):return False
    @property
    def export_allowed(self):return False

def make_integrity_request(draft,*,rule=None,mappings=(),required=()):
    destinations=inspect_destinations(draft,rule=rule,mappings=mappings)
    if not isinstance(required,tuple):raise ValueError("explicit required file tuple required")
    known={s.source_id:s for s in draft.sources}
    targets={}
    def insert(t):
        if not isinstance(t,IntegrityTarget) or not isinstance(t.source,SourceRef) or not isinstance(t.file,FileRef) or type(t.required) is not bool or known.get(t.source.source_id)!=t.source:
            raise ValueError("exact current source target required")
        f=t.file
        f.require_exact()
        if f.source_id!=t.source.source_id or f.source!=t.source.source_type or f.absolute_path is not None:
            raise ValueError("exact relative source file required")
        k=(t.source.source_id,f.path.casefold())
        old=targets.get(k)
        if old is not None and old.file!=f:raise ValueError("ambiguous source path or fingerprint")
        targets[k]=IntegrityTarget(t.source,f,t.required or (old.required if old else False))
    # Include all observed claims, even lower FX claims. This is not the
    # effective/required set or a decision to copy any of them.
    for row in destinations.rows:insert(IntegrityTarget(row.source,row.resource.ref))
    seen=set()
    for t in required:
        if not isinstance(t,IntegrityTarget) or not isinstance(t.source,SourceRef) or not isinstance(t.file,FileRef) or t.required is not True:raise ValueError("explicit required target required")
        k=(t.source.source_id,t.file.path.casefold())
        if k in seen:raise ValueError("duplicate required target")
        seen.add(k)
        insert(t)
    return IntegrityRequest(draft,destinations,mappings,required,tuple(sorted(targets.values(),key=lambda t:(str(t.source.source_id),t.file.path))))

_PROBE_STATES={"READ_CHECKED","MISSING_AT_PROBE","INACCESSIBLE","UNSAFE_OR_CHANGED","SOURCE_UNAVAILABLE","READ_LIMIT_OR_ERROR","NOT_RUN"}

def require_integrity_request(request):
    """Rebuild the projection before any probe; equality is not freshness."""
    if not isinstance(request,IntegrityRequest) or not isinstance(request.destinations,DestinationInspection) or make_integrity_request(request.draft,rule=request.destinations.rule,
        mappings=request.mappings,required=request.required)!=request:
        raise ValueError("stale or mismatched integrity request")

def inspect_integrity(request,probes=()):
    require_integrity_request(request)
    if not isinstance(probes,tuple):raise ValueError("explicit probe tuple required")
    by_target={}
    for p in probes:
        if not isinstance(p,ResourceProbe) or p.request!=request or p.target not in request.targets or p.target in by_target:
            raise ValueError("stale, duplicate or mismatched probe")
        if p.status not in _PROBE_STATES or (p.status=="READ_CHECKED")!=isinstance(p.fingerprint,Fingerprint) or (p.status!="READ_CHECKED" and p.fingerprint is not None):
            raise ValueError("invalid probe evidence")
        by_target[p.target]=p
    findings=[]
    rows=[]
    def issue(code,severity="UNKNOWN",target=None):
        findings.append(IntegrityFinding(code,severity,target))
    for t in request.targets:
        p=by_target.get(t)
        state=p.status if p else "NOT_RUN"
        observed=p.fingerprint if p else None
        existence=readability=digest=safety="UNKNOWN"
        before=len(findings)
        if state=="READ_CHECKED":
            existence="PRESENT_AT_PROBE"
            readability="READABLE_AT_PROBE"
            safety="CONSERVATIVE_READ_CHECK_ONLY"
            if t.file.exists is False:issue("BASELINE_EXISTENCE_CHANGED","ERROR",t)
            if t.file.fingerprint is None:issue("BASELINE_DIGEST_UNAVAILABLE","UNKNOWN",t)
            elif observed!=t.file.fingerprint:
                digest="CHANGED"
                issue("ORIGINAL_DIGEST_CHANGED","ERROR",t)
            else:digest="MATCH_AT_PROBE"
        elif state=="MISSING_AT_PROBE":
            existence="MISSING_AT_PROBE"
            if t.file.exists is True:issue("BASELINE_EXISTENCE_CHANGED","ERROR",t)
            issue("REQUIRED_FILE_MISSING" if t.required else "OBSERVED_FILE_MISSING","ERROR",t)
        elif state in ("INACCESSIBLE","READ_LIMIT_OR_ERROR"):
            readability=state
            issue(state,"ERROR" if state=="INACCESSIBLE" else "UNKNOWN",t)
        elif state=="UNSAFE_OR_CHANGED":
            safety="REJECTED"
            issue(state,"ERROR",t)
        else:issue("LIVE_SOURCE_CHECK_UNAVAILABLE" if state=="SOURCE_UNAVAILABLE" else "LIVE_FILE_PROBE_NOT_RUN","UNKNOWN",t)
        if t.file.read_status is not ReadStatus.PRESENT:issue("BASELINE_READ_STATUS_UNVERIFIED","UNKNOWN",t)
        rows.append(IntegrityRow(t,existence,readability,digest,safety,observed,tuple(f.code for f in findings[before:])))
    for collision in request.destinations.collisions:
        issue(collision.status,"WARNING" if collision.status=="SAME_CONTENT_DUPLICATE_CANDIDATE" else "ERROR")
    for code in request.destinations.blockers:
        issue("DESTINATION:"+code)
    for code in request.draft.review.inspection.blockers:
        issue("REFERENCE:"+code,"ERROR" if code=="STATIC_DEPENDENCY_ISSUE" else "UNKNOWN")
    for code in request.draft.fx.blockers:issue("FX:"+code)
    for code in ("REQUIRED_SET_AUTHORITY_UNVERIFIED","WORKSPACE_BOUNDARY_UNVERIFIED",
        "A01_PHYSICAL_SAFETY_UNVERIFIED","PROBE_FRESHNESS_UNVERIFIED","PRE_OUTPUT_RECHECK_REQUIRED","A14_VALIDATION_REQUIRED"):
        issue(code)
    blockers=tuple(dict.fromkeys(f.code for f in findings if f.severity!="WARNING"))
    return IntegrityInspection(request,tuple(rows),tuple(findings),blockers)
