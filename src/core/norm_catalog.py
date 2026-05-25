from __future__ import annotations

from dataclasses import dataclass
from dataclasses import replace

from wall.domain.models import NormRules


class NormPresetError(ValueError):
    pass


@dataclass(frozen=True)
class CouplingRules:
    beam_type_base_factors: dict[str, float]
    support_load_multipliers: dict[str, float]
    beam_type_stiffness_multipliers: dict[str, float]
    support_stiffness_multipliers: dict[str, float]
    threshold_articulado: float
    threshold_empotrado: float


_BASE = NormRules(code_name="ACI_BASE_v1")

_BASE_COUPLING = CouplingRules(
    beam_type_base_factors={
        "coronacion": 0.55,
        "basal": 0.80,
        "intermedia": 0.45,
    },
    support_load_multipliers={
        "simple": 0.90,
        "continua": 1.00,
        "empotrada": 1.10,
    },
    beam_type_stiffness_multipliers={
        "coronacion": 1.00,
        "basal": 0.65,
        "intermedia": 0.50,
    },
    support_stiffness_multipliers={
        "simple": 0.80,
        "continua": 1.00,
        "empotrada": 1.20,
    },
    threshold_articulado=0.0011,
    threshold_empotrado=0.0028,
)

_PRESETS: dict[str, NormRules] = {
    "ACI_BASE": _BASE,
    "ACI_TECH": replace(
        _BASE,
        code_name="ACI_TECH_v1",
        analysis_mode="tech",
        wall_moment_factor=1.08,
        wall_shear_factor=1.05,
        slab_moment_factor=1.05,
        slab_shear_factor=1.05,
        roof_moment_factor=1.05,
        roof_shear_factor=1.05,
        service_max_steel_stress_mpa=420.0,
    ),
    "ACI_SEVERO": replace(
        _BASE,
        code_name="ACI_SEVERO_v1",
        min_cover_normal_m=0.05,
        min_cover_sulfates_m=0.06,
        min_cover_chemical_m=0.065,
        max_spacing_m=0.22,
        service_crack_spacing_limit_m=0.18,
        service_crack_width_limit_normal_mm=0.18,
        service_crack_width_limit_sulfates_mm=0.14,
        service_crack_width_limit_chemical_mm=0.10,
        service_max_rho_vertical=0.014,
    ),
    "ACI_QUIMICO": replace(
        _BASE,
        code_name="ACI_QUIMICO_v1",
        min_cover_normal_m=0.05,
        min_cover_sulfates_m=0.06,
        min_cover_chemical_m=0.07,
        max_spacing_m=0.20,
        service_crack_spacing_limit_m=0.16,
        service_crack_width_limit_normal_mm=0.16,
        service_crack_width_limit_sulfates_mm=0.12,
        service_crack_width_limit_chemical_mm=0.10,
        service_max_rho_vertical=0.013,
        min_rho_vertical=0.0028,
        min_rho_horizontal=0.0022,
    ),
}

_COUPLING_PRESETS: dict[str, CouplingRules] = {
    "ACI_BASE": _BASE_COUPLING,
    "ACI_TECH": replace(
        _BASE_COUPLING,
        threshold_articulado=0.0010,
        threshold_empotrado=0.0026,
    ),
    "ACI_SEVERO": replace(
        _BASE_COUPLING,
        support_load_multipliers={
            "simple": 0.95,
            "continua": 1.05,
            "empotrada": 1.15,
        },
        threshold_articulado=0.0012,
        threshold_empotrado=0.0030,
    ),
    "ACI_QUIMICO": replace(
        _BASE_COUPLING,
        support_load_multipliers={
            "simple": 0.95,
            "continua": 1.05,
            "empotrada": 1.15,
        },
        threshold_articulado=0.0012,
        threshold_empotrado=0.0030,
    ),
}


def list_norm_presets() -> list[str]:
    return sorted(_PRESETS.keys())


def get_norm_preset(name: str) -> NormRules:
    key = name.strip().upper()
    if key not in _PRESETS:
        available = ", ".join(list_norm_presets())
        raise NormPresetError(f"Preset normativo '{name}' no existe. Disponibles: {available}")
    return _PRESETS[key]


def get_coupling_rules(name: str) -> CouplingRules:
    key = name.strip().upper()
    if key not in _COUPLING_PRESETS:
        available = ", ".join(list_norm_presets())
        raise NormPresetError(f"Preset normativo '{name}' no existe. Disponibles: {available}")
    return _COUPLING_PRESETS[key]
