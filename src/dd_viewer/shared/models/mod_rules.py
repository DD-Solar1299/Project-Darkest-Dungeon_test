"""Mod manager rule table (REQ-MOD-001 MOD-004/005, SDD-V2-MM-001). Pure data.

Source: unified rule table of 2026-12-21 (docs/architecture/MOD-MANAGER-20261222.md) corrected
with the game log of 2026-12-22: E03 is only a guess (static matches were not in the log).
``severity``: 0 info, 1 caution, 2 warning, 3 serious. ``evidence``: CONFIRMED (observed in the
game, its log or its engine strings) or ASSUMED (circumstantial). ``method``: STATIC reads the
mod folders, LOG needs a game log, PENDING is known but not checked by this version.
"""
from dataclasses import dataclass

GROUPS = ("INSTALL", "CONFLICT", "TECHNIQUE", "REFERENCE", "EFFECT", "PATCH")
METHODS = ("STATIC", "LOG", "PENDING")


@dataclass(frozen=True, slots=True)
class ModRule:
    rule_id: str
    group: str
    severity: int
    confirmed: bool
    method: str
    ko: tuple[str, str, str]     # name, what it means, what to do
    en: tuple[str, str, str]

    def text(self, language):
        return self.ko if language in ("ko", "koreana", "ko-x-project") else self.en

    @property
    def evidence(self):
        return "CONFIRMED" if self.confirmed else "ASSUMED"


def _r(rule_id, group, severity, confirmed, method, ko, en):
    return ModRule(rule_id, group, severity, confirmed, method, ko, en)


RULES = (
    _r("L01", "INSTALL", 3, True, "STATIC",
       ("폴더 깊이 잘못", "게임은 모드 폴더 바로 아래의 heroes, shared 같은 폴더만 읽습니다. 이 모드는 그 자리에 게임 폴더가 없습니다.",
        "안쪽 폴더의 내용을 한 단계 위로 올려 설치하세요."),
       ("Wrong folder depth", "The game only reads folders such as heroes or shared directly under the mod folder. This mod has none there.",
        "Move the contents of the inner folder up one level.")),
    _r("L02", "INSTALL", 1, False, "STATIC",
       ("project.xml 없음", "project.xml이 없어 게임의 모드 목록에서 이름을 알아보기 어렵습니다.", "모드를 다시 받거나 project.xml을 추가하세요."),
       ("No project.xml", "Without project.xml the game's mod list cannot show a proper name.", "Reinstall the mod or add a project.xml.")),
    _r("L03", "INSTALL", 2, False, "STATIC",
       ("모드 안 dlc 폴더", "모드가 dlc 폴더의 파일을 가지고 있습니다. 해당 DLC가 필요하거나 설치 폴더에 넣는 방식의 모드일 수 있습니다.",
        "DLC를 가지고 있는지, 모드 설명서의 설치 방법이 맞는지 확인하세요."),
       ("dlc folder inside a mod", "The mod carries files under dlc. It may need that DLC or be meant for the install folder.",
        "Check that you own the DLC and follow the mod's install guide.")),
    _r("L04", "INSTALL", 1, True, "STATIC",
       ("DLL 모드", "게임 데이터가 아니라 DLL로 게임 동작을 바꾸는 모드입니다. DLL을 읽어 주는 로더(DDModLoader 또는 게임 폴더의 winmm.dll)가 따로 있어야 하고, Windows용 게임(리눅스에서는 Proton)에서만 동작합니다.",
        "모드 설명에서 어떤 로더가 필요한지 확인하세요. 게임이 업데이트되면 새 판이 필요할 수 있습니다."),
       ("DLL mod", "The mod changes the game through a DLL, not only data. It needs a separate loader: DDModLoader, or a winmm.dll in the game folder. It works only in the Windows game (on Linux, through Proton).",
        "Check the mod's description for the loader it needs. A game update may require a new edition.")),
    _r("L05", "INSTALL", 2, True, "STATIC",
       ("같은 모드의 다른 판을 함께 켬", "두 모드의 데이터 파일이 80% 이상 똑같습니다. 같은 모드를 두 번 켠 것으로 보입니다.", "둘 중 하나만 켜세요."),
       ("Two editions of one mod", "At least 80% of the data files are identical, so the same mod seems to be on twice.", "Keep only one of them on.")),
    _r("L06", "INSTALL", 2, False, "STATIC",
       ("게임이 읽지 않는 파일 이름", "파일 이름이 게임이 찾는 형식과 맞지 않아 내용이 적용되지 않을 수 있습니다.", "이름을 <이름>.trait_library.json 형식으로 바꾼 판을 쓰세요."),
       ("File name the game does not read", "The name does not match the pattern the game looks for, so it may have no effect.", "Use an edition named <name>.trait_library.json.")),
    _r("L07", "INSTALL", 2, False, "STATIC",
       ("파일 문법 문제", "파일에 문법 오류로 보이는 부분이 있어 일부가 읽히지 않을 수 있습니다.", "모드를 다시 받거나 작업공간 사본에서 고치세요."),
       ("File syntax problem", "The file has what looks like a syntax error, so part of it may not load.", "Reinstall the mod or fix it in a Workspace copy.")),
    _r("L08", "INSTALL", 2, False, "STATIC",
       ("게임 업데이트로 멈췄을 수 있는 DLL 모드", "이 DLL이 찾는 게임 코드가 등록된 게임의 64비트 Darkest.exe에 없거나, DLL이 다른 버전의 게임을 요구합니다. 게임이 켜져도 이 모드의 기능은 꺼져 있을 수 있습니다. DLL을 실행하지 않고 파일만 비교한 추정입니다.",
        "지금 게임 버전에 맞는 새 판이 있는지 모드 배포처에서 확인하세요."),
       ("DLL mod that a game update may have stopped", "The game code this DLL looks for is not in the registered game's 64-bit Darkest.exe, or the DLL demands another game build. The game may start with this mod's features off. This is a guess from comparing files; the DLL is never run.",
        "Look for an edition made for your current game version.")),
    _r("L09", "INSTALL", 3, False, "STATIC",
       ("다키스트 던전 1용 모드를 검은 성물에 넣음", "의뢰, 전리품, 골동품 파일이 검은 성물(Black Reliquary)에 없는 몬스터, 골동품, 기벽, 장신구를 가리킵니다. 게임을 시작할 때 오류 창이 뜨거나 게임이 꺼질 수 있습니다.",
        "이 모드는 끄고, 검은 성물용으로 변환한 사본을 만들어 대신 켜세요."),
       ("Darkest Dungeon 1 mod used in Black Reliquary", "Its quest, loot or curio files point to monsters, curios, quirks or trinkets that Black Reliquary does not have. The game may show errors at start or crash.",
        "Turn this mod off here, make a copy converted for Black Reliquary and use that instead.")),
    _r("C01", "CONFLICT", 3, True, "STATIC",
       ("공용 목록 파일 충돌", "여러 모드가 기벽, 캠핑 기술, 의뢰 같은 공용 목록 파일을 통째로 바꿉니다. 위에 있는 모드의 파일만 적용되고 나머지 모드의 변경은 사라집니다.",
        "모드 생성에서 두 모드를 합친 패치를 만들거나, 남기고 싶은 쪽을 위로 올리세요."),
       ("Shared list file conflict", "Several mods replace the same shared list. Only the file of the highest mod is used; the others' changes are lost.",
        "Build a merge patch, or move the one you want to keep up.")),
    _r("C02", "CONFLICT", 2, True, "STATIC",
       ("영웅·몬스터 정의 충돌", "같은 영웅이나 몬스터의 정의 파일을 여러 모드가 바꿉니다. 위에 있는 모드의 것만 적용됩니다.", "원하는 쪽을 위로 올리거나 합친 패치를 만드세요."),
       ("Hero or monster definition conflict", "Several mods replace the same hero or monster file. Only the highest one is used.", "Move the one you want up, or build a merge patch.")),
    _r("C03", "CONFLICT", 2, True, "STATIC",
       ("몬스터 편성 충돌", "같은 던전의 몬스터 편성 파일을 여러 모드가 바꿉니다. 위에 있는 모드의 편성만 나옵니다.", "원하는 쪽을 위로 올리거나 합친 패치를 만드세요."),
       ("Monster party conflict", "Several mods replace the same dungeon's monster parties. Only the highest one is used.", "Move the one you want up, or build a merge patch.")),
    _r("C04", "CONFLICT", 2, True, "STATIC",
       ("데이터 파일 충돌", "여러 모드가 같은 데이터 파일을 바꿉니다. 위에 있는 모드의 것만 적용됩니다.", "원하는 쪽을 위로 올리세요."),
       ("Data file conflict", "Several mods replace the same data file. Only the highest one is used.", "Move the one you want up.")),
    _r("C05", "CONFLICT", 2, True, "STATIC",
       ("같은 ID, 다른 내용", "서로 다른 파일에서 같은 ID를 다르게 정의합니다. 위에 있는 모드의 정의가 이깁니다. 의도한 호환 패치일 수도 있습니다.", "원하는 쪽을 위로 올리세요."),
       ("Same ID, different definition", "Different files define the same ID differently. The highest mod wins. This can be an intended patch.", "Move the one you want up.")),
    _r("C06", "CONFLICT", 2, True, "STATIC",
       ("원본 사본이 다른 모드를 덮음", "위에 있는 모드가 원본 게임과 똑같은 파일을 가지고 있어, 아래 모드의 변경을 원본으로 되돌립니다.", "원본 사본을 가진 모드를 아래로 내리세요."),
       ("Original copy hides another mod", "The higher mod carries an unchanged original file, which undoes the lower mod's change.", "Move the mod with the original copy down.")),
    _r("C07", "CONFLICT", 2, True, "STATIC",
       ("같은 새 영웅·몬스터", "여러 모드가 원본에 없는 같은 영웅이나 몬스터를 넣습니다. 파일별로 위에 있는 모드의 것이 적용됩니다.", "하나만 켜세요."),
       ("Same new hero or monster", "Several mods add the same new hero or monster. File by file, the highest one is used.", "Keep only one on.")),
    _r("C08", "CONFLICT", 1, True, "STATIC",
       ("그림·소리·번역 파일 겹침", "같은 그림, 소리, 번역 파일을 여러 모드가 바꿉니다. 위에 있는 모드의 것이 보입니다.", "원하는 쪽을 위로 올리세요."),
       ("Image, sound or text overlap", "Several mods replace the same image, sound or text file. The highest one is shown.", "Move the one you want up.")),
    _r("C09", "CONFLICT", 0, True, "STATIC",
       ("같은 내용의 파일", "여러 모드가 똑같은 파일을 가지고 있습니다. 문제가 없습니다.", "할 일이 없습니다."),
       ("Identical files", "Several mods carry identical files. This is harmless.", "Nothing to do.")),
    _r("O01", "CONFLICT", 1, True, "STATIC",
       ("장신구 등급 중복", "장신구 등급은 다른 데이터와 반대로 먼저 읽힌 정의(원본, 아래 모드)가 남습니다. 이 모드의 정의는 적용되지 않습니다.", "이 모드의 등급을 쓰려면 다른 ID가 필요합니다. 순서를 올려도 바뀌지 않습니다."),
       ("Duplicate trinket rarity", "Unlike other data, the first loaded rarity (original, lower mods) stays. This mod's definition is ignored.", "The mod needs its own rarity ID. Moving it up does not help.")),
    _r("T02", "TECHNIQUE", 1, True, "STATIC",
       ("원본과 같은 사본", "원본 게임과 똑같은 데이터 파일이 들어 있습니다. 위에 두면 아래 모드의 변경을 지울 수 있습니다.", "이 모드를 아래쪽에 두세요."),
       ("Unchanged original copy", "The mod carries data files identical to the original. Placed high, it can undo lower mods.", "Keep this mod low in the list.")),
    _r("T06", "TECHNIQUE", 1, True, "STATIC",
       ("원본 ID 다시 정의", "원본 게임의 항목을 다른 파일에서 다시 정의합니다. 이 모드의 값이 원본 대신 쓰입니다.", "의도한 변경인지 확인만 하면 됩니다."),
       ("Redefines original IDs", "The mod redefines original entries in its own files. Its values replace the original ones.", "Just check that the change is intended.")),
    _r("T07", "TECHNIQUE", 2, True, "STATIC",
       ("공용 목록 통째로 바꿈", "공용 목록 파일을 통째로 바꿉니다. 같은 파일을 쓰는 다른 모드나 게임 업데이트와 부딪히기 쉽습니다.", "비슷한 모드를 함께 쓸 때는 합친 패치를 만드세요."),
       ("Replaces a whole shared list", "The mod replaces a whole shared list, which easily clashes with other mods or game updates.", "Build a merge patch when you use similar mods together.")),
    _r("T07C", "TECHNIQUE", 2, True, "STATIC",
       ("원본 색상표 바꿈", "원본 색상표를 통째로 바꿉니다. 옛 판을 바탕으로 했다면 화상 같은 새 색상이 빠질 수 있습니다.", "합친 패치를 만들면 빠진 색상이 돌아옵니다."),
       ("Replaces the original colour table", "The mod replaces the whole colour table. If based on an old version, newer colours such as burn may be missing.", "A merge patch restores the missing colours.")),
    _r("T04R", "TECHNIQUE", 0, True, "STATIC",
       ("정의 없는 영웅 폴더", "영웅 폴더는 있지만 정의 파일이 없어 게임에 영웅으로 나오지 않습니다. 다른 모드의 부속 그림일 수 있습니다.", "본체 모드가 따로 있는지 확인하세요."),
       ("Hero folder without a definition", "The hero folder has no definition file, so no hero appears. It may hold artwork for another mod.", "Check whether a main mod is required.")),
    _r("T25", "TECHNIQUE", 0, False, "STATIC",
       ("게임이 합치는 설정 파일", "raid_settings.json은 게임이 항목별로 합치는 것으로 보입니다. 같은 이름이라도 충돌이 아닐 수 있습니다.", "할 일이 없습니다."),
       ("Settings file merged by the game", "The game appears to merge raid_settings.json entry by entry, so sharing the name may not be a conflict.", "Nothing to do.")),
    _r("R01", "REFERENCE", 2, True, "STATIC",
       ("없는 마을 이벤트를 가리킴", "의뢰 보상 표가 켜진 모드와 원본 어디에도 없는 마을 이벤트를 가리킵니다.", "그 이벤트를 가진 모드를 켜거나, 그 모드 없이 만든 패치를 쓰세요."),
       ("Points to a missing town event", "The quest table points to a town event that no enabled mod or the original has.", "Turn on the mod that has the event, or use a patch made without it.")),
    _r("R02", "REFERENCE", 1, True, "STATIC",
       ("장신구 세트가 2개 미만", "세트에 속한 장신구가 2개보다 적어 세트 효과가 나오지 않습니다.", "세트 장신구를 가진 모드가 꺼져 있는지 확인하세요."),
       ("Trinket set with fewer than two", "The set has fewer than two trinkets, so its bonus cannot appear.", "Check whether the mod with the other trinkets is off.")),
    _r("R03", "REFERENCE", 1, True, "STATIC",
       ("없는 기벽을 가리킴", "함께 가질 수 없는 기벽 목록에 실제로 없는 기벽이 있습니다.", "그 기벽을 가진 모드를 켜거나 그대로 두어도 됩니다."),
       ("Points to a missing quirk", "The incompatible quirk list names a quirk that does not exist.", "Turn on the mod that has the quirk, or leave it.")),
    _r("R04", "REFERENCE", 0, True, "STATIC",
       ("한쪽만 배제하는 기벽", "한 기벽만 상대 기벽을 배제합니다. 게임 진행에는 큰 영향이 없는 것으로 보입니다.", "할 일이 없습니다."),
       ("One-sided quirk exclusion", "Only one of the two quirks excludes the other. This seems to have little effect.", "Nothing to do.")),
    _r("R05", "REFERENCE", 2, False, "PENDING",
       ("DLC 필요", "DLC의 항목을 쓰는 모드입니다.", "필요한 DLC를 확인하세요."),
       ("Needs a DLC", "The mod uses entries of a DLC.", "Check the required DLC.")),
    _r("R06", "REFERENCE", 2, True, "PENDING",
       ("다른 모드 필요", "다른 모드가 있어야 제대로 동작합니다.", "필요한 모드를 함께 켜세요."),
       ("Needs another mod", "The mod only works together with another mod.", "Turn on the required mod as well.")),
    _r("R07", "REFERENCE", 1, True, "LOG",
       ("장신구의 잘못된 버프", "장신구가 없는 버프나 쓸 수 없는 버프를 가리킵니다.", "버프를 가진 모드가 켜져 있는지 확인하세요."),
       ("Trinket with an invalid buff", "The trinket points to a missing or unusable buff.", "Check that the mod with the buff is on.")),
    _r("R08", "REFERENCE", 1, True, "STATIC",
       ("의뢰 수 표의 칸 수", "마을 방문당 의뢰 수 표가 8칸이 아닙니다. 게임이 로그에 오류를 남깁니다.", "모드 제작자에게 알리거나 작업공간 사본에서 8칸으로 맞추세요."),
       ("Quest count table size", "The quests-per-visit table does not have 8 entries. The game logs an error.", "Tell the mod author, or fix it to 8 entries in a Workspace copy.")),
    _r("T19X", "TECHNIQUE", 1, False, "PENDING",
       ("게임이 모르는 값", "게임이 모르는 이름이나 값을 씁니다. 오타일 수 있습니다.", "철자를 확인하세요."),
       ("Value unknown to the game", "The mod uses a name or value unknown to the game, possibly a typo.", "Check the spelling.")),
    _r("E01", "EFFECT", 1, True, "LOG",
       ("모르는 필드", "게임이 모르는 필드 이름이 있어 무시됩니다.", "철자를 확인하세요."),
       ("Unknown field", "The game ignores a field name it does not know.", "Check the spelling.")),
    _r("E02", "EFFECT", 2, True, "STATIC",
       ("스트레스 효과에 queue 없음", "스트레스 효과에 .queue true가 없어 게임이 경고를 남깁니다.", "작업공간 사본에서 .queue true를 추가할 수 있습니다."),
       ("Stress effect without queue", "The stress effect lacks .queue true and the game logs a warning.", "Add .queue true in a Workspace copy.")),
    _r("E03", "EFFECT", 1, False, "STATIC",
       ("on_hit·on_miss 없음", "효과에 .on_hit과 .on_miss가 모두 없습니다. 게임은 일부 효과만 경고하므로 실제로는 문제가 없을 수 있습니다.", "게임 로그에 같은 이름이 나올 때만 .on_hit true를 추가하세요."),
       ("No on_hit or on_miss", "The effect has neither .on_hit nor .on_miss. The game only warns for some of these, so it may be fine.", "Add .on_hit true only if the game log names it.")),
    _r("E04", "EFFECT", 0, True, "LOG",
       ("여러 대상 기술의 중복 효과", "여러 대상을 치는 기술에서 대상과 무관한 효과가 대상 수만큼 적용됩니다. 원본 게임에도 있는 경고입니다.", "할 일이 없습니다."),
       ("Repeated effect on multi-target skill", "An effect unrelated to the target applies once per target. The original game logs this too.", "Nothing to do.")),
    _r("E05", "EFFECT", 1, True, "LOG",
       ("훔치기 효과의 대상", "훔치기 효과의 대상이 잘못 지정되었습니다.", "작업공간 사본에서 .target target으로 고치세요."),
       ("Steal effect target", "The steal effect has the wrong target.", "Set .target target in a Workspace copy.")),
    _r("E06", "EFFECT", 1, True, "LOG",
       ("보호 기술이 자신을 대상으로 함", "보호 기술이 자기 자신을 대상으로 고를 수 있게 되어 있습니다.", "작업공간 사본에서 self_target_valid false로 고치세요."),
       ("Guard skill can target itself", "The guard skill allows itself as a target.", "Set self_target_valid false in a Workspace copy.")),
    _r("E07", "EFFECT", 0, True, "LOG",
       ("설명 글 없음", "버프 설명의 번역이 없습니다.", "번역 도구에서 빠진 글을 확인하세요."),
       ("Missing description text", "The buff description has no text.", "Look for the missing text in the translation tool.")),
    _r("P01", "PATCH", 3, True, "STATIC",
       ("합친 패치가 아래에 있음", "합친 패치가 합친 대상 모드보다 아래에 있어 효과가 없습니다.", "패치를 맨 위로 올리세요."),
       ("Merge patch is too low", "The merge patch is below a mod it merges, so it has no effect.", "Move the patch to the top.")),
    _r("P02", "PATCH", 2, True, "STATIC",
       ("합친 대상 모드가 꺼짐", "합친 패치가 가리키는 모드가 켜져 있지 않거나 이름을 찾지 못했습니다.", "대상 모드를 켜거나 패치를 다시 만드세요."),
       ("Merged mod is off", "A mod that the patch merges is off, or its name was not found.", "Turn the mod on or rebuild the patch.")),
    _r("P03", "PATCH", 1, True, "STATIC",
       ("원본 항목이 빠짐", "바꾼 목록 파일에 지금 원본에 있는 항목이 없습니다. 옛 판을 바탕으로 만든 모드로 보입니다.", "합친 패치를 만들면 빠진 항목이 돌아옵니다."),
       ("Original entries are missing", "The replaced list lacks entries of the current original, so the mod seems based on an old version.", "A merge patch restores the missing entries.")),
)
RULE_BY_ID = {r.rule_id: r for r in RULES}
if len(RULE_BY_ID) != len(RULES):
    raise RuntimeError("duplicate mod rule id")

# Shared list files: replacing one whole drops every other mod's change to it.
SHARED_LISTS = frozenset((
    "shared/trait/trait_library.json", "shared/quirk/quirk_library.json", "raid/camping/default.camping_skills.json",
    "shared/rules.json", "campaign/town_events/base.town_events.events.json", "campaign/quest/quest.plot_quests.json",
    "campaign/quest/quest.types.json", "campaign/quest/number.quest.generation.json",
    "campaign/town_events/town_events.quest_type_event_guarantees.json", "colours/base.colours.darkest",
    "campaign/heirloom_exchange/heirloom_exchange.json", "campaign/estate/estate.json",
    "campaign/town/buildings/abbey/abbey.building.json", "campaign/town/buildings/tavern/tavern.building.json",
    "campaign/roster/roster.json", "campaign/town/stage_coach/stage_coach.json", "scripts/statue_media_info.json",
    "shared/trinket/base.entries.trinkets.json"))
