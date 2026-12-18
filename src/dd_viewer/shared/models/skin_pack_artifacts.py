"""HS-19-08 candidate internal review artifacts, not materialized pack files.

Reuse the HS-18 configuration schema. Record observations and explicit
requests, never claim that a file operation, commit or game test ran.
No I/O, native manifest approval, restoration authority or output permission.
"""
from dataclasses import dataclass,field
from hashlib import sha256
import json
from dd_viewer.shared.models.identity import Fingerprint
from dd_viewer.shared.models.skin_config import encode_config
from dd_viewer.shared.models.skin_pack_file_plan import MetadataGenerationReview,review_metadata_generation

PREVIEW_SCHEMA_VERSION=1
MAX_PREVIEW_BYTES=8*1024*1024 # provisional per-artifact bound

def _json(obj):
    return json.dumps(obj,ensure_ascii=True,sort_keys=True,separators=(",",":"),allow_nan=False).encode("ascii")

def _fingerprint(data):
    return Fingerprint(sha256(data).hexdigest()) if data is not None else None

def _digest(fp):
    return fp.digest if fp is not None else None

def _source(source):
    return {"source_id":str(source.source_id),"source_type":source.source_type.value,
        "root_ref":str(source.root_ref),"source_revision":source.source_revision,"status":source.status.value}

def _file(source,ref):
    ref.require_exact()
    if ref.absolute_path is not None or ref.source_id!=source.source_id or ref.source!=source.source_type:
        raise ValueError("exact redacted source file required")
    return {"source":_source(source),"path":ref.path,"file_type":ref.file_type.value,
        "recorded_sha256":_digest(ref.fingerprint),"read_status":ref.read_status.value,"exists":ref.exists}

def _target(t):
    return {"file":_file(t.source,t.file),"supplied_required":t.required}

@dataclass(frozen=True,slots=True)
class PackArtifactPreview:
    metadata: MetadataGenerationReview
    manifest_preview: bytes|None=field(repr=False)
    log_preview: bytes|None=field(repr=False)
    manifest_fingerprint: Fingerprint|None
    log_fingerprint: Fingerprint|None
    event_count: int
    blockers: tuple[str,...]
    status: str="PREVIEW_ONLY"
    @property
    def materialized(self):return False
    @property
    def staging_allowed(self):return False
    @property
    def export_allowed(self):return False

def prepare_artifact_preview(metadata):
    if not isinstance(metadata,MetadataGenerationReview):
        raise ValueError("exact metadata review required")
    formats=tuple(r.supplied_format for r in metadata.requirements if r.supplied_format is not None)
    if review_metadata_generation(metadata.file_plan,formats)!=metadata:
        raise ValueError("stale or mismatched metadata review")
    plan=metadata.file_plan
    pack=plan.preparation
    blockers=list(metadata.blockers)
    blockers.extend(("PREVIEW_NOT_MATERIALIZED","ARTIFACT_SCHEMA_AUTHORITY_UNVERIFIED",
        "ACTUAL_EXECUTION_LOG_UNAVAILABLE","GAME_RECOGNITION_NOT_RUN"))
    workspace=pack.workspace
    context={"workspace_id":str(workspace.workspace_id) if workspace else None,
        "plan_id":str(pack.config.plan_id) if pack.config else None,
        "workspace_base_revision":workspace.base_ref.revision if workspace and workspace.base_ref else None,
        "draft_generation":workspace.generation if workspace else None,
        "workspace_draft_sha256":_digest(workspace.fingerprint) if workspace else None,
        "index_revision":pack.draft.index_revision}
    events=[]
    def event(kind,**fields):
        events.append({"sequence":len(events)+1,"kind":kind,**fields})
    event("PREPARATION",status=pack.status,context=context,
        pack_name_status=pack.name.status,pack_name_issues=pack.name.issues)
    for conflict in pack.cross_hero_conflicts:
        event("CROSS_HERO_COLLISION",code=conflict.code,path=conflict.path,
            claims=[{"hero_id":str(c.hero_id),"file":_file(c.observation.source,c.observation.resource.ref),
                     "destination":c.observation.path} for c in conflict.claims])
    for row in plan.rows:
        claim=row.claim
        obs=claim.observation
        event("FILE_REQUEST",hero_id=str(claim.hero_id),file=_file(obs.source,obs.resource.ref),
            role=obs.resource.role,scope=obs.scope,destination=obs.path,observation_status=obs.status,
            decision=row.decision,decision_reason_sha256=_digest(_fingerprint(_json(row.reason))),
            review_status=row.status,expected_copy_sha256=_digest(row.expected_digest),execution_status="NOT_RUN")
    for row in plan.required_coverage:
        event("REQUIRED_COVERAGE",hero_id=str(row.hero_id),target=_target(row.target),status=row.status)
    for hero in pack.heroes:
        uid=str(hero.draft.hero_ref.record_id)
        for collision in hero.integrity.request.destinations.collisions:
            event("DESTINATION_COLLISION",hero_id=uid,code=collision.status,paths=collision.paths,
                claims=[{"file":_file(c.source,c.resource.ref),"destination":c.path} for c in collision.claims])
        for row in hero.integrity.rows:
            event("INTEGRITY_OBSERVATION",hero_id=uid,target=_target(row.target),existence=row.existence,
                readability=row.readability,digest_status=row.digest,path_safety=row.path_safety,
                observed_sha256=_digest(row.observed),issues=row.issues)
        for finding in hero.integrity.findings:
            event("INTEGRITY_FINDING",hero_id=uid,code=finding.code,severity=finding.severity,
                target=_target(finding.target) if finding.target else None)
        for impact in hero.references.impacts:
            event("REFERENCE_REVIEW",hero_id=uid,origin=_target(impact.evidence.origin),target=_target(impact.evidence.target),
                resolution=impact.evidence.resolution,owner_destination=impact.owner_destination,
                target_destination=impact.target_destination,status=impact.status)
    for item in metadata.requirements:
        event("METADATA_REQUIREMENT",filename=item.filename,status=item.status,execution_status="NOT_RUN")
    manifest=None
    if pack.config is None:
        blockers.append("MANIFEST_CONFIGURATION_UNBOUND")
    else:
        # Store the canonical HS-18 document as data, not a second independent
        # restore schema. This is an internal review envelope only.
        try:
            config_bytes=encode_config(pack.config)
            payload={"kind":"SKIN_PACK_REVIEW_MANIFEST","preview_schema_version":PREVIEW_SCHEMA_VERSION,
                "context":context,"configuration":json.loads(config_bytes),
                "configuration_sha256":_digest(_fingerprint(config_bytes)),
                "source_observations":[{"source":_source(s.source),"hero_ids":[str(x) for x in s.hero_ids],
                    "uses":s.uses,"dependency_status":s.dependency_status} for s in pack.sources],
                "review_events":events,"review_blockers":tuple(dict.fromkeys(blockers)),
                "materialization":"NOT_RUN","game_recognition":"NOT_RUN","activation":"NOT_RUN","actual_application":"NOT_RUN"}
            candidate=_json(payload)+b"\n"
            if len(candidate)<=MAX_PREVIEW_BYTES:manifest=candidate
            else:blockers.append("MANIFEST_PREVIEW_SIZE_LIMIT")
        except (ValueError,TypeError,UnicodeError):
            blockers.append("MANIFEST_CONFIGURATION_ENCODING_FAILED")
    event("REVIEW_END",status="BLOCKED",blockers=tuple(dict.fromkeys(blockers)),
        manifest_preview_sha256=_digest(_fingerprint(manifest)),staging="NOT_RUN",commit="NOT_RUN",
        export="NOT_RUN",game_recognition="NOT_RUN",activation="NOT_RUN",actual_application="NOT_RUN")
    # Deterministic JSON lines for inspection, no invented timestamps,
    # operation results, raw arbitrary user reasons or physical paths.
    header=_json({"kind":"SKIN_PACK_REVIEW_LOG","preview_schema_version":PREVIEW_SCHEMA_VERSION,
        "ordering":"REVIEW_SEQUENCE_NOT_EXECUTION_TIME"})+b"\n"
    log=header+b"".join(_json(row)+b"\n" for row in events)
    if len(log)>MAX_PREVIEW_BYTES:
        log=None
        blockers.append("LOG_PREVIEW_SIZE_LIMIT")
    return PackArtifactPreview(metadata,manifest,log,_fingerprint(manifest),_fingerprint(log),
        len(events),tuple(dict.fromkeys(blockers)))

def require_artifact_preview(preview):
    if not isinstance(preview,PackArtifactPreview) or prepare_artifact_preview(preview.metadata)!=preview:
        raise ValueError("exact artifact preview required")
