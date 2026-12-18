import pytest
from dd_viewer.shared.models.hero_build import StatOverride,BuildSelection

def test_direct_inputs_shape_and_mode():
    assert StatOverride("DMG",("0","0")).values==("0","0")
    assert StatOverride("DODGE",("-1.5",)).values==("-1.5",)
    for name,values in (("Max HP",("NaN",)),("Max HP",("1.5",)),("ACC",("1e5",)),("ACC",("5%",)),("DMG",("20","10")),("DMG",("1",)),("unknown",("2",)),("Stun",("1"*25,))):
        with pytest.raises(ValueError):StatOverride(name,values)
    value=StatOverride("Stun",("0",))
    with pytest.raises(ValueError):BuildSelection(1,overrides=(value,))
    with pytest.raises(ValueError):BuildSelection(1,direct_mode=True,overrides=(value,value))
    assert BuildSelection(1,direct_mode=True,overrides=(value,)).direct_mode
