"""The "make a document" button of the viewer screens: opens Document Export with that record ticked."""
from dd_viewer.frontend.components.primitives import ActionButton
from dd_viewer.shared.models.address import Address
from dd_viewer.shared.models.document_export import ROUTE


def document_address(category, data_id, source_id):
    return str(Address(ROUTE, (("category", category), ("id", data_id), ("source", str(source_id)))))


def document_button(shell, category, data_id, source_id):
    """None when this window has no Document Export."""
    if "document" not in getattr(shell, "module_panels", {}):
        return None
    button = ActionButton(shell.ui("alpha.document.send"))
    button.setObjectName("documentLink")
    address = document_address(category, data_id, source_id)
    button.clicked.connect(lambda *_: shell.open_address(address))
    return button
