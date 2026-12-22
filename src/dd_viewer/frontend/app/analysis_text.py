"""UI text of the Analysis & Research screens (own file; Korean and English, others use English)."""
from functools import lru_cache
from importlib.resources import files
import json

PREFIX="alpha.analysis."


@lru_cache(maxsize=1)
def catalogs():
    return json.loads(files("dd_viewer.frontend").joinpath("Languages","Alpha","analysis.json").read_text(encoding="utf-8"))["languages"]


def analysis_text(language,key):
    """``key`` without the prefix. An unknown key is returned as is (e.g. a new entity type)."""
    data=catalogs()["ko" if language in ("ko","koreana","ko-x-project") else "en"]
    return data.get(PREFIX+key,key)
