"""Card projection preserves eight slots, raw zero and unknown effective values."""
from types import SimpleNamespace
from dd_viewer.frontend.app.hero_card import BASE_STATS,RESISTANCES,stat_display

def test_raw_values_and_missing_slots():
    item=SimpleNamespace(candidate=SimpleNamespace(stale=False),stat_fields=(
        ("Max HP","armour.hp",("0",),"integer","RAW_OBSERVED"),
        ("DMG","weapon.dmg",("6","12"),"integer","RAW_OBSERVED"),
        ("SPD weapon","weapon.spd",("1",),"integer","RAW_OBSERVED"),
        ("SPD armour","armour.spd",("0",),"integer","RAW_OBSERVED"),
        ("ACC weapon modifier","weapon.atk",("0%",),"percent","RAW_OBSERVED"),
        ("Stun","resistances.stun",("0%",),"percent","RAW_OBSERVED"),
        ("Blight","resistances.poison",("bad",),"percent","INVALID_VALUE")))
    assert len(BASE_STATS)==len(RESISTANCES)==8
    assert stat_display(item,"Max HP","?")[0]=="0"
    assert stat_display(item,"DMG","?")[0]=="6–12"
    assert stat_display(item,"Stun","?")[0]=="0%"
    assert stat_display(item,"Blight","?")[0]=="?"
    assert stat_display(item,"Virtue Chance","?")[0]=="?"
    assert stat_display(item,"SPD","?")[0]=="?" and "weapon.spd: 1" in stat_display(item,"SPD","?")[1]
    assert stat_display(item,"ACC","?")[0]=="?" and "weapon.atk: 0%" in stat_display(item,"ACC","?")[1]
    item.candidate.stale=True
    assert stat_display(item,"Max HP","?")[0]=="?"
