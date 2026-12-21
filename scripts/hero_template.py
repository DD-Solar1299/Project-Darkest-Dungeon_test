"""Command-line front for the V2 hero template (same commands as the app/API/MCP).

    python scripts/hero_template.py catalog
    python scripts/hero_template.py plan <hero_id> <empty_output_folder> [--title T] [--name N]
        [--base crusader --game "<DD1 install folder>"] [--components a,b] [--borrow-art] [--protect <folder> ...]
    python scripts/hero_template.py check <hero_id> <mod_folder> [--game "<DD1 install folder>"]

--borrow-art copies the base hero's art (renamed) for the author's own local game test.
Such a package contains original game art and must not be shared or committed.
The game folder and mod folders are only read. Output goes to a new empty folder.
"""
import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dd_viewer.backend.services.modding import hero_template as ht  # noqa: E402
from dd_viewer.backend.services.modding import hero_template_io as io  # noqa: E402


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
        comps = [c.key for c in ht.CATALOG] if a.all else (a.components.split(",") if a.components else None)
        plan, result = io.make(a.hero_id, a.output, game=a.game, base_id=a.base, components=comps,
                               mod_title=a.title, display_name=a.name, borrow_art=a.borrow_art,
                               extra_protected=a.protect)
        print(json.dumps(plan.as_dict(), ensure_ascii=False, indent=2))
        if result is None:
            return 1
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    files, hashes = io.read_mod_folder(a.folder, a.game)
    print(json.dumps(ht.check(a.hero_id, files, original_hashes=hashes), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
