"""Mod Builder vocabulary shared by the merge service and its screen (tools.mod_builder).

Mod Builder combines several mods (other people's mods or the ones made in this program),
lets the user pick which features go in, and hands the result to Data Files > Export Mod.
"""

ROUTE = "tools.mod_builder"
MERGE_ROUTE = "tools.mod_merge"      # the merge page inside that screen
EXPORT_ROUTE = "data.export"
RESOURCE_ROUTE = "tools.resource_manager"  # last look at pictures, sounds and so on before Export

# patch: only the files that overlap, placed above the original mods.
# whole: one self-contained mod that replaces the original mods.
MODES = ("patch", "whole")
# What happens to a number that two mods changed differently.
NUMERIC = ("priority", "max", "min", "sum")

# Feature groups in display order; the key of one feature is "<group>" or "<group>:<id>".
FEATURE_GROUPS = ("hero", "monster", "dungeon", "building", "curio", "trinket", "quirk", "effect", "camping",
                  "event", "quest", "localization", "audio", "fx", "colour", "rule", "interface", "other")

MAX_MODS = 32


def feature_group(key):
    return key.partition(":")[0]


def feature_name(key):
    return key.partition(":")[2]
