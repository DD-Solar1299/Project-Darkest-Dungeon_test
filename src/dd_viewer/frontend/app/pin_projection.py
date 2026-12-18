"""Viewer-list consumer helper: partition only the supplied filtered, sorted rows.
No global pin reordering of paged search, deletion or inferred identity.
"""
from dd_viewer.shared.models.preferences import Pin


def partition_pins(rows,pins,view,*,record_ref):
    selected={(p.record_ref.source_id,p.record_ref.record_id) for p in pins if isinstance(p,Pin) and p.view==view}
    pinned,ordinary=[],[]
    for row in rows:
        ref=record_ref(row)
        (pinned if (ref.source_id,ref.record_id) in selected else ordinary).append(row)
    return tuple(pinned),tuple(ordinary)
