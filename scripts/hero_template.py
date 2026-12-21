"""Command-line front for the V2 hero template (same commands as the app/API/MCP).

    python scripts/hero_template.py catalog
    python scripts/hero_template.py plan <hero_id> <empty_output_folder> [--title T] [--name N]
        [--base crusader --game "<DD1 install folder>"] [--borrow-art] [--protect <folder> ...]
    python scripts/hero_template.py check <hero_id> <mod_folder> [--game "<DD1 install folder>"]

--borrow-art copies the base hero's art (renamed) for the author's own local game test.
Such a package contains original game art and must not be shared or committed.
The game folder and mod folders are only read. Output goes to a new empty folder.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dd_viewer.backend.services.modding import hero_template as ht  # noqa: E402

TEXT = (".darkest", ".json", ".xml")


def _read_base(game, base_id):
    texts = {}
    for rel in ht.base_hero_paths(base_id):
        p = Path(game) / rel
        if p.is_file():
            texts[rel] = p.read_text(encoding="utf-8-sig")
    return texts


def _original_hashes(game, rels):
    out = {}
    for rel in rels:
        p = Path(game) / rel
        if p.is_file():
            out[rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("catalog")
    pp = sub.add_parser("plan")
    pp.add_argument("hero_id")
    pp.add_argument("output")
    pp.add_argument("--title")
    pp.add_argument("--name")
    pp.add_argument("--base")
    pp.add_argument("--game")
    pp.add_argument("--all", action="store_true", help="include every optional component")
    pp.add_argument("--components", help="comma-separated component keys (default: required + text)")
    pp.add_argument("--borrow-art", action="store_true", help="copy base hero art for a local test only")
    pp.add_argument("--protect", action="append", default=[])
    cp = sub.add_parser("check")
    cp.add_argument("hero_id")
    cp.add_argument("folder")
    cp.add_argument("--game")
    a = ap.parse_args(argv)
    if a.cmd == "catalog":
        print(json.dumps(ht.catalog(), ensure_ascii=False, indent=2))
        return 0
    if a.cmd == "plan":
        base_texts = _read_base(a.game, a.base) if a.base and a.game else None
        comps = [c.key for c in ht.CATALOG] if a.all else (a.components.split(",") if a.components else None)
        plan = ht.plan(a.hero_id, mod_title=a.title, display_name=a.name, components=comps,
                       base_id=a.base, base_texts=base_texts)
        print(json.dumps(plan.as_dict(), ensure_ascii=False, indent=2))
        if not plan.ok:
            return 1
        protect = list(a.protect) + ([a.game] if a.game else [])
        borrowed, read_base = (), None
        if a.borrow_art and a.base and a.game:
            game = Path(a.game)
            hero_dir = game / "heroes" / a.base
            rels = [p.relative_to(game).as_posix() for p in hero_dir.rglob("*") if p.is_file()]
            camp_src = "raid/camping/default.camping_skills.json"
            own = ht.base_own_camping_ids(base_texts[camp_src], a.base) if camp_src in (base_texts or {}) else []
            rels += [ht.CAMP_ICON.format(x) for x in own if (game / ht.CAMP_ICON.format(x)).is_file()]
            borrowed = ht.borrow_map(a.base, a.hero_id, rels, own)
            read_base = lambda rel: (game / rel).read_bytes()
        result = ht.write(plan, a.output, protected_roots=protect, borrowed=borrowed, read_base=read_base,
                          base_id=a.base)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    root = Path(a.folder)
    files = {}
    for p in root.rglob("*"):
        if p.is_file():
            rel = p.relative_to(root).as_posix()
            files[rel] = p.read_text(encoding="utf-8-sig", errors="replace") if p.suffix.lower() in TEXT else None
    hashes = _original_hashes(a.game, files) if a.game else None
    if hashes:
        for rel in hashes:  # compare bytes, not decoded text
            files[rel] = (root / rel).read_bytes()
    print(json.dumps(ht.check(a.hero_id, files, original_hashes=hashes), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
