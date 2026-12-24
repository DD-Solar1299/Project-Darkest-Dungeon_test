"""Skill lines of ``*.art.darkest`` files, and page names of an atlas. Only the named part is rewritten."""
import re
from dd_viewer.backend.resources.metadata import atlas_pages
from dd_viewer.shared.models.game_animations import FX_FIELDS, FX_NAME

MAX_ART = 1024 * 1024
_TOKEN = re.compile(r'//[^\r\n]*|"[^"\r\n]*"|(?:(?!//)[^\s"])+')
_FIELD = re.compile(r"\.[A-Za-z_]\w*")
_EQUIPMENT = re.compile(r'^[ \t]*(weapon|armour):[ \t]*\.name[ \t]+"?\w+?_(\d{1,3})"?[ \t]+\.icon[ \t]+"?([\w.-]+)"?', re.M)
_HEAD = re.compile(r"[A-Za-z_]\w*:")
_SKILL = ("combat_skill:", "riposte_skill:", "skill:")       # heroes, heroes that strike back, monsters


def _skills(raw):
    """[{field: (start of the field, start of its values, end, text)}] of every skill line, in bytes."""
    if len(raw) > MAX_ART or b"\0" in raw:
        raise ValueError("not an art file")
    text, out, current, name = raw.decode("latin-1"), [], None, None
    for m in _TOKEN.finditer(text, 3 if raw.startswith(b"\xef\xbb\xbf") else 0):
        token = m.group()
        if token.startswith("//"):
            continue
        if _HEAD.fullmatch(token):
            current, name = ({} if token in _SKILL else None), None
            if current is not None:
                out.append(current)
        elif current is None:
            continue
        elif _FIELD.fullmatch(token):
            name = token[1:]
            if name in current:
                name = None                 # a repeated field: the first one is kept
            else:
                current[name] = (m.start(), m.end(), m.end(), "")
        elif name is not None:
            start, first, _, old = current[name]
            value = token.strip('"')
            current[name] = (start, m.start() if not old else first, m.end(), (old + " " + value).strip())
    return out


def skill_effects(raw):
    """[(skill id, animation, ((effect field, name), ...))]."""
    return tuple((s["id"][3], s["anim"][3] if "anim" in s else "", tuple((f, s[f][3]) for f in FX_FIELDS if f in s and s[f][3]))
        for s in _skills(raw) if "id" in s and s["id"][3])


def skill_icons(raw):
    """{skill id: icon name}; the picture is ``<hero>.ability.<icon name>.png``."""
    return {s["id"][3]: s["icon"][3] for s in reversed(_skills(raw)) if "id" in s and "icon" in s and s["id"][3] and s["icon"][3]}


def equipment_icons(raw):
    """{"weapon" or "armour": {step: picture file}} from the lines ``weapon: .name "x_weapon_0" .icon "eqp_weapon_0.png"``."""
    if len(raw) > MAX_ART or b"\0" in raw:
        raise ValueError("not an art file")
    out = {"weapon": {}, "armour": {}}
    for part, step, icon in _EQUIPMENT.findall(raw.decode("latin-1")):
        out[part].setdefault(int(step), icon)
    return out


def write_effect(raw, skill, field, name):
    """The skill shows effect ``name`` in this field; an empty name takes the field out. Every line of the skill changes."""
    if field not in FX_FIELDS or (name and not FX_NAME.fullmatch(name)):
        raise ValueError("effect name required")
    spots = []
    for s in _skills(raw):
        if "id" not in s or s["id"][3] != skill:
            continue
        _, first, end, _ = s["id"]
        quote = b'"' if raw[first:first + 1] == b'"' else b""
        value = quote + name.encode("ascii") + quote
        if field in s:
            start, first, stop, old = s[field]
            if name:
                spots.append((first, stop, value) if old else (stop, stop, b" " + value))
            else:
                while start and raw[start - 1:start] in (b" ", b"\t"):
                    start -= 1
                spots.append((start, stop, b""))
        elif name:
            spots.append((end, end, b" ." + field.encode() + b" " + value))
    if not spots:
        raise ValueError("skill missing")
    for start, stop, new in sorted(spots, reverse=True):
        raw = raw[:start] + new + raw[stop:]
    return raw


def rename_pages(raw, names):
    """The atlas with its pages called ``names``, in order."""
    pages = atlas_pages(raw)
    if len(pages) != len(names):
        raise ValueError("one name for each page")
    lines, left, fresh = raw.decode("utf-8-sig").splitlines(keepends=True), list(zip(pages, names)), True
    for i, line in enumerate(lines):
        if fresh and left and line.strip() == left[0][0].name:
            lines[i] = line.replace(left[0][0].name, left.pop(0)[1], 1)
        fresh = not line.strip()
    if left:
        raise ValueError("page line missing")
    out = "".join(lines).encode("utf-8")
    if [p.name for p in atlas_pages(out)] != list(names):
        raise ValueError("pages changed")
    return out


def holds_name(skel, name):
    """True when the skeleton has this text, written as Spine writes texts (length + 1, then the letters)."""
    text = name.encode("utf-8")
    return 0 < len(text) < 127 and bytes((len(text) + 1,)) + text in skel
