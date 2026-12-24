"""Messages of the mod making services. The wording is in modules/messages.json."""
from dd_viewer.modules import strings
from dd_viewer.shared.models.messages import Message, spoken

PREFIX = "alpha.messages."


def say(key, /, **fields):
    key = PREFIX + key
    fields = {name: tuple(value) if isinstance(value, (list, tuple)) else str(value) for name, value in fields.items()}
    korean = {name: ", ".join(value) if isinstance(value, tuple) else value for name, value in fields.items()}
    return Message(strings("ko")[key].format(**korean), key, fields)


def in_english(message):
    """For files that say everything in Korean and in English."""
    return spoken(message, lambda key: strings("en").get(key, key))
