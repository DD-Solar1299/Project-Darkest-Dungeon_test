"""A14 executes bounded candidate rules on a frozen I08 snapshot and I05 revision.

No physical safety proof exists. Game-specific catalog completeness and actual
Export remain UNKNOWN. The rules below are implementation candidates, not
new approved ACs. No direct parser/index writes or effect authorization.
"""
from dd_viewer.shared.models.workspace import WorkspaceSnapshot,WorkspaceRef,validated_files
from dd_viewer.shared.models.validation import (ValidationContext,RuleSpec,RuleObservation,
    RuleVerification,BlockingPolicy)
from dd_viewer.shared.models.parsed import ParseStatus
from dd_viewer.shared.models.serialization import TokenEdit
from dd_viewer.shared.errors import Severity
from dd_viewer.backend.validation.policy import evaluate

RULESET_VERSION="workspace-lexical-candidate-1"
MAX_FILES=1000
MAX_BYTES=64*1024*1024

class FrozenValidationService:
    def __init__(self,store,index,serializer):
        self._store=store
        self._index=index
        self._serializer=serializer

    def validate(self,snapshot,context,*,edits=(),observe_original=None):
        if not isinstance(snapshot,WorkspaceSnapshot) or not isinstance(context,ValidationContext):
            raise TypeError("typed frozen input required")
        if type(edits) is not tuple or any(not isinstance(e,TokenEdit) for e in edits):
            raise TypeError("typed lexical edit sequence required")
        catalog=[]
        observations=[]
        digest=snapshot.fingerprint
        def add(key,target,policy,status,reason,evidence=(digest,)):
            spec=RuleSpec(key,"1",target,context.scope,True,policy)
            catalog.append(spec)
            observations.append(RuleObservation(spec,status,Severity.INFO if status is RuleVerification.PASS else Severity.ERROR,evidence,reason))
        def safety(key,target,ok,reason):
            add(key,target,BlockingPolicy.SAVE_BLOCK,RuleVerification.PASS if ok else RuleVerification.FAIL,reason)
        uid=context.workspace_id
        baseline=None
        lease=None
        bound=(snapshot.ref.workspace_id==uid and digest==context.input_fingerprint and context.ruleset_version==RULESET_VERSION)
        current=None
        start_revision=self._index.revision
        try:
            current=self._store.current(uid)
            if context.draft_generation is None:
                bound=bound and current is not None and current.ref==context.committed_ref==snapshot.ref and current.manifest_fingerprint==digest
                if bound:
                    lease=self._store.acquire_reader(uid,ref=snapshot.ref)
                    baseline=self._store.read(lease)
                    bound=baseline==snapshot
            else:
                base_ref=context.committed_ref
                bound=bound and base_ref==(current.ref if current else None)
                bound=bound and snapshot.ref.revision==(0 if base_ref is None else base_ref.revision+1)
                bound=bound and snapshot.parent_revision==(None if base_ref is None else base_ref.revision)
                if bound and base_ref is not None:
                    lease=self._store.acquire_reader(uid,ref=base_ref)
                    baseline=self._store.read(lease)
        except (RuntimeError,LookupError,ValueError,PermissionError):
            bound=False
        try:
            safety("candidate.snapshot.context","snapshot",bound,"exact_snapshot_context" if bound else "snapshot_or_base_mismatch")
            try:
                logical=validated_files(snapshot.files)==snapshot.files
            except (TypeError,ValueError):
                logical=False
            safety("candidate.path.logical","manifest",logical,"lexical_paths_only")
            bounded=len(snapshot.files)<=MAX_FILES and sum(len(f.content) for f in snapshot.files)<=MAX_BYTES and len(edits)<=MAX_FILES*256
            safety("candidate.input.bounded","snapshot",bounded,"candidate_memory_limits")
            base_files={f.file_id:f for f in baseline.files} if baseline else {}
            base_paths={f.path.casefold():f.file_id for f in base_files.values()}
            ids={f.file_id for f in snapshot.files}
            # Deletion and identity-replacement plans need a separate exact proof.
            safety("candidate.copy.identity","manifest",set(base_files)<=ids and all(
                base_paths.get(f.path.casefold(),f.file_id)==f.file_id for f in snapshot.files),"no_unverified_removal_or_replacement")
            safety("candidate.edits.coverage","snapshot",all(e.file_id in ids for e in edits),"all_edits_target_snapshot")
            if bounded:
                by_id={}
                for e in edits:
                    by_id.setdefault(e.file_id,[]).append(e)
                for f in snapshot.files:
                    original=None
                    if bound and f.file_id not in base_files and f.origin and f.fingerprint!=f.origin.file_ref.fingerprint and observe_original:
                        try:
                            original=observe_original(f.origin)
                        except Exception:
                            original=None
                    row=self._serializer.inspect(uid,f,base=base_files.get(f.file_id),edits=tuple(by_id.get(f.file_id,())),
                        original_bytes=original,baseline_available=bound)
                    key=str(f.file_id)
                    evidence=(digest,f.fingerprint)
                    add("candidate.serialize."+key,f.path,BlockingPolicy.SAVE_BLOCK,row.preservation,row.reason,evidence)
                    status=(RuleVerification.PASS if row.syntax is ParseStatus.OK else
                        RuleVerification.UNKNOWN if row.syntax is ParseStatus.UNSUPPORTED else RuleVerification.FAIL)
                    add("candidate.syntax."+key,f.path,BlockingPolicy.EXPORT_BLOCK,status,row.syntax.value,evidence)
            try:
                stable=self._store.current(uid)==current and self._index.revision==start_revision==context.index_revision
            except (RuntimeError,LookupError,ValueError,PermissionError):
                stable=False
            safety("candidate.context.index","snapshot",stable,"index_and_pointer_rechecked")
            add("candidate.physical.safety","storage",BlockingPolicy.SAVE_BLOCK,RuleVerification.UNKNOWN,"A01_physical_gate_unverified")
            for key in ("schema","references","localization","resources","dependencies","game_rules"):
                add("candidate.game."+key,"snapshot",BlockingPolicy.EXPORT_BLOCK,RuleVerification.UNKNOWN,"mandatory_catalog_or_actual_evidence_unverified")
            # Complete only relative to this candidate catalog. Mandatory unknown
            # gates above prevent claiming complete approved game/OS validation.
            return evaluate(context,tuple(catalog),tuple(observations),catalog_complete=True)
        finally:
            if lease is not None:
                self._store.release_reader(lease)
