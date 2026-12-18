"""Internal multi-format review planning; no export or publication authority."""
from dd_viewer.backend.services.common.document_template import (
    DocumentFormat, plan_document,
)


def plan_formats(dataset, *, template_id, version, document_type, formats):
    """Reuse one frozen selection for each requested format, in caller order.

    Return immutable candidate plans, not a multi-file save operation.
    All requested formats must resolve; never silently fall back or skip.
    """
    if type(formats) is not tuple or not formats:
        raise ValueError("immutable nonempty format selection required")
    if any(not isinstance(fmt, DocumentFormat) for fmt in formats):
        raise TypeError("typed document formats required")
    if len(set(formats)) != len(formats):
        raise ValueError("duplicate format")
    return tuple(plan_document(dataset, template_id=template_id, version=version,
                               document_type=document_type, format=fmt)
                 for fmt in formats)
