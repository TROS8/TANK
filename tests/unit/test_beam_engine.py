from __future__ import annotations

from dataclasses import replace

from core.norm_catalog import get_norm_preset
from beam.domain.models import BeamInput, BeamType, SupportCondition
from beam.engines.load_engine import build_beam_load_envelope
from beam.engines.design_engine import design_beam_rebar
from beam.checks.checks import check_beam
from wall.domain.models import ExposureClass, JointType


def _input(support: SupportCondition = SupportCondition.CONTINUOUS) -> BeamInput:
    return BeamInput(
        beam_type=BeamType.TOP,
        span_m=6.0,
        section_b_m=0.30,
        section_h_m=0.50,
        f_c_mpa=28.0,
        fy_mpa=420.0,
        cover_top_m=0.05,
        cover_bottom_m=0.05,
        support_condition=support,
        exposure=ExposureClass.NORMAL,
        has_waterstop_at_joint=True,
        tie_to_wall=True,
        wall_line_load_kn_m=25.0,
        superimposed_line_load_kn_m=5.0,
        joint_type=JointType.CONSTRUCTION,
        norm=get_norm_preset("ACI_BASE"),
    )


def test_load_by_support_condition_changes_moment() -> None:
    s = build_beam_load_envelope(_input(SupportCondition.SIMPLE))
    c = build_beam_load_envelope(_input(SupportCondition.CONTINUOUS))
    e = build_beam_load_envelope(_input(SupportCondition.FIXED))
    assert s.m_max_abs_knm > c.m_max_abs_knm > e.m_max_abs_knm


def test_beam_design_generates_longitudinal_and_stirrups() -> None:
    data = _input()
    env = build_beam_load_envelope(data)
    des = design_beam_rebar(data, env)
    assert des.longitudinal_bottom.as_prov_mm2 >= des.longitudinal_bottom.as_req_mm2
    assert des.stirrups.spacing_m > 0


def test_beam_durability_fails_without_waterstop_on_expansion() -> None:
    data = BeamInput(
        **{
            **_input().__dict__,
            "has_waterstop_at_joint": False,
            "joint_type": JointType.EXPANSION,
            "exposure": ExposureClass.CHEMICAL,
        }
    )
    env = build_beam_load_envelope(data)
    des = design_beam_rebar(data, env)
    chk = check_beam(data, des)
    assert not chk.durability_ok


def test_beam_constructive_fails_when_stirrup_spacing_too_high() -> None:
    data = _input()
    env = build_beam_load_envelope(data)
    des = design_beam_rebar(data, env)
    forced = replace(des, stirrups=replace(des.stirrups, spacing_m=0.25))
    chk = check_beam(data, forced)
    assert not chk.constructive_ok
