import json

from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope
from wall.reporting.report_builder import build_wall_technical_report
from wall.validation.rules import validate_wall_input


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


def test_report_builder_generates_json_with_expected_keys() -> None:
    data = _base_input()
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)

    report = build_wall_technical_report(data, validation, envelope, design, service, durability)
    payload = json.loads(report.to_json())

    assert "status_global" in payload
    assert "criteria" in payload
    assert "load_summary" in payload
    assert "design_summary" in payload
    assert "service_criteria" in payload
    assert "durability_criteria" in payload
    assert payload["criteria"]["entrada"] in {"Cumple", "No cumple"}


def test_report_global_status_changes_to_no_cumple_when_durability_fails() -> None:
    data = _base_input()
    data = WallInput(
        **{
            **data.__dict__,
            "exposure": ExposureClass.CHEMICAL,
            "cover_inner_m": 0.04,
            "cover_outer_m": 0.04,
        }
    )
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)

    report = build_wall_technical_report(data, validation, envelope, design, service, durability)
    payload = json.loads(report.to_json())
    assert payload["criteria"]["durabilidad"] == "No cumple"
    assert payload["status_global"] == "No cumple"
