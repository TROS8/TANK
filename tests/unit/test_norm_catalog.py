import pytest

from core.norm_catalog import (
    NormPresetError,
    get_coupling_rules,
    get_norm_preset,
    list_norm_presets,
)


def test_list_presets_contains_expected_entries() -> None:
    presets = list_norm_presets()
    assert "ACI_BASE" in presets
    assert "ACI_TECH" in presets
    assert "ACI_SEVERO" in presets
    assert "ACI_QUIMICO" in presets


def test_get_preset_returns_configured_norm() -> None:
    norm = get_norm_preset("ACI_SEVERO")
    assert norm.code_name == "ACI_SEVERO_v1"
    assert norm.max_spacing_m <= 0.22


def test_get_preset_raises_on_unknown_name() -> None:
    with pytest.raises(NormPresetError):
        get_norm_preset("NO_EXISTE")


def test_get_coupling_rules_returns_configured_preset() -> None:
    base = get_coupling_rules("ACI_BASE")
    severe = get_coupling_rules("ACI_SEVERO")
    assert base.beam_type_base_factors["coronacion"] == pytest.approx(0.55)
    assert severe.support_load_multipliers["empotrada"] > base.support_load_multipliers["empotrada"]


def test_get_coupling_rules_raises_on_unknown_name() -> None:
    with pytest.raises(NormPresetError):
        get_coupling_rules("NO_EXISTE")
