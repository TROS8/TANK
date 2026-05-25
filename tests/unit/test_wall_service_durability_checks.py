from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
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


def test_service_ok_for_base_case() -> None:
    data = _base_input()
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    result = check_serviceability(data, des)
    assert result.ok
    assert result.crack_width_est_mm <= result.crack_width_limit_mm


def test_service_can_fail_due_to_crack_spacing_limit() -> None:
    data = _base_input()
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    # Force unrealistic spacing to trigger service failure independently.
    from wall.engines.design_engine import RebarProposal, WallDesignResult

    forced = WallDesignResult(
        as_vertical_req_mm2_per_m=des.as_vertical_req_mm2_per_m,
        as_horizontal_req_mm2_per_m=des.as_horizontal_req_mm2_per_m,
        vertical=RebarProposal(
            des.vertical.bar_diameter_mm, 0.24, des.vertical.as_prov_mm2_per_m_per_face
        ),
        horizontal=RebarProposal(
            des.horizontal.bar_diameter_mm, 0.24, des.horizontal.as_prov_mm2_per_m_per_face
        ),
        fs_vertical_service_mpa=des.fs_vertical_service_mpa,
        vu_kn_per_m=des.vu_kn_per_m,
        phi_vc_kn_per_m=des.phi_vc_kn_per_m,
        resistance_ok=True,
        messages=[],
    )
    result = check_serviceability(data, forced)
    assert not result.ok


def test_durability_fails_with_low_cover_for_chemical_exposure() -> None:
    data = _base_input()
    data = WallInput(
        **{
            **data.__dict__,
            "exposure": ExposureClass.CHEMICAL,
            "cover_inner_m": 0.04,
            "cover_outer_m": 0.04,
        }
    )
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    result = check_durability(data, des)
    assert not result.ok
    assert any("Recubrimiento" in m for m in result.messages)


def test_durability_fails_for_expansion_joint_without_waterstop() -> None:
    data = _base_input()
    data = WallInput(**{**data.__dict__, "joint_type": JointType.EXPANSION, "has_waterstop": False})
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    result = check_durability(data, des)
    assert not result.ok
    assert any("waterstop" in m.lower() for m in result.messages)


def test_service_uses_configurable_spacing_limit() -> None:
    base = _base_input()
    custom_norm = NormRules(
        service_crack_spacing_limit_m=0.30,
        service_crack_width_limit_normal_mm=0.40,
    )
    data = WallInput(**{**base.__dict__, "norm": custom_norm})
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    from wall.engines.design_engine import RebarProposal, WallDesignResult

    forced = WallDesignResult(
        as_vertical_req_mm2_per_m=des.as_vertical_req_mm2_per_m,
        as_horizontal_req_mm2_per_m=des.as_horizontal_req_mm2_per_m,
        vertical=RebarProposal(
            des.vertical.bar_diameter_mm, 0.24, des.vertical.as_prov_mm2_per_m_per_face
        ),
        horizontal=RebarProposal(
            des.horizontal.bar_diameter_mm, 0.24, des.horizontal.as_prov_mm2_per_m_per_face
        ),
        fs_vertical_service_mpa=des.fs_vertical_service_mpa,
        vu_kn_per_m=des.vu_kn_per_m,
        phi_vc_kn_per_m=des.phi_vc_kn_per_m,
        resistance_ok=True,
        messages=[],
    )
    result = check_serviceability(data, forced)
    assert result.ok


def test_service_can_fail_due_to_strict_crack_width_limit() -> None:
    base = _base_input()
    custom_norm = NormRules(service_crack_width_limit_normal_mm=0.01)
    data = WallInput(**{**base.__dict__, "norm": custom_norm})
    env = build_wall_load_envelope(data)
    des = design_wall_rebar(data, env)
    result = check_serviceability(data, des)
    assert not result.ok
    assert result.crack_width_est_mm > result.crack_width_limit_mm
