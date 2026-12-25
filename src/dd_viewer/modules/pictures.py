"""Pictures shown in lists: a read service without a screen, and the words of the shared list."""
from dd_viewer.modules import ScreenModule

MODULE = ScreenModule(
    module_id="pictures",
    read_scope="pictures",
    service="dd_viewer.backend.services.common.pictures:create",
    strings="pictures.json",
)
