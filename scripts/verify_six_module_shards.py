"""Verification-only file sharding: retain full collection and audit all node IDs."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

BASE = "84fa4c2f79d7eca8b61662da4291a2009e83dd3d"
GROUPS = {
    "backup": {"tests/integration/test_i08_durable_backup.py"},
    "export": {"tests/integration/test_export_staging.py", "tests/integration/test_i09_native_coordination.py"},
    "workspace": {"tests/unit/test_workspace_durable_staging.py", "tests/unit/test_workspace_disk_retention.py",
                  "tests/unit/test_workspace_disk_restart.py", "tests/integration/test_i08_durable_coordination.py"},
}
EXPECTED = {"backup": (20, 0), "export": (63, 0), "workspace": (80, 0), "remaining": (788, 12)}
CROSS = ("tests/integration/test_i05_i11_registry_lease.py", "tests/integration/test_persistence_candidate_isolation.py")
def owner(node):
    path = node.split("::", 1)[0].replace("\\", "/")
    return next((g for g, paths in GROUPS.items() if path in paths), "remaining")

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def run(group):
    import pytest
    require(group in EXPECTED, "unknown group")
    class Audit:
        full = []
        selected = []
        reports = {}
        def pytest_collection_modifyitems(self, config, items):
            self.full = [i.nodeid for i in items]
            require(len(self.full) == len(set(self.full)) == 951, "collection mismatch")
            chosen = [i for i in items if owner(i.nodeid) == group]
            excluded = [i for i in items if owner(i.nodeid) != group]
            self.selected = [i.nodeid for i in chosen]
            require(len(chosen) == EXPECTED[group][0], "shard count mismatch")
            config.hook.pytest_deselected(items=excluded)
            items[:] = chosen
        def pytest_runtest_logreport(self, report):
            phases = self.reports.setdefault(report.nodeid, {})
            require(report.when not in phases, "duplicate report")
            phases[report.when] = report.outcome
    plugin = Audit()
    before = time.perf_counter()
    rc = int(pytest.main(["-vv", "-ra", "--durations=30", "--junitxml=shard.xml"], plugins=[plugin]))
    elapsed = time.perf_counter() - before
    data = {"group": group, "head": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
            "base": BASE, "full": sorted(plugin.full), "selected": sorted(plugin.selected),
            "reports": plugin.reports, "elapsed": elapsed, "exit": rc}
    Path("shard.json").write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return rc

def audit(root):
    full = None
    seen = set()
    outcomes = {}
    elapsed = {}
    for g, (expected_count, expected_skip) in EXPECTED.items():
        p = Path(root) / ("shard-" + g)
        d = json.loads((p / "shard.json").read_text(encoding="utf-8"))
        require(d["group"] == g and d["base"] == BASE and d["exit"] == 0, "failed or wrong shard")
        require(d["head"] == subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(), "head mismatch")
        require(len(d["full"]) == len(set(d["full"])) == 951, "invalid collection")
        if full is None:
            full = set(d["full"])
        require(full == set(d["full"]), "shard collections differ")
        chosen = set(d["selected"])
        require(len(chosen) == len(d["selected"]) == expected_count, "wrong selected count")
        require(chosen == {n for n in full if owner(n) == g}, "partition mismatch")
        require(not (seen & chosen) and chosen == set(d["reports"]), "duplicate or missing executed ID")
        seen |= chosen
        skip = 0
        for n, phases in d["reports"].items():
            require("failed" not in phases.values(), "failed test " + n)
            require(phases.get("teardown") == "passed", "teardown missing or failed " + n)
            if "skipped" in phases.values():
                skip += 1
                outcomes[n] = "SKIP"
            else:
                require(all(phases.get(k) == "passed" for k in ("setup", "call", "teardown")), "incomplete test " + n)
                outcomes[n] = "PASS"
        require(skip == expected_skip, "unexpected skips")
        xml = ET.parse(p / "shard.xml").getroot()
        suites = [xml] if xml.tag == "testsuite" else list(xml.findall("testsuite"))
        require(sum(int(s.get("tests", 0)) for s in suites) == expected_count, "JUnit count mismatch")
        require(sum(int(s.get("skipped", 0)) for s in suites) == skip, "JUnit skip mismatch")
        require(sum(int(s.get("failures", 0)) + int(s.get("errors", 0)) for s in suites) == 0, "JUnit failure")
        elapsed[g] = d["elapsed"]
    require(seen == full and len(seen) == 951, "incomplete union")
    cross = [n for n in full if n.split("::",1)[0] in CROSS]
    require(len(cross) == 6 and all(outcomes[n] == "PASS" for n in cross), "cross-owner regression")
    print(json.dumps({"tests": len(seen), "passed": sum(x == "PASS" for x in outcomes.values()),
          "skipped": sum(x == "SKIP" for x in outcomes.values()), "cross_pass": len(cross),
          "collection_sha256": hashlib.sha256("\n".join(sorted(full)).encode()).hexdigest(),
          "pytest_wall_seconds": elapsed, "critical_shard_seconds": max(elapsed.values()),
          "sum_shard_seconds": sum(elapsed.values())}, indent=2))
    return 0

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("run GROUP | audit ARTIFACT_DIR")
    raise SystemExit(run(sys.argv[2]) if sys.argv[1] == "run" else audit(sys.argv[2]) if sys.argv[1] == "audit" else 2)
