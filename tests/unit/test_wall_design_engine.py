from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope


def _base_input() -> WallInput:
    return WallInput(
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
        norm=NormRules(),
    )


def test_design_produces_positive_required_steel() -> None:
    data = _base_input()
    env = build_wall_load_envelope(data)
    result = design_wall_rebar(data, env)
    assert result.as_vertical_req_mm2_per_m > 0
    assert result.as_horizontal_req_mm2_per_m > 0
    assert result.as_vertical_req_mm2_per_m != float("inf")


def test_design_respects_max_spacing() -> None:
    data = _base_input()
    env = build_wall_load_envelope(data)
    result = design_wall_rebar(data, env)
    assert result.vertical.spacing_m <= data.norm.max_spacing_m
    assert result.horizontal.spacing_m <= data.norm.max_spacing_m


def test_provided_steel_covers_required_when_resistance_ok() -> None:
    data = _base_input()
    env = build_wall_load_envelope(data)
    result = design_wall_rebar(data, env)
    if result.resistance_ok:
        assert (
            result.vertical.as_prov_mm2_per_m_per_face * 2.0
        ) >= result.as_vertical_req_mm2_per_m
        assert (
            result.horizontal.as_prov_mm2_per_m_per_face * 2.0
        ) >= result.as_horizontal_req_mm2_per_m


def test_high_demand_case_can_flag_non_feasible_preliminary_section() -> None:
    data = _base_input()
    data = WallInput(
        **{
            **data.__dict__,
            "wall_height_m": 8.0,
            "water_height_max_m": 7.8,
            "thickness_m": 0.20,
            "cover_inner_m": 0.06,
        }
    )
    env = build_wall_load_envelope(data)
    result = design_wall_rebar(data, env)
    if result.as_vertical_req_mm2_per_m == float("inf"):
        assert not result.resistance_ok
