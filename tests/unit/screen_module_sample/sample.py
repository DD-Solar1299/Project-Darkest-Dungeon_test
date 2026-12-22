from dd_viewer.modules import ScreenModule, ModuleGroup, ModuleRoute

MODULE = ScreenModule(
    module_id="sample",
    groups=(ModuleGroup("analysis", "분석 및 연구", "Analysis & Research", icon="book", after="codex"),),
    routes=(ModuleRoute("analysis.relations", "데이터 관계 탐색기", "Data Relations"),
            ModuleRoute("analysis.systems", "게임 시스템 탐색기", "Game Systems"),
            "codex.narration",          # existing deferred route, now owned here
            "curio.list"),              # existing catalog route: the module screen wins
    panel="tests.unit.screen_module_sample.sample_parts:SamplePanel",
    address_params=frozenset({"type", "id", "source"}),
    read_scope="sample",
    service="tests.unit.screen_module_sample.sample_parts:SampleService",
    strings="sample.json",
)
