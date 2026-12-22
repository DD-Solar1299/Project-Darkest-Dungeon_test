"""Performance measurement results (SDD-V3-PERF-001). Observed numbers only: no pass or fail, no target."""
from dataclasses import dataclass
from enum import Enum

ROUTE = "analysis.performance"
SCOPE_SOURCES = "analysis_performance.sources"
SCOPE_RUN = "analysis_performance.run"
MEASURE_REVISION = 1            # raise when what a measure means changes; older results then stay separate
MAX_REPEATS = 5


class Part(str, Enum):
    """What a run measures; the user picks any of them."""
    INDEX = "index"             # scan, parse, full and unchanged index
    SEARCH = "search"
    CACHE = "cache"


class Group(str, Enum):
    TOTAL = "total"
    SCAN = "scan"
    PARSE = "parse"
    INDEX = "index"
    SEARCH = "search"
    CACHE = "cache"
    MEMORY = "memory"
    RESOURCE = "resource"
    STORAGE = "storage"


class Unit(str, Enum):
    SECONDS = "seconds"
    BYTES = "bytes"
    COUNT = "count"
    RATIO = "ratio"


class MeasureState(str, Enum):
    MEASURED = "measured"
    FAILED = "failed"           # the work ran and did not finish; its time is not a result
    UNSUPPORTED = "unsupported" # this computer gives no such number; never shown as zero
    NO_DATA = "no_data"


@dataclass(frozen=True, slots=True)
class Measure:
    group: Group
    name: str                   # what was measured
    subject: str                # source id, file kind or "" for the whole run
    label: str                  # words for the subject when it is a source
    unit: Unit
    values: tuple = ()          # one number per repeat
    counts: tuple = ()          # (("files", 3), ("bytes", 120), ("failed", 0), ...)
    state: MeasureState = MeasureState.MEASURED

    @property
    def key(self):
        return "/".join((self.group.value, self.name, self.subject))

    @property
    def middle(self):
        """Median, so one interrupted repeat does not decide the number."""
        held = sorted(self.values)
        if not held:
            return None
        half = len(held) // 2
        return held[half] if len(held) % 2 else (held[half - 1] + held[half]) / 2


@dataclass(frozen=True, slots=True)
class Check:
    """Did the fast way give the same answer? ``matched`` None: could not be compared."""
    name: str
    matched: bool | None
    detail: str = ""


@dataclass(frozen=True, slots=True)
class SourceLine:
    source_id: str
    label: str
    files: int
    size: int
    ready: bool                 # a current index of this source is loaded


@dataclass(frozen=True, slots=True)
class PerformanceSources:
    sources: tuple


@dataclass(frozen=True, slots=True)
class PerformanceReport:
    environment: tuple          # (("os", "..."), ...); an unknown value is ""
    conditions: tuple           # what must be equal before two results are comparable
    data: tuple                 # ((source id, label, files, bytes, digest), ...)
    measures: tuple
    checks: tuple
    repeats: int


@dataclass(frozen=True, slots=True)
class Difference:
    key: str
    before: float | None
    after: float | None
    overlap: bool               # the two ranges touch, so the difference may be measuring noise

    @property
    def ratio(self):
        return None if not self.before or self.after is None else self.after / self.before - 1


def compare(old, new):
    """Differences of two saved bodies, or the names of the conditions that differ."""
    blocked = tuple(sorted(k for k in old["conditions"].keys() | new["conditions"].keys()
        if old["conditions"].get(k) != new["conditions"].get(k) or old["conditions"].get(k) == ""))
    if blocked:
        return blocked, ()
    middle = lambda v: Measure(Group.TOTAL, "", "", "", Unit.COUNT, tuple(v)).middle
    out = []
    for key in sorted(old["measures"].keys() | new["measures"].keys()):
        a, b = old["measures"].get(key) or [], new["measures"].get(key) or []
        out.append(Difference(key, middle(a), middle(b), bool(a and b) and min(a) <= max(b) and min(b) <= max(a)))
    return (), tuple(out)
