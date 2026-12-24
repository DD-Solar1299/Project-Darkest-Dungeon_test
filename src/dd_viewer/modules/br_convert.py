"""Tools > Black Reliquary conversion: which way to choose, the converted copy and the supplement mod."""
from dd_viewer.modules import ModuleRoute, ScreenModule

MODULE = ScreenModule(
    module_id="brconvert",
    routes=(ModuleRoute("tools.br_convert", "검은 성물용 변환", "Black Reliquary Conversion"),),
    panel="dd_viewer.modules._br_convert_setup:create_panel",
    address_params=frozenset({"mod", "view"}),
    strings="br_convert.json",
)
