"""D03 pure validation gate policy. Does not validate OS or game behavior.
The catalog and observations must originate from trusted backend rule execution.
No physical effect consumer is wired; synthetic results cannot authorize writes.
"""
from uuid import uuid4
from dd_viewer.shared.models.validation import (ValidationContext,ValidationScope,RuleSpec,
    RuleObservation,RuleVerification,BlockingPolicy,ValidationReport)

def evaluate(context,catalog,observations,*,verified_exclusions=(),catalog_complete=False):
    """Missing/extra/duplicate/mismatched evidence is never a passing report.
    verified_exclusions are explicit trusted rule IDs, not UI reasons.
    """
    if not isinstance(context,ValidationContext) or type(catalog_complete) is not bool:
        raise TypeError("typed validation context required")
    if type(catalog) is not tuple or any(not isinstance(r,RuleSpec) for r in catalog):
        raise TypeError("typed rule catalog required")
    if type(observations) is not tuple or any(not isinstance(r,RuleObservation) for r in observations):
        raise TypeError("typed observations required")
    if type(verified_exclusions) is not tuple or any(type(v) is not str for v in verified_exclusions):
        raise TypeError("typed exclusions required")
    expected={r.rule_id:r for r in catalog}
    seen={}
    invalid=len(expected)!=len(catalog)
    for row in observations:
        rule=row.spec.rule_id
        if rule in seen or expected.get(rule)!=row.spec:
            invalid=True
        seen[rule]=row
    save=[]
    export=[]
    if invalid or set(verified_exclusions)-set(expected) or not catalog_complete:
        save.append("catalog_or_observation_incomplete")
    if not catalog or not any(r.mandatory and r.policy is BlockingPolicy.SAVE_BLOCK for r in catalog):
        save.append("safety_catalog_missing")
    if not any(r.mandatory and r.policy is BlockingPolicy.EXPORT_BLOCK for r in catalog):
        export.append("export_catalog_missing")
    if context.scope is not ValidationScope.FINAL:
        export.append("final_scope_required")
    if context.draft_generation is not None or context.committed_ref is None:
        export.append("committed_snapshot_required")
    # Partial-scope result cannot silently authorize a different scope.
    for spec in catalog:
        if spec.scope is not context.scope:
            if spec.mandatory:
                (save if spec.policy is BlockingPolicy.SAVE_BLOCK else export).append(spec.rule_id+":scope")
            continue
        row=seen.get(spec.rule_id)
        if row is None:
            if spec.mandatory:
                (save if spec.policy is BlockingPolicy.SAVE_BLOCK else export).append(spec.rule_id+":missing")
            continue
        valid_pass=(row.verification is RuleVerification.PASS and bool(row.evidence))
        valid_na=(row.verification is RuleVerification.NOT_APPLICABLE and bool(row.evidence)
            and bool(row.reason) and spec.rule_id in verified_exclusions)
        if spec.mandatory and not (valid_pass or valid_na):
            (save if spec.policy is BlockingPolicy.SAVE_BLOCK else export).append(spec.rule_id+":"+row.verification.value)
    return ValidationReport(uuid4(),context,observations,tuple(dict.fromkeys(save)),tuple(dict.fromkeys(export)))


def is_current(report,context):
    """Revision, generation, input digest, index, scope and ruleset all bind."""
    return isinstance(report,ValidationReport) and isinstance(context,ValidationContext) and report.context==context
