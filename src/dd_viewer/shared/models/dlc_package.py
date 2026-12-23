"""Tools > Mod Builder > Make DLC (data.dlc_export): names shared by the screen and the service."""
import re
import unicodedata

ROUTE = "data.dlc_export"
# The only number seen on an unofficial DLC that players use (000000_seidoreiseijyo_kr).
DEFAULT_NUMBER = "000000"
OFFICIAL_NUMBERS = frozenset(("445700", "580100", "702540", "735730", "1117860", "4964110"))
OFFICIAL_NAMES = frozenset(("musketeer", "crimson_court", "districts", "flagellant", "shieldbreaker",
                            "color_of_madness", "arena_mp", "fires_edge", "duelist", "runaway"))
NAME = re.compile(r"[a-z][a-z0-9_]{1,39}")
NUMBER = re.compile(r"[0-9]{1,10}")


def suggest_name(title):
    """A folder name made from the ASCII letters of ``title``; 'my_dlc' when there are none."""
    text = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
    text = re.sub(r"[^a-z0-9]+", "_", text).strip("_")[:40].rstrip("_")
    return text if NAME.fullmatch(text) else "my_dlc"
