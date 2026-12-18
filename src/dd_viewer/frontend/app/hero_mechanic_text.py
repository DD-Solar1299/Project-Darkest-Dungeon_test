"""Read-only presentation of the shared mechanic report. No rule evaluation."""
def mechanic_lines(report):
    if report is None:return ["ANALYSIS_UNAVAILABLE"]
    lines=[f"Discovery: {report.discovery_status}",
        f"Virtual mode: {report.selected_mode.data_id if report.selected_mode else 'NOT_SELECTED'}",
        f"Actual state: {report.actual_state_status}",
        f"Application: {report.state_application_status}",
        f"Resource / stage: {report.resource_stage_status}",
        "No verified game transitions, final-stat calculation or combat availability."]
    for row in report.evidence:
        lines.append(f"{row.kind} | {row.status} | {row.file_ref.path}:{row.node.line} | {row.ref.record_id if row.ref else 'raw node only'}")
        lines.extend(f"  .{field.name} {' '.join(t.raw for t in field.values)} | line {field.line}" for field in row.node.fields)
    for option in report.mode_options:
        lines.append(f"Mode {option.ref.data_id} | authored raid default {option.authored_raid_default} | {option.ref.record_id}")
    for row in report.skill_conditions:
        lines.append(f"{row.skill_id} | level {row.level} | {row.status} | {row.file_ref.path}:{row.line} | {row.ref.record_id if row.ref else 'UNBOUND'}")
        lines.extend(f"  .{field.name} {' '.join(t.raw for t in field.values)} | line {field.line}" for field in row.fields)
    return lines
