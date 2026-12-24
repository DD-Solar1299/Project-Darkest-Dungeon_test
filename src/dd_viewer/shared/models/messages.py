"""A sentence a service has for the user, kept so that the screen can show it in the program language."""


class Message(str):
    """Reads as Korean text wherever a str is expected; ``key`` and ``fields`` let the screen say it in another language."""

    def __new__(cls, text="", key="", fields=None):
        message = super().__new__(cls, text)
        message.key, message.fields = key, tuple(dict(fields or {}).items())
        return message

    def __str__(self):
        return self                     # so that str(error) of an exception still knows its key


def spoken(message, words):
    """The message with the wording of ``words(key)``; any other text as it is."""
    if isinstance(message, (list, tuple)):
        return ", ".join(spoken(m, words) for m in message)
    if not isinstance(message, Message):
        return str(message)
    return words(message.key).format(**{name: spoken(value, words) for name, value in message.fields})
