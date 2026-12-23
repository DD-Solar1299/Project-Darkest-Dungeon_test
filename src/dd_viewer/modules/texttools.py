from dd_viewer.modules import ScreenModule

# Text tools of the Resource Manager (find missing texts, tone guide, AI translation). The screens are parts
# of the "resource" module's text area, so there is no route here.
MODULE = ScreenModule(
    module_id="texttools",
    read_scope="texttools",
    service="dd_viewer.backend.services.texttools.reader:TextToolsReader",
    strings="texttools.json",
)
