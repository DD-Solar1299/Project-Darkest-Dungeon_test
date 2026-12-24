"""Check that the parts of a split test run together hold every test exactly once.

Usage: python scripts/check_test_parts.py FOLDER COUNT   (FOLDER holds one JSON file per part, see tests/conftest.py)
"""
from collections import Counter
import json
from pathlib import Path
import sys


def problems(parts, count):
    if len(parts) != count:
        return [f"expected {count} parts, found {len(parts)}"]
    everything = Counter(parts[0]["all"])
    found = [f"part {n} saw a different set of tests" for n, p in enumerate(parts, 1) if Counter(p["all"]) != everything]
    ran = sum((Counter(p["part"]) for p in parts), Counter())
    found += [f"not run: {name}" for name in sorted((everything - ran).keys())]
    found += [f"run twice: {name}" for name in sorted((ran - everything).keys())]
    return found if everything else ["no tests at all"]


def main(folder, count):
    parts = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(Path(folder).rglob("*.json"))]
    found = problems(parts, int(count))
    print("\n".join(found) or f"All {len(parts[0]['all'])} tests ran once: " + " + ".join(str(len(p["part"])) for p in parts))
    return 1 if found else 0


if __name__ == "__main__":
    raise SystemExit(main(*sys.argv[1:]))
