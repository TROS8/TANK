import json
from pathlib import Path

import pytest

from core.norm_catalog import get_norm_preset
from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
from wall.domain.models import ExposureClass, JointType, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope
from wall.reporting.report_builder import build_wall_technical_report
from wall.validation.rules import validate_wall_input


def _load_fixture() -> list[dict]:
    p = Path("tests/fixtures/wall_cases_regression.json")
    payload = json.loads(p.read_text(encoding="utf-8"))
    return payload["cases"]


def _to_input(case: dict) -> WallInput:
    i = case["input"]
    return WallInput(
        wall_type=WallType(i["wall_type"]),
        wall_height_m=i["wall_height_m"],
        water_height_max_m=i["water_height_max_m"],
        water_height_min_m=i["water_height_min_m"],
        panel_length_m=i["panel_length_m"],
        thickness_m=i["thickness_m"],
        top_support=TopSupport(i["top_support"]),
        f_c_mpa=i["f_c_mpa"],
        fy_mpa=i["fy_mpa"],
        cover_inner_m=i["cover_inner_m"],
        cover_outer_m=i["cover_outer_m"],
        has_lateral_fill=i["has_lateral_fill"],
        has_surcharge=i["has_surcharge"],
        surcharge_kpa=i["surcharge_kpa"],
        ext_groundwater_height_m=i["ext_groundwater_height_m"],
        joint_spacing_m=i["joint_spacing_m"],
        joint_type=JointType(i["joint_type"]),
        has_waterstop=i["has_waterstop"],
        exposure=ExposureClass(i["exposure"]),
        norm=get_norm_preset(case["norm_preset"]),
    )


@pytest.mark.parametrize("case", _load_fixture(), ids=lambda c: c["id"])
def test_regression_cases(case: dict) -> None:
    data = _to_input(case)
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)
    report = build_wall_technical_report(
        data, validation, envelope, design, service, durability
    ).data

    exp = case["expected"]
    assert report["status_global"] == exp["status_global"]
    assert report["criteria"] == exp["criteria"]
    assert report["load_summary"]["m_max_abs_knm_per_m"] == pytest.approx(
        exp["m_max_abs_knm_per_m"], rel=1e-8
    )
    assert report["load_summary"]["v_max_abs_kn_per_m"] == pytest.approx(
        exp["v_max_abs_kn_per_m"], rel=1e-8
    )
    assert report["design_summary"]["as_vertical_req_mm2_per_m"] == pytest.approx(
        exp["as_vertical_req_mm2_per_m"], rel=1e-8
    )
    assert report["design_summary"]["as_horizontal_req_mm2_per_m"] == pytest.approx(
        exp["as_horizontal_req_mm2_per_m"], rel=1e-8
    )
