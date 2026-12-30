"""How screens name the source of a record: "로컬 모드 · <mod folder>" instead of the internal code "local_mod"."""
from pathlib import PureWindowsPath

SOURCE_KEYS = {"base_game": "label.base_game", "local_mod": "label.local_mods", "steam_mod": "label.steam_workshop_mods",
               "user_custom": "label.user_custom_mods"}


def source_text(shell, label, source_id=None):
    """``label`` starts with the source type code; any other text is returned as it is.

    With ``source_id`` the folder name of a registered mod is added when the label has no name of its own.
    """
    code, dot, rest = label.partition(" · ")
    if code not in SOURCE_KEYS:
        return label
    if not rest and source_id is not None and code != "base_game":
        for row in getattr(getattr(shell, "read_panel", None), "rows", None) or ():
            if str(row.ref.source_id) == str(source_id):
                rest = PureWindowsPath(row.path).name       # splits both "\\" and "/"
    return " · ".join(x for x in (shell.ui(SOURCE_KEYS[code]), rest) if x)


def source_name(shell, label, source_id=None):
    """The short form for a list column: the mod's own name alone, else what kind of source it is."""
    text = source_text(shell, label, source_id)
    return text.partition(" · ")[2] or text
