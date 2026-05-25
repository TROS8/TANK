from __future__ import annotations

from dataclasses import dataclass

from slab.domain.models import SlabInput


@dataclass(frozen=True)
class SlabLoadResult:
    governing_m_combo: str
    governing_v_combo: str
    q_water_kpa: float
    q_selfweight_kpa: float
    q_subgrade_kpa: float
    q_net_kpa: float
    mx_knm_per_m: float
    my_knm_per_m: float
    vu_x_kn_per_m: float
    vu_y_kn_per_m: float
    uls_combinations: list[dict]
    sls_combinations: list[dict]


def build_slab_loads(data: SlabInput) -> SlabLoadResult:
    g_conc = 24.0  # kN/m3
    q_water = data.norm.gamma_water_kn_m3 * data.water_height_m
    q_self = g_conc * data.thickness_m
    q_upward = data.subgrade_kpa
    q_net = q_water + q_self - q_upward

    # Simply supported plate strip approximation per meter
    mx_sls = q_net * (data.span_x_m**2) / 8.0 * data.norm.slab_moment_factor
    my_sls = q_net * (data.span_y_m**2) / 8.0 * data.norm.slab_moment_factor
    vu_x_sls = q_net * data.span_x_m / 2.0 * data.norm.slab_shear_factor
    vu_y_sls = q_net * data.span_y_m / 2.0 * data.norm.slab_shear_factor

    uls_fac = 1.4
    mx = mx_sls * uls_fac
    my = my_sls * uls_fac
    vu_x = vu_x_sls * uls_fac
    vu_y = vu_y_sls * uls_fac

    uls = [
        {
            "combo": "ULS_slab",
            "factor": uls_fac,
            "mx_knm_per_m": mx,
            "my_knm_per_m": my,
            "vu_x_kn_per_m": vu_x,
            "vu_y_kn_per_m": vu_y,
        }
    ]
    sls = [
        {
            "combo": "SLS_slab",
            "factor": 1.0,
            "mx_knm_per_m": mx_sls,
            "my_knm_per_m": my_sls,
            "vu_x_kn_per_m": vu_x_sls,
            "vu_y_kn_per_m": vu_y_sls,
        }
    ]
    return SlabLoadResult(
        governing_m_combo="ULS_slab",
        governing_v_combo="ULS_slab",
        q_water_kpa=q_water,
        q_selfweight_kpa=q_self,
        q_subgrade_kpa=q_upward,
        q_net_kpa=q_net,
        mx_knm_per_m=mx,
        my_knm_per_m=my,
        vu_x_kn_per_m=vu_x,
        vu_y_kn_per_m=vu_y,
        uls_combinations=uls,
        sls_combinations=sls,
    )
