"""Compiled localization (.loc2) from the command line.

    python scripts/loc2_tool.py build <name.string_table.xml> <existing output folder>
    python scripts/loc2_tool.py verify <folder> [<folder> ...]

verify only reads. It rebuilds every .loc2 from the string tables in the same folder and reports
whether the bytes are identical, or how many ids match. Output has counts and file names, no text.
"""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from dd_viewer.backend.localization.loc2 import (  # noqa: E402
    Loc2Error, build_loc2, compile_string_table, encode_text, key_hash, read_loc2, table_entries, text_flags)


def compare(raw, language, tables):
    """Best result over each single table, then all tables merged in name order."""
    options = [(name, t[language]) for name, t in tables if t.get(language)]
    if len(options) > 1:
        options.append(("(all tables)", [row for _, rows in options for row in rows]))
    stored, best = read_loc2(raw), {"result": "NO_TABLE", "ids": len(read_loc2(raw))}
    for name, rows in options:
        try:
            if build_loc2(rows) == raw:
                return {"result": "IDENTICAL", "table": name, "ids": len(stored)}
        except Loc2Error as exc:
            best.setdefault("errors", []).append(f"{name}: {exc.code}")
            continue
        texts = {}
        for key, text in rows:
            texts.setdefault(key_hash(key), []).append(text)
        same = [k for k in texts if k in stored and [encode_text(t) for t in texts[k]] == [s.raw for s in stored[k]]]
        if len(same) > best.get("same_text", 0):
            flags = Counter((s.flags, text_flags(t), "CR" if "\r" in t else "LF" if "\n" in t else "-", "%" in t)
                            for k in same for t, s in zip(texts[k], stored[k]) if s.flags != text_flags(t))
            best = {**best, "result": "DIFFERENT", "table": name, "table_ids": len(texts),
                    "shared_ids": len(texts.keys() & stored.keys()), "same_text": len(same),
                    "flag_differences(stored,ours,newline,percent)": {str(k): n for k, n in flags.items()}}
    return best


def verify(folder):
    tables, failed = [], {}
    for path in sorted(folder.glob("*.string_table.xml")):
        try:
            tables.append((path.name, table_entries(path.read_bytes())))
        except Loc2Error as exc:
            failed[path.name] = str(exc)
    languages = sorted({x for _, t in tables for x in t}, key=len, reverse=True)
    out = {}
    for path in sorted(folder.glob("*.loc2")):
        language = next((x for x in languages if path.stem.casefold() == x or path.stem.casefold().endswith("_" + x)), "")
        try:
            out[path.name] = compare(path.read_bytes(), language, tables)
        except Loc2Error as exc:
            out[path.name] = {"result": "UNREADABLE", "error": str(exc)}
    return {"folder": folder.name, "summary": Counter(r["result"] for r in out.values()),
            "unreadable_tables": failed, "files": out}


def main(argv=None):
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    build = sub.add_parser("build")
    build.add_argument("table", type=Path)
    build.add_argument("output", type=Path)
    sub.add_parser("verify").add_argument("folders", type=Path, nargs="+")
    a = ap.parse_args(argv)
    if a.cmd == "verify":
        print(json.dumps([verify(f) for f in a.folders], ensure_ascii=False, indent=1))
        return 0
    for name, raw in compile_string_table(a.table.name, a.table.read_bytes()):
        with open(a.output / name, "xb") as handle:       # never overwrite
            handle.write(raw)
        print(a.output / name)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
