from __future__ import annotations

from dataclasses import dataclass

from roof.domain.models import RoofInput


@dataclass(frozen=True)
class RoofLoadResult:
    governing_m_combo: str
    governing_v_combo: str
    q_dead_kpa: float
    q_live_kpa: float
    q_total_kpa: float
    mx_knm_per_m: float
    my_knm_per_m: float
    vu_x_kn_per_m: float
    vu_y_kn_per_m: float
    uls_combinations: list[dict]
    sls_combinations: list[dict]


def build_roof_loads(data: RoofInput) -> RoofLoadResult:
    g_conc = 24.0
    q_dead = g_conc * data.thickness_m + data.superimposed_dead_kpa
    q_live = data.live_load_kpa
    q = q_dead + q_live
    mcoef = 1.0 / 12.0 if data.support_fixed else 1.0 / 8.0
    vcoef = 3.0 / 8.0 if data.support_fixed else 1.0 / 2.0
    mx_sls = q * (data.span_x_m**2) * mcoef * data.norm.roof_moment_factor
    my_sls = q * (data.span_y_m**2) * mcoef * data.norm.roof_moment_factor
    vx_sls = q * data.span_x_m * vcoef * data.norm.roof_shear_factor
    vy_sls = q * data.span_y_m * vcoef * data.norm.roof_shear_factor

    uls_fac = 1.4
    mx = mx_sls * uls_fac
    my = my_sls * uls_fac
    vx = vx_sls * uls_fac
    vy = vy_sls * uls_fac

    uls = [
        {
            "combo": "ULS_roof",
            "factor": uls_fac,
            "mx_knm_per_m": mx,
            "my_knm_per_m": my,
            "vu_x_kn_per_m": vx,
            "vu_y_kn_per_m": vy,
        }
    ]
    sls = [
        {
            "combo": "SLS_roof",
            "factor": 1.0,
            "mx_knm_per_m": mx_sls,
            "my_knm_per_m": my_sls,
            "vu_x_kn_per_m": vx_sls,
            "vu_y_kn_per_m": vy_sls,
        }
    ]
    return RoofLoadResult(
        governing_m_combo="ULS_roof",
        governing_v_combo="ULS_roof",
        q_dead_kpa=q_dead,
        q_live_kpa=q_live,
        q_total_kpa=q,
        mx_knm_per_m=mx,
        my_knm_per_m=my,
        vu_x_kn_per_m=vx,
        vu_y_kn_per_m=vy,
        uls_combinations=uls,
        sls_combinations=sls,
    )
