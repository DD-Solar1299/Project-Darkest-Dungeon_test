"""Tone guide: how texts are translated, by kind of text, state of mind and speaker.

One guide per target language in ``<app data>/translation/guide.json``. The id of a text says which
rules apply to it (key_info), so a request to an AI carries only the rules it needs.
"""
import json
import os
from pathlib import Path
from uuid import uuid4

from dd_viewer.backend.localization.key_info import AFFLICTIONS, STYLES, VIRTUES

SCHEMA = 1
MOODS = AFFLICTIONS + VIRTUES
MAX_RULE, MAX_COMMON, MAX_SPEAKERS = 2000, 60_000, 500
PARTS = ("common", "styles", "moods", "speakers")
# A start for Korean, after the wording of the game's own translation. The person changes it freely.
_KOREAN = {
    "common": "다키스트 던전의 어둡고 장중한 분위기를 지킨다.\n같은 말은 언제나 같은 번역을 쓴다.",
    "styles": {
        "name": "명사형으로 짧게 쓴다. 마침표를 쓰지 않는다.",
        "description": "무엇이 일어나는지 먼저 쓴다. 문장을 짧게 끊는다.",
        "ui": "간결하게 쓴다. 안내 문장은 '~합니다', '~하십시오'로 끝낸다.",
        "narration": "선조의 말투. 예스럽고 장중한 문어체로 쓴다. (~하구나, ~이니라, ~하리라)",
        "record": "일지와 기록은 '~했다', 알림은 '~했습니다'로 쓴다.",
        "hero": "반말. 짧고 입으로 말하듯 쓴다.",
        "afflicted": "무너진 상태다. 평소보다 짧고 감정이 거칠다.",
        "virtued": "시련을 이겨 낸 상태다. 당당하고 힘 있게 쓴다.",
        "monster": "사람 같지 않은 낯선 말투로 짧게 쓴다."},
    "moods": {
        "abusive": "동료를 조롱하고 깎아내린다.", "depressed": "체념하고 희망을 버렸다.", "hopeless": "체념하고 희망을 버렸다.",
        "fearful": "겁에 질려 떨고 말끝을 흐린다.", "irrational": "앞뒤가 맞지 않고 헛것을 본다.",
        "masochistic": "고통을 반기며 더 바란다.", "paranoid": "모두를 의심한다.", "selfish": "자기 몫만 챙긴다.",
        "courageous": "두려움 없이 동료를 이끈다.", "focused": "침착하고 또렷하다.", "powerful": "힘이 넘친다.",
        "prosperous": "밝고 너그럽다.", "stalwart": "흔들리지 않는다.", "vigorous": "기운이 넘친다."},
    "speakers": {}}


class GuideError(ValueError):
    """The guide does not have the expected form, or could not be stored."""


def default(language):
    found = _KOREAN if language == "koreana" else {}
    return normal({part: found.get(part, "" if part == "common" else {}) for part in PARTS})


def normal(guide):
    """The guide with every part present; empty rules are left out."""
    try:
        if set(guide) != set(PARTS) or not isinstance(guide["common"], str) or len(guide["common"]) > MAX_COMMON:
            raise GuideError("form")
        out = {"common": guide["common"].strip()}
        for part, allowed in (("styles", STYLES), ("moods", MOODS), ("speakers", None)):
            rules = {}
            for name, rule in guide[part].items():
                if not isinstance(name, str) or not isinstance(rule, str) or len(rule) > MAX_RULE or allowed and name not in allowed:
                    raise GuideError(part)
                if name.strip() and rule.strip():
                    rules[name.strip()] = rule.strip()
            out[part] = rules
        if len(out["speakers"]) > MAX_SPEAKERS:
            raise GuideError("speakers")
        return out
    except (TypeError, AttributeError) as error:
        raise GuideError("form") from error


def rules_for(guide, info):
    """((part, name, rule), ...) that apply to one text, the general one first."""
    wanted = (("styles", info.style), ("moods", info.mood), ("speakers", info.hero if info.style in ("hero", "afflicted", "virtued") else ""))
    if info.mood:                            # an afflicted hero still speaks like a hero
        wanted = (("styles", "hero"), *wanted)
    return tuple((part, name, guide[part][name]) for part, name in wanted if name in guide[part])


class GuideStorage:
    """``app_root`` None keeps the guides for this session only."""

    def __init__(self, app_root=None):
        self._path = None if app_root is None else Path(app_root) / "translation" / "guide.json"
        self._guides = None
        self.unreadable = False               # the stored file is broken; saving keeps it under another name

    def _load(self):
        if self._guides is not None:
            return self._guides
        self._guides = {}
        if self._path is not None and self._path.exists():
            try:
                body = json.loads(self._path.read_text(encoding="utf-8"))
                if body["schema"] != SCHEMA:
                    raise GuideError("schema")
                self._guides = {str(language): normal(guide) for language, guide in body["guides"].items()}
            except (OSError, ValueError, KeyError, TypeError, AttributeError):
                self.unreadable = True
        return self._guides

    def get(self, language):
        return self._load().get(language) or default(language)

    def save(self, language, guide):
        guides = {**self._load(), language: normal(guide)}
        if self._path is not None:
            part = self._path.with_name(f".guide.{uuid4().hex}.part")
            try:
                self._path.parent.mkdir(parents=True, exist_ok=True)
                part.write_text(json.dumps({"schema": SCHEMA, "guides": guides}, ensure_ascii=False, indent=1), encoding="utf-8")
                if self.unreadable:
                    os.replace(self._path, self._path.with_name(f"guide.unreadable-{uuid4().hex[:8]}.json"))
                    self.unreadable = False
                os.replace(part, self._path)
            except OSError as error:
                raise GuideError("not_saved") from error
            finally:
                part.unlink(missing_ok=True)
        self._guides = guides
        return guides[language]
