"""Hero Build > share file: finds the parts of a shared build here. The buttons are on the Hero Build screen."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="build_share",
    read_scope="build_share",
    service="dd_viewer.backend.services.common.build_share:BuildShareService",
    strings="build_share.json",
)
