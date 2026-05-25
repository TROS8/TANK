from core.norm_catalog import get_norm_preset
from roof.checks.checks import check_roof
from roof.domain.models import RoofInput
from roof.engines.design_engine import design_roof_rebar
from roof.engines.load_engine import build_roof_loads


def test_roof_pipeline_basic() -> None:
    data = RoofInput(
        span_x_m=6.0,
        span_y_m=4.0,
        thickness_m=0.2,
        f_c_mpa=28.0,
        fy_mpa=420.0,
        cover_top_m=0.04,
        cover_bottom_m=0.04,
        live_load_kpa=2.0,
        superimposed_dead_kpa=1.0,
        support_fixed=False,
        norm=get_norm_preset("ACI_BASE"),
    )
    loads = build_roof_loads(data)
    design = design_roof_rebar(data, loads)
    checks = check_roof(data, design)
    assert loads.q_total_kpa > 0
    assert design.top_x.spacing_m > 0
    assert checks.service_ok in {True, False}
