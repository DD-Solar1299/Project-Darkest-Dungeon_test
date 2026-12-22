"""V2 hero template: the checklist of files a new DD1 hero mod needs.

Pure data. No filesystem, UI or game data access. The catalog is derived from the
modding-techniques survey of 83 new heroes in 161 analysed mods (Viewer branch
claude/project-thread-jujzxx, docs/architecture/Modding-Techniques-20261221,
section 4) and from file paths observed in official DLC hero packages
(DD1_in_frame_support_catalog_20261219). ``coverage`` is the share of those 83
heroes that shipped the component; ``required`` marks components almost every
hero mod ships, which the wizard warns about when missing.

Output rule (modding techniques section 5): new content goes into a new ID folder
(``heroes/<id>/``) or a suffix-additive file (``<id>.<suffix>``) so it never
replaces an original file. Paths use ``{h}`` for the new hero id.
"""
from dataclasses import dataclass
from enum import Enum
import re


class ComponentKind(str, Enum):
    TEXT = "text"          # the template writes a starter file
    RESOURCE = "resource"  # art/sound the author must supply; template lists paths only
    GUIDE = "guide"        # optional data the template explains but does not write


class Group(str, Enum):
    CORE = "core"
    LOOK = "look"
    PROGRESSION = "progression"
    TEXT = "text"
    EXTRA = "extra"


@dataclass(frozen=True, slots=True)
class HeroComponent:
    key: str
    name: str
    group: Group
    kind: ComponentKind
    required: bool
    coverage: float
    purpose: str
    outputs: tuple[str, ...]
    detect: str
    rule: str
    caution: str = ""

    def output_paths(self, hero_id):
        return tuple(p.replace("{h}", hero_id) for p in self.outputs)

    def detector(self, hero_id):
        return re.compile(self.detect.replace("{h}", re.escape(hero_id)), re.I)


HERO_ID = re.compile(r"[a-z][a-z0-9_]{1,31}")
GAME_MODES = ("radiant", "bloodmoon", "new_game_plus")
WEAPON_LEVELS = 5
SKILL_LEVELS = 5
SKILL_SLOTS = 7
SKILL_WORDS = ("one", "two", "three", "four", "five", "six", "seven")
ANIMS = ("combat", "idle", "walk", "afflicted", "camp", "defend", "heroic", "investigate",
         "sk1", "sk2", "sk3", "sk4", "sk5", "sk6", "sk7")
# Standard death's door buff ids (observed identical in hero mods that copy a base hero).
DEATHS_DOOR = (
    ".buffs deathsdoorACCDebuff deathsdoorDMGLowDebuff deathsdoorDMGHighDebuff deathsdoorSPDDebuff deathsdoorSRDebuff"
    " .recovery_buffs mortalityACCDebuff mortalityDMGLowDebuff mortalityDMGHighDebuff mortalitySPDDebuff mortalitySRDebuff"
    " .recovery_heart_attack_buffs heartattackACCDebuff heartattackDMGLowDebuff heartattackDMGHighDebuff heartattackSPDDebuff heartattackSRDebuff")

# Hero class ids of the base game and official DLC. A new hero must not reuse them.
BASE_HERO_IDS = frozenset((
    "abomination", "antiquarian", "arbalest", "bounty_hunter", "crusader", "duelist",
    "flagellant", "grave_robber", "hellion", "highwayman", "houndmaster", "jester",
    "leper", "man_at_arms", "musketeer", "occultist", "plague_doctor", "runaway",
    "shieldbreaker", "vestal",
))

# New hero ids seen in the 161 analysed mods (ids only). Reusing one collides
# with that mod when both are enabled: the later-read definition wins.
KNOWN_MOD_HERO_IDS = frozenset((
    "arsonist", "assaulter", "astralfs", "astraljk", "blackguard", "bogatyr", "bombard",
    "cataphract", "chacha", "chiyofox", "choir_hunter", "commandant", "deovolente",
    "dollmaid", "dredge", "duchess", "eoshitomi", "eosnyx", "eosoceandragonmaid",
    "eosscourge", "eosyuezhu", "eternal", "exterminator", "falconer", "fantasi",
    "fcrusader", "grove_tender", "guqin", "habi", "hedgeknight", "hexer", "iris_miller",
    "judicator", "keeper", "keg_hunter", "lamia", "lb_privateer", "librarian", "livia",
    "martyr", "meister", "mesmer", "monitor", "monk", "omenseeker", "orca", "philomath",
    "revenant_deadlist", "ringmaster", "rudiment", "salad", "sawhunter", "scourge",
    "seidoreiseijyo", "seraph", "sisters", "slayer", "snake_charmer", "stargazer",
    "thrall", "ushiro", "veiled", "vigilante", "voivode", "wanderer", "warlord",
    "wraith_ms", "ygo_twin",
))

C, R, G = ComponentKind.TEXT, ComponentKind.RESOURCE, ComponentKind.GUIDE

CATALOG = (
    HeroComponent(
        "info", "능력치·스킬 정의 (info.darkest)", Group.CORE, C, True, 1.00,
        "저항, 무기·방어구 5단계, 전투 스킬 7개×5레벨, 이동 스킬, 죽음의 문턱, 생성 규칙(기벽·캠핑 스킬 수)을 정한다. 영웅의 본체 파일.",
        ("heroes/{h}/{h}.info.darkest",), r"heroes/{h}/{h}\.info\.darkest$",
        "새 ID 폴더", "이 파일이 없으면 게임에서 영웅으로 나오지 않는다."),
    HeroComponent(
        "art", "애니메이션 연결 (art.darkest)", Group.CORE, C, True, 0.94,
        "스킬마다 어떤 애니메이션·효과(fx)·아이콘을 쓸지 연결한다. info의 스킬 id와 같아야 한다.",
        ("heroes/{h}/{h}.art.darkest",), r"heroes/{h}/{h}\.art\.darkest$",
        "새 ID 폴더", "info에 있는 스킬 id가 art에 없으면 스킬 연출이 비어 보인다."),
    HeroComponent(
        "anim", "기본 애니메이션 (스파인 skel·atlas·png)", Group.LOOK, R, True, 0.94,
        "동작별 스파인 파일. skel·atlas는 heroes/<id>/anim/에, 그림(png)은 스킨 폴더(<id>_A 등)의 anim/에 둔다. 스킬 동작 이름(예: sk1)은 art.darkest의 .anim 값과 같아야 한다.",
        tuple(f"heroes/{{h}}/anim/{{h}}.sprite.{a}.{ext}" for a in ANIMS for ext in ("skel", "atlas"))
        + tuple(f"heroes/{{h}}/{{h}}_A/anim/{{h}}.sprite.{a}.png" for a in ANIMS),
        r"heroes/{h}/anim/{h}\.sprite\.[a-z_]+\.skel$", "새 ID 폴더",
        "프로그램은 그림을 만들지 않는다. 스파인 편집기에서 만든 파일을 넣는다."),
    HeroComponent(
        "skins", "스킨 변형 폴더 (_a~_d)", Group.LOOK, R, False, 0.94,
        "색·의상 변형(보통 3~4종). 각 폴더에 anim/<id>.sprite.<동작>.png와 명부 초상화가 들어간다. 영웅 스킨 기능(요구사항 1)에서 미리 볼 수 있다.",
        ("heroes/{h}/{h}_A/", "heroes/{h}/{h}_B/", "heroes/{h}/{h}_C/", "heroes/{h}/{h}_D/"),
        r"heroes/{h}/{h}_[a-z]/", "새 ID 폴더"),
    HeroComponent(
        "icons", "장비·스킬 아이콘·초상화", Group.LOOK, R, True, 0.94,
        "무기·방어구 5단계 아이콘, 스킬 7개 아이콘(<id>.ability.one~seven), 스킨별 명부 초상화, 길드 머리 그림, 캠핑 스킬 아이콘. art.darkest의 .icon 값과 이름이 맞아야 한다.",
        tuple(f"heroes/{{h}}/icons_equip/eqp_{p}_{i}.png" for p in ("weapon", "armour") for i in range(WEAPON_LEVELS))
        + tuple(f"heroes/{{h}}/{{h}}.ability.{w}.png" for w in SKILL_WORDS)
        + ("heroes/{h}/{h}_A/{h}_portrait_roster.png", "heroes/{h}/{h}_guild_header.png",
           "raid/camping/skill_icons/camp_skill_{h}_<캠핑 스킬>.png"),
        r"heroes/{h}/(icons_equip|.*skill|.*ability).*\.png$", "새 ID 폴더",
        "캠핑 스킬 아이콘은 캠핑 스킬 id마다 하나씩 만든다."),
    HeroComponent(
        "fx", "스킬 효과 fx", Group.LOOK, R, False, 0.90,
        "스킬 시전·피격 효과 스파인. art.darkest의 .fx·.targchestfx 이름과 맞춘다.",
        ("heroes/{h}/fx/{h}.sprite.fx_sk1.skel", "heroes/{h}/fx/{h}.sprite.fx_sk1.atlas", "heroes/{h}/fx/{h}.sprite.fx_sk1.png"),
        r"heroes/{h}/fx/", "새 ID 폴더"),
    HeroComponent(
        "upgrades", "마을 업그레이드 트리 (upgrades.json)", Group.PROGRESSION, C, True, 0.93,
        "대장간(무기·방어구)과 길드(스킬 레벨)에서 강화할 때의 비용·선행 조건.",
        ("upgrades/heroes/{h}.upgrades.json",), r"upgrades/heroes/{h}[^/]*\.upgrades\.json$",
        "접미사 추가형(새 이름)", "트리 id는 '<영웅>.<무기·방어구·스킬 id>' 형태로 info와 맞춘다."),
    HeroComponent(
        "mode_upgrades", "게임 모드별 업그레이드 (광휘·피의 달·NG+)", Group.PROGRESSION, C, False, 0.18,
        "광휘·피의 달·새 게임+ 모드에서 쓰는 비용표. 공식 DLC 영웅은 모두 갖췄지만 영웅 모드는 18%만 넣었다.",
        tuple(f"modes/{m}/upgrades/heroes/{{h}}.upgrades.json" for m in GAME_MODES),
        r"modes/[^/]+/upgrades/heroes/{h}", "접미사 추가형(모드별 경로)",
        "없으면 그 모드에서 강화 비용이 비어 보일 수 있다(관측 근거: 영웅 모드 다수 누락, 게임 안 동작 미확인)."),
    HeroComponent(
        "camping", "캠핑 스킬", Group.PROGRESSION, C, True, 0.95,
        "이 영웅만 쓰는 캠핑 스킬(보통 4개)과 비용·효과. hero_classes에 새 영웅 id를 넣고, 스킬 id는 영웅 id로 시작하게 한다.",
        ("raid/camping/{h}.camping_skills.json",), r"raid/camping/[^/]*\.camping_skills\.json$",
        "접미사 추가형", "공용 캠핑 스킬(encourage·first_aid·pep_talk 등)을 새 영웅도 쓰게 하려면 같은 id를 hero_classes: [새 id]로 이 파일에 다시 적는다. 공식 DLC Fire's Edge(duelist)와 영웅 모드 51명이 쓰는 방식이다(엔진이 직업 목록을 합치는 것으로 추정). default.camping_skills.json 덮어쓰기는 하지 않는다."),
    HeroComponent(
        "loc", "현지화 (이름·스킬 설명)", Group.TEXT, C, True, 0.95,
        "영웅 이름, 스킬·캠핑 스킬 이름과 설명, 무기·방어구 이름. string_table.xml을 쓰고, 만들기 때 언어별 <id>_<언어>.loc2도 함께 만든다. 기준 영웅을 고르면 그 영웅의 문자열(모든 언어)을 id만 바꿔 복사한다.",
        ("localization/{h}.string_table.xml",), r"localization/.*\.(string_table\.xml|loc2)$",
        "접미사 추가형", "게임이 읽는 것은 .loc2다. XML을 고친 뒤에는 .loc2를 다시 만들어야 한다(번역 도구·모드 내보내기)."),
    HeroComponent(
        "buffs", "버프 정의 (*.buffs.json)", Group.EXTRA, C, False, 0.99,
        "스킬·캠핑 스킬·장신구가 거는 버프. 새 id는 영웅 이름으로 시작하게 해 다른 모드와 겹치지 않게 한다.",
        ("shared/buffs/{h}.buffs.json",), r"shared/buffs/[^/]*\.buffs\.json$",
        "접미사 추가형", "원본 버프 id를 다시 쓰면 ID 재정의가 되어 모드 순서에 따라 결과가 바뀐다."),
    HeroComponent(
        "effects", "효과 정의 (*.effects.darkest)", Group.EXTRA, C, False, 0.95,
        "스킬의 .effect 값이 가리키는 효과(피해·출혈·기절·버프 적용 등).",
        ("effects/{h}.effects.darkest",), r"effects/[^/]*\.effects\.darkest$",
        "접미사 추가형", "스트레스 효과는 .queue true가 필요하다(엔진 검증 로그 근거)."),
    HeroComponent(
        "traits", "성향(trait_library)", Group.EXTRA, C, False, 0.59,
        "고난·기상 같은 성향 정의와 전투 중 행동. 새 성향만 넣는다.",
        ("shared/trait/{h}.trait_library.json",), r"shared/trait/[^/]*trait_library\.json$",
        "접미사 추가형", "영웅 모드 다수가 trait_library.json을 통째로 덮어써 서로 충돌한다. 원본 성향에 새 영웅 대사를 붙이려면 병합 패치를 쓴다."),
    HeroComponent(
        "audio", "소리 (bank·guid)", Group.EXTRA, R, False, 0.90,
        "FMOD bank와 소리 id 연결표. 없으면 원본 소리를 빌려 쓰게 art에서 지정할 수 있다.",
        ("audio/secondary_banks/{h}.bank", "audio/{h}.campaign.guid_overrides.json", "audio/{h}.campaign.load_order.json"),
        r"audio/.*{h}.*\.(bank|json)$", "접미사 추가형"),
    HeroComponent(
        "trinkets", "전용 장신구", Group.EXTRA, C, False, 0.94,
        "hero_class_requirements가 새 영웅인 장신구. 등급·세트 파일은 필요할 때 따로 추가한다.",
        ("trinkets/{h}.entries.trinkets.json",), r"trinkets/[^/]*\.trinkets\.json$",
        "접미사 추가형", "세트에 필요한 장신구가 빠지면 엔진 오류가 난다(로그 근거). 같은 등급 id는 먼저 읽힌 것이 남는다."),
    HeroComponent(
        "town", "마을 이벤트·보급품", Group.EXTRA, G, False, 0.72,
        "새 영웅 전용 마을 이벤트(예: 무료 영입)나 보급품. 필요할 때만 만든다.",
        ("campaign/town_events/{h}.town_events.events.json",), r"campaign/(town_events|provision)/",
        "접미사 추가형"),
    HeroComponent(
        "party_name", "파티 이름", Group.EXTRA, C, False, 0.30,
        "이 영웅이 파티에 있을 때 나오는 파티 이름 후보.",
        ("shared/party_name/{h}.party_name_library.json",), r"shared/party_name/",
        "접미사 추가형"),
)

COMPONENTS = {c.key: c for c in CATALOG}
REQUIRED_KEYS = tuple(c.key for c in CATALOG if c.required)
DEFAULT_KEYS = tuple(c.key for c in CATALOG if c.required or c.kind is ComponentKind.TEXT)

# Files the template never writes because they replace an original shared list.
SHARED_OVERWRITE_PATHS = (
    "shared/trait/trait_library.json",
    "raid/camping/default.camping_skills.json",
    "shared/buffs/base.buffs.json",
    "effects/base.effects.darkest",
    "colours/base.colours.darkest",
)
