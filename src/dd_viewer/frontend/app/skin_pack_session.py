"""P02 transient explicit multi-hero selection; no persistence or authority."""
from dd_viewer.shared.models.hero_skins import SkinScanResult
from dd_viewer.shared.models.skin_merge_plan import HeroPlanInput, project_skin_pack


class PackSession:
    def __init__(self):
        self.inputs=()

    def clear(self):
        self.inputs=()

    def accept_revision(self,revision):
        if self.inputs and any(i.report.index_revision!=revision for i in self.inputs):
            self.clear()
            return False
        return True

    def accept_report(self,report):
        if not isinstance(report,SkinScanResult):
            raise TypeError("exact skin report required")
        if not self.accept_revision(report.index_revision):return False
        observed={row.source.source_id:row.source for row in report.sources}
        for inp in self.inputs:
            prior=inp.report
            if (prior.hero_ref.record_id==report.hero_ref.record_id and prior!=report
                or any(s.source.source_id in observed and observed[s.source.source_id]!=s.source
                       for s in prior.sources)):
                self.clear()
                return False
        return True

    def capture(self,inputs):
        if not isinstance(inputs,HeroPlanInput):
            raise TypeError("exact current hero input required")
        if not inputs.selected and not inputs.fx_selection.enabled_ids:
            raise ValueError("explicit skin or FX selection required")
        if any(c not in inputs.report.candidates for c in inputs.selected):
            raise ValueError("selection outside current scan")
        if not self.accept_report(inputs.report):
            raise ValueError("previous pack session invalidated; reconfirm")
        candidate=tuple(i for i in self.inputs if i.report.hero_ref.record_id!=inputs.report.hero_ref.record_id)+(inputs,)
        project_skin_pack(candidate)
        self.inputs=candidate

    def remove(self,hero_id):
        self.inputs=tuple(i for i in self.inputs if i.report.hero_ref.record_id!=hero_id)
