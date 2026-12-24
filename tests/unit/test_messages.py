"""Messages of the mod making services: Korean as text, and in the language of the program on screen."""
import ast
from pathlib import Path
import pickle
import re
from string import Formatter

import pytest

from dd_viewer.backend.services.modding import codex_template, dungeon_mod, hero_template, monster_template
from dd_viewer.backend.services.modding.say import in_english, say
from dd_viewer.frontend.ui_language import ui_text
from dd_viewer.modules import strings
from dd_viewer.shared.models.hero_template import CATALOG
from dd_viewer.shared.models.messages import Message, spoken

KOREAN = re.compile("[가-힣]")
KEYS = [k for k in strings("ko") if k.startswith("alpha.messages.")]


def test_a_message_is_korean_text_that_can_be_said_again():
    message = say("codex.unknown_reference", where="Quirk 'x'", key="buffs", kind_words=say("codex.kind_buff"), name="B")
    assert message.startswith("Quirk 'x': buffs에 적은 버프 'B'") and isinstance(message, str)
    english = "Quirk 'x': the buff 'B' in buffs was not found in the registered files or in this mod."
    assert in_english(message) == english == spoken(message, lambda key: ui_text("en", key))
    assert in_english(str(ValueError(message))) == english            # an exception keeps it
    assert in_english(pickle.loads(pickle.dumps(message))) == english
    assert spoken("a file name", None) == "a file name"


def test_lists_in_a_message_are_said_one_by_one():
    message = say("codex.unchecked", unchecked=[say("codex.kind_buff"), say("codex.journal_loot")])
    assert message.endswith("버프, 일지를 주는 전리품 표")
    assert in_english(message).endswith("buff, loot table that gives the journal page")


@pytest.mark.parametrize("key", KEYS)
def test_both_languages_have_the_same_fields(key):
    korean, english = strings("ko")[key], strings("en")[key]
    fields = lambda text: {name for _, name, _, _ in Formatter().parse(text) if name is not None}
    assert fields(korean) == fields(english) and not KOREAN.search(english)


@pytest.mark.parametrize("module", (codex_template, dungeon_mod, hero_template, monster_template))
def test_the_services_say_nothing_in_korean_only(module):
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    rules = {id(n) for a in tree.body if isinstance(a, ast.Assign) and getattr(a.targets[0], "id", "") == "RULE_KEYS" for n in ast.walk(a)}
    assert not [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)
                and KOREAN.search(n.value) and id(n) not in rules]


def test_hero_parts_have_the_names_of_the_catalog():
    for part in CATALOG:
        assert strings("ko")[f"alpha.messages.part.{part.key}.name"] == part.name
        assert strings("ko")[f"alpha.messages.part.{part.key}.purpose"] == part.purpose


def test_checklists_are_in_korean_and_in_english():
    plan = hero_template.HeroPlan("my_knight", "Knight", ("info",), (), (hero_template.Finding("info", "x", say("hero.basic")),))
    korean, english = hero_template.render_checklist(plan).split("\n---\n")
    assert "# 영웅 제작 체크리스트: my_knight" in korean and "# New hero checklist: my_knight" in english
    assert not KOREAN.search(english) and in_english(say("hero.basic")) in english
