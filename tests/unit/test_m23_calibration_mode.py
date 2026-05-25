from core.norm_catalog import get_norm_preset
from wall.domain.models import ExposureClass, JointType, TopSupport, WallInput, WallType
from wall.engines.load_engine import build_wall_load_envelope


def test_tech_mode_increases_wall_demands_vs_base() -> None:
    base = WallInput(
        wall_type=WallType.LONGITUDINAL,
        wall_height_m=4.0,
        water_height_max_m=3.8,
        water_height_min_m=0.0,
        panel_length_m=6.0,
        thickness_m=0.30,
        top_support=TopSupport.FREE,
        f_c_mpa=28.0,
        fy_mpa=420.0,
        cover_inner_m=0.05,
        cover_outer_m=0.05,
        has_lateral_fill=True,
        has_surcharge=False,
        surcharge_kpa=0.0,
        ext_groundwater_height_m=1.0,
        joint_spacing_m=4.0,
        joint_type=JointType.CONSTRUCTION,
        has_waterstop=True,
        exposure=ExposureClass.NORMAL,
        norm=get_norm_preset("ACI_BASE"),
    )
    tech = WallInput(**{**base.__dict__, "norm": get_norm_preset("ACI_TECH")})
    e_base = build_wall_load_envelope(base)
    e_tech = build_wall_load_envelope(tech)
    assert e_tech.m_max_abs_knm_per_m > e_base.m_max_abs_knm_per_m
    assert e_tech.v_max_abs_kn_per_m > e_base.v_max_abs_kn_per_m
