from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class WallType(str, Enum):
    LONGITUDINAL = "longitudinal"
    TRANSVERSAL = "transversal"


class TopSupport(str, Enum):
    FREE = "libre"
    FIXED = "empotrado"
    PINNED = "articulado"


class JointType(str, Enum):
    CONSTRUCTION = "construccion"
    EXPANSION = "expansion"


class ExposureClass(str, Enum):
    NORMAL = "normal"
    SULFATES = "sulfatos"
    CHEMICAL = "quimica"


@dataclass(frozen=True)
class NormRules:
    code_name: str = "BASE-ACI"
    analysis_mode: str = "mvp"
    min_wall_thickness_m: float = 0.20
    min_cover_normal_m: float = 0.040
    min_cover_sulfates_m: float = 0.050
    min_cover_chemical_m: float = 0.060
    max_spacing_m: float = 0.25
    service_crack_spacing_limit_m: float = 0.20
    service_crack_width_limit_normal_mm: float = 0.20
    service_crack_width_limit_sulfates_mm: float = 0.15
    service_crack_width_limit_chemical_mm: float = 0.10
    service_crack_k_factor: float = 0.75
    steel_modulus_mpa: float = 200000.0
    service_max_rho_vertical: float = 0.015
    service_max_steel_stress_mpa: float = 450.0
    min_rho_vertical: float = 0.0025
    min_rho_horizontal: float = 0.0020
    phi_flexure: float = 0.90
    phi_shear: float = 0.75
    gamma_water_kn_m3: float = 9.81
    gamma_soil_kn_m3: float = 18.0
    ka_soil: float = 0.33
    wall_moment_factor: float = 1.0
    wall_shear_factor: float = 1.0
    slab_moment_factor: float = 1.0
    slab_shear_factor: float = 1.0
    roof_moment_factor: float = 1.0
    roof_shear_factor: float = 1.0
    hook_multiplier_d: float = 12.0
    lap_multiplier_d: float = 40.0
    development_multiplier_d: float = 35.0
    min_hook_m: float = 0.06
    min_lap_m: float = 0.30
    min_development_m: float = 0.25
    beam_stirrup_confinement_spacing_max_m: float = 0.15
    available_bar_diameters_mm: tuple[int, ...] = (8, 10, 12, 16, 20, 25)
    require_waterstop_on_expansion_joint: bool = True


@dataclass(frozen=True)
class WallInput:
    wall_type: WallType
    wall_height_m: float
    water_height_max_m: float
    water_height_min_m: float
    panel_length_m: float
    thickness_m: float
    top_support: TopSupport
    f_c_mpa: float
    fy_mpa: float
    cover_inner_m: float
    cover_outer_m: float
    has_lateral_fill: bool
    has_surcharge: bool
    surcharge_kpa: float
    ext_groundwater_height_m: float
    joint_spacing_m: float
    joint_type: JointType
    has_waterstop: bool
    exposure: ExposureClass
    ka_soil_override: float | None = None
    gamma_soil_dry_kn_m3_override: float | None = None
    gamma_soil_sat_kn_m3_override: float | None = None
    service_crack_width_limit_mm_override: float | None = None
    service_max_steel_stress_mpa_override: float | None = None
    norm: NormRules = NormRules()
