"""Changes single entries of a *.string_table.xml and leaves every other byte as it was."""
import re
from html import unescape
from xml.sax.saxutils import quoteattr
from dd_viewer.backend.localization.loc2 import table_entries

SUFFIX = ".string_table.xml"
_PART = re.compile(r"<!--.*?-->|(?P<open><language\b[^>]*>)|(?P<close></language\s*>)"
    r"|(?P<entry><entry\b[^>]*?/>|<entry\b[^>]*>(?:<!\[CDATA\[.*?\]\]>|<!--.*?-->|[^<])*</entry\s*>)", re.S)
_ID = re.compile(r"""\bid\s*=\s*(?:"([^"]*)"|'([^']*)')""")


def is_table(path):
    return path.casefold().endswith(SUFFIX)


def _id(tag):
    found = _ID.search(tag[:tag.index(">")])
    return unescape(found[1] if found[1] is not None else found[2]) if found else None


def cdata(text):
    return "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"


def new_table(language, key, texts):
    rows = "".join(f"\t\t<entry id={quoteattr(key)}>{cdata(t)}</entry>\n" for t in texts)
    return f'<?xml version="1.0" encoding="utf-8"?>\n<root>\n\t<language id={quoteattr(language)}>\n{rows}\t</language>\n</root>\n'.encode()


def with_texts(raw, language, key, texts):
    """The table with exactly ``texts`` for ``key`` in ``language``; no texts removes the key.

    Raises ValueError when the file is not a readable table or something else would change.
    """
    before = table_entries(raw)
    text, language = raw.decode("utf-8"), language.casefold()
    out, end, inside, left, last, empty_language = [], 0, None, list(texts), None, None
    for m in _PART.finditer(text):
        if m["open"]:
            closed = m["open"].endswith("/>")
            if (_id(m["open"]) or "").casefold() == language:
                if closed:
                    empty_language = m
                else:
                    inside = True
        elif m["close"]:
            if inside:
                out.append(text[end:m.start()]);end = m.start()
                last = len(out)                  # new entries go before this closing tag
            inside = None
        elif m["entry"] and inside and _id(m["entry"]) == key:
            out.append(text[end:m.start()])
            head = m["entry"][:m["entry"].index(">") + 1]
            if left:
                head = head[:-2].rstrip() + ">" if head.endswith("/>") else head
                out.append(head + cdata(left.pop(0)) + "</entry>")
            elif out[-1].rpartition("\n")[2].strip() == "":
                out[-1] = out[-1].rpartition("\n")[0]   # the removed entry's own line
            end = m.end()
    out.append(text[end:])
    if left:
        eol = "\r\n" if "\r\n" in text else "\n"
        rows = "".join(f"\t\t<entry id={quoteattr(key)}>{cdata(t)}</entry>{eol}" for t in left)
        if last is not None:
            before_tag = out[last - 1]
            keep, newline, indent = before_tag.rpartition("\n")
            out[last - 1] = keep + newline + rows + indent if newline and not indent.strip() else before_tag + eol + rows
        else:
            joined = "".join(out)
            at = joined.rfind("</root")
            if empty_language is not None or at < 0:
                raise ValueError("unsupported table shape")
            out = [joined[:at], f"\t<language id={quoteattr(language)}>{eol}{rows}\t</language>{eol}", joined[at:]]
    done = "".join(out).encode("utf-8")
    wanted = {name: [r for r in rows if name != language or r[0] != key] for name, rows in before.items()}
    after = table_entries(done)
    if [t for k, t in after.get(language, ()) if k == key] != list(texts) \
            or {n: [r for r in rows if n != language or r[0] != key] for n, rows in after.items() if rows} \
            != {**{n: r for n, r in wanted.items() if before[n]}, **({language: []} if texts and not before.get(language) else {})}:
        raise ValueError("another entry would change")
    return done
