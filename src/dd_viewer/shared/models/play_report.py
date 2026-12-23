"""Play analysis and challenge checks over save folders the user picks (SDD-V3-PH-001, SDD-V2-CL-04).

Only what a save file states is counted. A value that is not there stays None and is shown as unknown.
"""
from dataclasses import dataclass

MAX_SAVES = 6
MAX_SETS = 100
MAX_CLASSES = 100
# rule id -> (value, what it looks at). "now": the state in the file; "log": every expedition the save's log still holds.
RULES = {
    "weeks": ("count", "now"), "roster": ("count", "now"), "same_class": ("count", "now"),
    "only_classes": ("classes", "now"), "no_classes": ("classes", "now"),
    "deaths": ("count", "log"), "failures": ("count", "log"),
    "successes": ("goal", "log"),
}
VERDICTS = ("met", "broken", "unknown", "not_applicable", "reached", "going")


@dataclass(frozen=True, slots=True)
class SaveMission:
    dungeon: str | None             # id, or #number when the save only holds an unknown name number
    difficulty: int | None
    length: int | None
    success: bool | None
    heroes: tuple = ()              # ((name, died), ...)


@dataclass(frozen=True, slots=True)
class SaveState:
    label: str
    estate: str | None
    game_mode: str | None
    weeks: int | None
    heroes: tuple | None            # ResumeHero
    resources: tuple | None         # ((id, amount), ...)
    missions: tuple | None          # SaveMission, oldest first
    mods: tuple | None              # names in the save's own order; () = none recorded
    files: tuple = ()               # SaveFileInfo

    @property
    def living(self):
        """None also when some hero's state is not one we know: that hero may be dead."""
        if self.heroes is None or any(h.status is None for h in self.heroes):
            return None
        return tuple(h for h in self.heroes if h.status != "dead")

    @property
    def deaths(self):
        """The larger of the dead heroes still in the roster and the deaths written in the log."""
        counts = []
        if self.heroes is not None:
            if self.living is None:
                return None
            counts.append(sum(h.status == "dead" for h in self.heroes))
        if self.missions is not None:
            counts.append(sum(died for m in self.missions for _, died in m.heroes))
        return max(counts, default=None)

    def outcomes(self, success):
        return None if self.missions is None else sum(m.success is success for m in self.missions)


def hero_class(hero):
    return hero.hero_class or (f"#{hero.class_hash}" if hero.class_hash is not None else None)


@dataclass(frozen=True, slots=True)
class ChallengeRule:
    rule_id: str
    value: object                   # int, or a tuple of hero class ids

    def __post_init__(self):
        kind = RULES[self.rule_id][0] if self.rule_id in RULES else None
        if kind == "classes":
            if type(self.value) is not tuple or not 0 < len(self.value) <= MAX_CLASSES \
                    or any(not isinstance(v, str) or not v.strip() or len(v) > 128 for v in self.value):
                raise ValueError("class list required")
        elif kind is None or type(self.value) is not int or not 0 <= self.value <= 99999:
            raise ValueError("known rule and bounded number required")


def judge(save, rule):
    """(verdict, found): ``found`` is a number, class names, or None when the save does not say."""
    if RULES[rule.rule_id][0] == "goal":
        found = save.outcomes(True)
        return ("unknown" if found is None else "reached" if found >= rule.value else "going"), found
    if rule.rule_id in ("same_class", "only_classes", "no_classes"):
        living = save.living
        if living is None:
            return "unknown", None
        if not living:
            return "not_applicable", None
        classes = [hero_class(h) for h in living]
        if rule.rule_id == "same_class":
            counts = {c: classes.count(c) for c in classes if c is not None}
            broken = [f"{c} {n}" for c, n in sorted(counts.items()) if n > rule.value]
        else:
            named = {v.casefold() for v in rule.value}
            broken = sorted({c for c in classes if c is not None and not c.startswith("#")
                and (c.casefold() in named) is (rule.rule_id == "no_classes")})
        if broken:
            return "broken", ", ".join(broken)
        unsure = None in classes or (rule.rule_id != "same_class" and any(c.startswith("#") for c in classes))
        return ("unknown" if unsure else "met"), max(counts.values(), default=None) if rule.rule_id == "same_class" else None
    found = {"weeks": lambda: save.weeks, "roster": lambda: None if save.living is None else len(save.living),
        "deaths": lambda: save.deaths, "failures": lambda: save.outcomes(False)}[rule.rule_id]()
    if found is None:
        return "unknown", None
    if found > rule.value:
        return "broken", found
    # Nothing broken so far proves little when the log holds no expedition at all.
    return ("unknown" if RULES[rule.rule_id][1] == "log" and not save.missions else "met"), found
