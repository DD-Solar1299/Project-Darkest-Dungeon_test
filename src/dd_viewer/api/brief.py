"""Shorter copies of hero answers for AI programs.

The full answer repeats file references, positions and evidence for every value (about 590,000
characters for one hero of the real game), which AI programs cut off or refuse. Values and names stay as they are.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

# Where a value was read, and the same values a second time.
DROP = frozenset({"evidence", "fingerprint", "span", "file_ref", "info_ref", "art_ref", "candidates", "context_files", "raw_files",
                  "related_files", "related", "art_nodes", "art_raw", "components", "info_values", "parsed_data", "action", "record_ref",
                  "from_ref", "rule", "images", "relations", "metadata"})
NOTE = "Shortened: file references, evidence, art data and related records are left out. Pass \"full\": true for everything."


def _node(value: Mapping[str, Any]) -> dict:
    """One line of a .darkest file as {"line type": {field: [values]}}; a repeated field keeps every value."""
    fields: dict[str, list] = {}
    for f in value["fields"]:
        fields.setdefault(f["name"], []).extend(v["value"] for v in f["values"])
    return {value["name"]: fields}


def slim(value: Any) -> Any:
    if isinstance(value, list):
        return [slim(v) for v in value]
    if not isinstance(value, Mapping):
        return value
    if isinstance(value.get("name"), str) and isinstance(value.get("fields"), list) and all(
            isinstance(f, Mapping) and isinstance(f.get("values"), list) and "name" in f for f in value["fields"]):
        return _node(value)
    if "record_id" in value and "data_id" in value:
        return value["data_id"]
    if isinstance(value.get("edge"), Mapping) and "target_data_id" in value["edge"]:
        edge = value["edge"]
        return edge["target_data_id"] if edge.get("resolution") == "RESOLVED" else {"id": edge["target_data_id"], "resolution": edge.get("resolution")}
    if "ranks" in value and "fields" in value:      # launch and target: the raw text is in the skill's own line
        value = {k: v for k, v in value.items() if k != "fields"}
    return {k: slim(v) for k, v in value.items() if k not in DROP and v not in (None, [], {})}


def brief(result: Mapping[str, Any]) -> dict:
    """A copy of one Result (as JSON) with a shorter "data"; errors and warnings stay whole."""
    data = result.get("data")
    if not isinstance(data, Mapping):
        return dict(result)
    return {**result, "data": {**slim(data), "note": NOTE}}
