from pathlib import Path

from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
from wall.domain.models import ExposureClass, JointType, NormRules, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope
from wall.reporting.pdf_exporter import export_wall_report_pdf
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


def test_pdf_exporter_generates_non_empty_file(tmp_path: Path) -> None:
    data = _base_input()
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)
    report = build_wall_technical_report(data, validation, envelope, design, service, durability)

    out = tmp_path / "wall_report.pdf"
    result = export_wall_report_pdf(report, out)
    assert result.exists()
    assert result.stat().st_size > 0
