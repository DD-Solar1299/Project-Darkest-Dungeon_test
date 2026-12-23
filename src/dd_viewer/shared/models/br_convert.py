"""Tools > Black Reliquary conversion (tools.br_convert): names shared by the screen, API and service."""
ROUTE = "tools.br_convert"
# Kinds of reference the converter repairs; the first five are the ones rule L09 reports.
KINDS = ("monster", "curio", "curio_type", "quirk", "trinket", "disease")
REMOVE = ""                                        # a choice that means "take the reference out"
# Darkest Dungeon 1 ID -> the closest thing in Black Reliquary. Used in the 2026-12-23 game test.
REPLACEMENTS = {
    "curio_type skull_altar": "crude_altar",
    "quirk kleptomaniac": "thieving_habits",
    "quirk claustrophobia": "caverns_phobe",
}
