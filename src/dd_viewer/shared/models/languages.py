"""Which program language and which game language belong together, and which to start with.

The game names its languages with words ("schinese"), the program with tags ("zh-CN").
"""

# The languages of the game's own string tables, with their own names.
GAME_LANGUAGES = (("english", "English"), ("koreana", "한국어"), ("japanese", "日本語"), ("schinese", "简体中文"),
                  ("french", "Français"), ("german", "Deutsch"), ("spanish", "Español"), ("italian", "Italiano"),
                  ("russian", "Русский"), ("polish", "Polski"), ("czech", "Čeština"), ("brazilian", "Português (Brasil)"))
GAME_LANGUAGE_VALUES = tuple(value for value, _ in GAME_LANGUAGES)

GAME_TO_UI = {"english": "en", "koreana": "ko", "japanese": "ja", "schinese": "zh-CN", "french": "fr", "german": "de",
              "spanish": "es-ES", "italian": "it", "russian": "ru", "polish": "pl", "czech": "cs", "brazilian": "pt-BR"}
_UI_TO_GAME = {ui: game for game, ui in GAME_TO_UI.items()}
_BY_PREFIX = {"ko": "koreana", "ja": "ja", "fr": "fr", "de": "de", "es": "es-ES", "it": "it", "ru": "ru", "pl": "pl",
              "cs": "cs", "pt": "pt-BR", "en": "english"}
_TRADITIONAL = ("hant", "tw", "hk", "mo")


def system_ui_language(tags):
    """The program language for the system's preferred languages ("de-AT", "zh-Hant-HK"), best first."""
    for tag in tags:
        parts = tag.replace("_", "-").casefold().split("-")
        if parts[0] == "zh":
            return "zh-TW" if any(p in _TRADITIONAL for p in parts[1:]) else "zh-CN"
        if parts[0] in _BY_PREFIX:
            return _BY_PREFIX[parts[0]]
    return "english"


def game_language_for(ui_language):
    """The game language to read with. The game has no Traditional Chinese, so Simplified stands in."""
    if ui_language in GAME_LANGUAGE_VALUES:
        return ui_language
    if ui_language == "zh-TW":
        return "schinese"
    return _UI_TO_GAME.get(ui_language, "koreana" if ui_language == "ko-x-project" else "english")


def translation_target(ui_language):
    """The language a translator with this program language most likely translates into."""
    game = game_language_for(ui_language)
    return "koreana" if game == "english" else game
