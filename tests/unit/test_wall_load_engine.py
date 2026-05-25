from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.engines.load_engine import LoadCaseName, build_wall_load_envelope


def _base_input() -> WallInput:
    return WallInput(
        wall_type=WallType.LONGITUDINAL,
        wall_height_m=4.0,
        water_height_max_m=3.5,
        water_height_min_m=0.0,
        panel_length_m=6.0,
        thickness_m=0.25,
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


def test_load_envelope_has_all_expected_cases() -> None:
    env = build_wall_load_envelope(_base_input())
    names = {c.case for c in env.cases}
    assert names == {
        LoadCaseName.FULL,
        LoadCaseName.EMPTY,
        LoadCaseName.HIGH_GWT,
        LoadCaseName.LOW_GWT,
    }


def test_full_case_is_interior_dominant_in_base_profile() -> None:
    env = build_wall_load_envelope(_base_input())
    full_case = next(c for c in env.cases if c.case == LoadCaseName.FULL)
    assert full_case.p_base_in_kpa > full_case.p_base_out_kpa
    assert full_case.net_base_kpa > 0


def test_high_groundwater_case_can_reverse_pressure_sign() -> None:
    env = build_wall_load_envelope(_base_input())
    high_gwt = next(c for c in env.cases if c.case == LoadCaseName.HIGH_GWT)
    assert high_gwt.p_base_out_kpa > high_gwt.p_base_in_kpa
    assert high_gwt.net_base_kpa < 0


def test_envelope_uses_absolute_governing_demand() -> None:
    env = build_wall_load_envelope(_base_input())
    max_m = max(abs(c.m_base_knm_per_m) for c in env.cases) * 1.4
    max_v = max(abs(c.v_base_kn_per_m) for c in env.cases) * 1.4
    assert env.m_max_abs_knm_per_m == max_m
    assert env.v_max_abs_kn_per_m == max_v
    assert env.governing_m_combo.startswith("ULS_")
    assert env.governing_v_combo.startswith("ULS_")


def test_case_result_contains_net_force() -> None:
    env = build_wall_load_envelope(_base_input())
    assert all(isinstance(c.f_net_kn_per_m, float) for c in env.cases)
