"""Read-only presentation of the shared mechanic report. No rule evaluation."""
from dd_viewer.frontend.ui_language import ui_text


def mechanic_lines(report,ui=None):
    ui=ui or (lambda key:ui_text("en",key))
    if report is None:return ["ANALYSIS_UNAVAILABLE"]
    lines=[ui("label.discovery_value").format(report_discovery_status=report.discovery_status),
        ui("label.virtual_mode_value").format(selected_mode_data_id=report.selected_mode.data_id if report.selected_mode else "NOT_SELECTED"),
        ui("label.actual_state_value").format(report_actual_state_status=report.actual_state_status),
        ui("label.application_value").format(report_state_application_status=report.state_application_status),
        ui("label.resource_stage_value").format(report_resource_stage_status=report.resource_stage_status),
        ui("label.no_verified_game_transitions_final_stat_calculation_or_combat_availabi")]
    for row in report.evidence:
        lines.append(f"{row.kind} | {row.status} | {row.file_ref.path}:{row.node.line} | {row.ref.record_id if row.ref else ui('alpha.report.raw_node')}")
        lines.extend(ui("label.value_value_line_value").format(field_name=field.name,value_1=" ".join(t.raw for t in field.values),field_line=field.line) for field in row.node.fields)
    for option in report.mode_options:
        lines.append(ui("label.mode_value_authored_raid_default_value_value").format(ref_data_id=option.ref.data_id,option_authored_raid_default=option.authored_raid_default,ref_record_id=option.ref.record_id))
    for row in report.skill_conditions:
        lines.append(ui("field.value_level_value_value_value_value_value").format(row_skill_id=row.skill_id,row_level=row.level,row_status=row.status,file_ref_path=row.file_ref.path,row_line=row.line,ref_record_id=row.ref.record_id if row.ref else "UNBOUND"))
        lines.extend(ui("label.value_value_line_value").format(field_name=field.name,value_1=" ".join(t.raw for t in field.values),field_line=field.line) for field in row.fields)
    return lines
