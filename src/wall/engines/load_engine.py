from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from wall.domain.models import TopSupport, WallInput


class LoadCaseName(str, Enum):
    FULL = "lleno"
    EMPTY = "vacio"
    HIGH_GWT = "freatico_alto"
    LOW_GWT = "freatico_bajo"


@dataclass(frozen=True)
class LoadCaseResult:
    case: LoadCaseName
    p_base_in_kpa: float
    p_base_out_kpa: float
    net_base_kpa: float
    f_net_kn_per_m: float
    m_base_knm_per_m: float
    v_base_kn_per_m: float


@dataclass(frozen=True)
class LoadEnvelope:
    cases: list[LoadCaseResult]
    uls_combinations: list[dict]
    sls_combinations: list[dict]
    governing_m_combo: str
    governing_v_combo: str
    governing_m_case: LoadCaseName
    governing_v_case: LoadCaseName
    m_max_abs_knm_per_m: float
    v_max_abs_kn_per_m: float


def _support_factors(top_support: TopSupport) -> tuple[float, float]:
    # Approximate coefficients for triangular pressure with fixed base and:
    # free top: cantilever, pinned top: partial restraint, fixed top: strong restraint.
    if top_support == TopSupport.FIXED:
        return (1.0 / 24.0, 3.0 / 8.0)
    if top_support == TopSupport.PINNED:
        return (1.0 / 12.0, 1.0 / 3.0)
    return (1.0 / 6.0, 1.0 / 2.0)


def _triangular_resultants(
    net_base_kpa: float, h_m: float, top_support: TopSupport
) -> tuple[float, float]:
    m_coeff, v_coeff = _support_factors(top_support)
    m = net_base_kpa * (h_m**2) * m_coeff
    v = net_base_kpa * h_m * v_coeff
    return (m, v)


def _ext_water_height_for_case(data: WallInput, case: LoadCaseName) -> float:
    if case == LoadCaseName.HIGH_GWT:
        return data.wall_height_m
    if case == LoadCaseName.LOW_GWT:
        return 0.0
    return data.ext_groundwater_height_m


def _in_water_height_for_case(data: WallInput, case: LoadCaseName) -> float:
    if case in {LoadCaseName.EMPTY, LoadCaseName.HIGH_GWT}:
        return data.water_height_min_m
    if case == LoadCaseName.LOW_GWT:
        return data.water_height_max_m
    return data.water_height_max_m


def _soil_height_for_case(data: WallInput, ext_water_h_m: float) -> float:
    if not data.has_lateral_fill:
        return 0.0
    return max(0.0, data.wall_height_m - ext_water_h_m)


def _case_pressures(data: WallInput, case: LoadCaseName) -> tuple[float, float, float]:
    g_w = data.norm.gamma_water_kn_m3
    g_dry = data.gamma_soil_dry_kn_m3_override or data.norm.gamma_soil_kn_m3
    g_sat = data.gamma_soil_sat_kn_m3_override or (g_dry + 2.0)
    g_sub = max(0.0, g_sat - g_w)
    ka = data.ka_soil_override or data.norm.ka_soil
    advanced_soil = (
        data.gamma_soil_dry_kn_m3_override is not None
        or data.gamma_soil_sat_kn_m3_override is not None
    )

    in_h = _in_water_height_for_case(data, case)
    ext_w_h = _ext_water_height_for_case(data, case)
    soil_h = _soil_height_for_case(data, ext_w_h)
    sat_h = ext_w_h if data.has_lateral_fill else 0.0

    p_in_base = g_w * in_h
    p_out_water = g_w * ext_w_h
    # Keep historical baseline behavior unless user explicitly enables geotechnical gamma overrides.
    p_out_soil = ka * g_dry * soil_h if not advanced_soil else ka * (g_dry * soil_h + g_sub * sat_h)
    p_out_surcharge = data.surcharge_kpa * ka if data.has_surcharge else 0.0
    p_out_base = p_out_water + p_out_soil + p_out_surcharge

    net_base = p_in_base - p_out_base
    return p_in_base, p_out_base, net_base


def _triangular_force_and_moment(p_base_kpa: float, h_m: float, z0_m: float) -> tuple[float, float]:
    """
    Triangular pressure block over height h_m with zero pressure at top of the block and p_base_kpa at its base.
    z0_m is the elevation (from wall base) where the block starts.
    """
    if h_m <= 0 or p_base_kpa == 0:
        return 0.0, 0.0
    force = 0.5 * p_base_kpa * h_m  # kN/m
    z_res = z0_m + (h_m / 3.0)
    moment = force * z_res  # kN*m/m
    return force, moment


def _rectangular_force_and_moment(p_kpa: float, h_m: float, z0_m: float) -> tuple[float, float]:
    if h_m <= 0 or p_kpa == 0:
        return 0.0, 0.0
    force = p_kpa * h_m  # kN/m
    z_res = z0_m + (h_m / 2.0)
    moment = force * z_res
    return force, moment


def _case_resultants(data: WallInput, case: LoadCaseName) -> tuple[float, float]:
    """
    Returns net horizontal force and base moment per meter:
    positive => interior-to-exterior action.
    """
    g_w = data.norm.gamma_water_kn_m3
    g_dry = data.gamma_soil_dry_kn_m3_override or data.norm.gamma_soil_kn_m3
    g_sat = data.gamma_soil_sat_kn_m3_override or (g_dry + 2.0)
    g_sub = max(0.0, g_sat - g_w)
    ka = data.ka_soil_override or data.norm.ka_soil
    advanced_soil = (
        data.gamma_soil_dry_kn_m3_override is not None
        or data.gamma_soil_sat_kn_m3_override is not None
    )

    in_h = _in_water_height_for_case(data, case)
    ext_w_h = _ext_water_height_for_case(data, case)
    soil_h = _soil_height_for_case(data, ext_w_h)
    sat_h = ext_w_h if data.has_lateral_fill else 0.0

    # Interior hydrostatic (triangular from base to in_h)
    f_in, m_in = _triangular_force_and_moment(g_w * in_h, in_h, 0.0)

    # Exterior hydrostatic (triangular from base to ext_w_h)
    f_out_w, m_out_w = _triangular_force_and_moment(g_w * ext_w_h, ext_w_h, 0.0)

    # Exterior soil:
    # - baseline mode: historical dry block only (stability/regression compatibility).
    # - advanced mode: dry + submerged effective block (enabled by gamma overrides).
    p_soil_dry_base = ka * g_dry * soil_h
    f_out_s_dry, m_out_s_dry = _triangular_force_and_moment(p_soil_dry_base, soil_h, ext_w_h)
    if advanced_soil:
        p_soil_sat_base = ka * g_sub * sat_h
        f_out_s_sat, m_out_s_sat = _triangular_force_and_moment(p_soil_sat_base, sat_h, 0.0)
    else:
        f_out_s_sat, m_out_s_sat = 0.0, 0.0

    # Exterior surcharge over soil block (uniform)
    p_sur = data.surcharge_kpa * ka if data.has_surcharge else 0.0
    f_out_q, m_out_q = _rectangular_force_and_moment(p_sur, soil_h, ext_w_h)

    f_net = f_in - (f_out_w + f_out_s_dry + f_out_s_sat + f_out_q)
    m_net = m_in - (m_out_w + m_out_s_dry + m_out_s_sat + m_out_q)
    return f_net, m_net


def build_wall_load_envelope(data: WallInput) -> LoadEnvelope:
    cases = [LoadCaseName.FULL, LoadCaseName.EMPTY, LoadCaseName.HIGH_GWT, LoadCaseName.LOW_GWT]
    case_results: list[LoadCaseResult] = []

    for case in cases:
        p_in, p_out, net = _case_pressures(data, case)
        f_net, m_net = _case_resultants(data, case)
        # Apply support-condition factors coherently to both M and V.
        m_eq_support, v_eq_support = _triangular_resultants(
            net_base_kpa=net, h_m=data.wall_height_m, top_support=data.top_support
        )
        m_eq_cant, v_eq_cant = _triangular_resultants(
            net_base_kpa=net, h_m=data.wall_height_m, top_support=TopSupport.FREE
        )
        m_factor = (m_eq_support / m_eq_cant) if m_eq_cant != 0 else 1.0
        v_factor = (v_eq_support / v_eq_cant) if v_eq_cant != 0 else 1.0
        m = m_net * m_factor * data.norm.wall_moment_factor
        v = f_net * v_factor * data.norm.wall_shear_factor
        case_results.append(
            LoadCaseResult(
                case=case,
                p_base_in_kpa=p_in,
                p_base_out_kpa=p_out,
                net_base_kpa=net,
                f_net_kn_per_m=f_net,
                m_base_knm_per_m=m,
                v_base_kn_per_m=v,
            )
        )

    uls: list[dict] = []
    sls: list[dict] = []
    for c in case_results:
        uls.append(
            {
                "combo": f"ULS_{c.case.value}",
                "case": c.case.value,
                "factor": 1.4,
                "m_knm_per_m": 1.4 * c.m_base_knm_per_m,
                "v_kn_per_m": 1.4 * c.v_base_kn_per_m,
            }
        )
        sls.append(
            {
                "combo": f"SLS_{c.case.value}",
                "case": c.case.value,
                "factor": 1.0,
                "m_knm_per_m": c.m_base_knm_per_m,
                "v_kn_per_m": c.v_base_kn_per_m,
            }
        )

    gov_m_uls = max(uls, key=lambda x: abs(x["m_knm_per_m"]))
    gov_v_uls = max(uls, key=lambda x: abs(x["v_kn_per_m"]))
    gov_m = max(case_results, key=lambda c: abs(c.m_base_knm_per_m))
    gov_v = max(case_results, key=lambda c: abs(c.v_base_kn_per_m))
    return LoadEnvelope(
        cases=case_results,
        uls_combinations=uls,
        sls_combinations=sls,
        governing_m_combo=str(gov_m_uls["combo"]),
        governing_v_combo=str(gov_v_uls["combo"]),
        governing_m_case=gov_m.case,
        governing_v_case=gov_v.case,
        m_max_abs_knm_per_m=abs(gov_m_uls["m_knm_per_m"]),
        v_max_abs_kn_per_m=abs(gov_v_uls["v_kn_per_m"]),
    )
