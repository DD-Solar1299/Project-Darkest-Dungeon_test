"""File-system side of the hero template, shared by the app screen and the command line.

Everything here only reads the game folder and mod folders. Writing goes through
``hero_template.write`` which refuses protected folders and never overwrites.
"""
import hashlib
from pathlib import Path

from dd_viewer.backend.services.modding import hero_template as ht

TEXT_SUFFIXES = (".darkest", ".json", ".xml")
CAMPING_SRC = "raid/camping/default.camping_skills.json"


def read_base_texts(game, base_id):
    """Original text files of ``base_id`` that exist in the game folder."""
    texts = {}
    for rel in ht.base_hero_paths(base_id):
        p = Path(game) / rel
        if p.is_file():
            texts[rel] = p.read_text(encoding="utf-8-sig")
    return texts


def borrowed_art(game, base_id, hero_id, base_texts):
    """(mapping, reader) for copying the base hero's art for a local test."""
    game = Path(game)
    hero_dir = game / "heroes" / base_id
    rels = [p.relative_to(game).as_posix() for p in hero_dir.rglob("*") if p.is_file()] if hero_dir.is_dir() else []
    own = ht.base_own_camping_ids(base_texts[CAMPING_SRC], base_id) if CAMPING_SRC in base_texts else []
    rels += [ht.CAMP_ICON.format(x) for x in own if (game / ht.CAMP_ICON.format(x)).is_file()]
    return ht.borrow_map(base_id, hero_id, rels, own), (lambda rel: (game / rel).read_bytes())


def protected_roots(game=None, extra=()):
    """Folders a hero package must never be written into: the game folder (with its mods
    folder) and a Steam library that holds it (Workshop content lives there)."""
    roots = [Path(p) for p in extra]
    if game:
        g = Path(game).resolve()
        roots.append(g)
        parts = [x.lower() for x in g.parts]
        if "steamapps" in parts:
            roots.append(Path(*g.parts[:parts.index("steamapps") + 1]))
    return roots


def read_mod_folder(folder, game=None):
    """(files, original_hashes) for ``check``: text files decoded, others as None; files that
    exist at the same path in the game are kept as bytes for the identical-copy test."""
    root = Path(folder)
    files = {}
    for p in root.rglob("*"):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            files[rel] = p.read_text(encoding="utf-8-sig", errors="replace") if p.suffix.lower() in TEXT_SUFFIXES else None
    hashes = None
    if game:
        hashes = {}
        for rel in files:
            p = Path(game) / rel
            if p.is_file():
                hashes[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
        for rel in hashes:  # compare bytes, not decoded text
            files[rel] = (root / rel).read_bytes()
    return files, hashes


def make(hero_id, output, *, game=None, base_id=None, components=None, mod_title=None, display_name=None,
         borrow_art=False, extra_protected=()):
    """Plan and write in one step (the approved_write command). Returns (plan, write result or None)."""
    base_texts = read_base_texts(game, base_id) if game and base_id else None
    plan = ht.plan(hero_id, mod_title=mod_title, display_name=display_name, components=components,
                   base_id=base_id, base_texts=base_texts)
    if not plan.ok:
        return plan, None
    borrowed, reader = (), None
    if borrow_art and game and base_id:
        borrowed, reader = borrowed_art(game, base_id, hero_id, base_texts or {})
    result = ht.write(plan, output, protected_roots=protected_roots(game, extra_protected), borrowed=borrowed,
                      read_base=reader, base_id=base_id)
    return plan, result


class HeroTemplateService:
    """The hero template commands with JSON-able arguments (paths as text).

    One implementation for the app screen, the command line and API/MCP. ``write`` is the
    approved_write step: callers run it only after the user approves in the app.
    """

    def __init__(self, extra_protected=()):
        self.extra_protected = tuple(extra_protected)

    def catalog(self):
        return ht.catalog()

    def check_id(self, hero_id):
        return [f.as_dict() for f in ht.check_hero_id(hero_id)]

    def plan(self, hero_id, game=None, base=None, components=None, mod_title=None, display_name=None,
             with_content=False):
        texts = read_base_texts(game, base) if game and base else None
        return ht.plan(hero_id, mod_title=mod_title, display_name=display_name, components=components,
                       base_id=base, base_texts=texts).as_dict(with_content)

    def check(self, hero_id, folder, game=None):
        files, hashes = read_mod_folder(folder, game)
        return ht.check(hero_id, files, original_hashes=hashes)

    def write(self, hero_id, output, game=None, base=None, components=None, mod_title=None, display_name=None,
              borrow_art=False):
        try:
            plan, result = make(hero_id, output, game=game, base_id=base, components=components,
                                mod_title=mod_title, display_name=display_name, borrow_art=borrow_art,
                                extra_protected=self.extra_protected)
        except ht.WriteRefused as error:
            return {"plan": None, "result": None, "refused": error.reason, "detail": str(error)}
        return {"plan": plan.as_dict(), "result": result, "refused": None if result else "plan_has_errors"}


def _command(name):
    return lambda service, **kw: getattr(service, name)(**kw)


# Command names for the shared address/command layer. Read commands may be exposed to
# API/MCP directly; ``write`` needs explicit user approval in the app.
COMMANDS = {
    "mod.hero_template.catalog": {"handler": _command("catalog"), "access": "read"},
    "mod.hero_template.check_id": {"handler": _command("check_id"), "access": "read"},
    "mod.hero_template.plan": {"handler": _command("plan"), "access": "read"},
    "mod.hero_template.check": {"handler": _command("check"), "access": "read"},
    "mod.hero_template.write": {"handler": _command("write"), "access": "approved_write"},
}
ADDRESS = ht.ADDRESS
