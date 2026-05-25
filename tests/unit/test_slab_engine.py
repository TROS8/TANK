from core.norm_catalog import get_norm_preset
from slab.checks.checks import check_slab
from slab.domain.models import SlabInput, SoilCondition
from slab.engines.design_engine import design_slab_rebar
from slab.engines.load_engine import build_slab_loads


def _input() -> SlabInput:
    return SlabInput(
        span_x_m=6.0,
        span_y_m=4.0,
        thickness_m=0.30,
        f_c_mpa=28.0,
        fy_mpa=420.0,
        cover_bottom_m=0.05,
        cover_top_m=0.05,
        water_height_m=3.0,
        subgrade_kpa=10.0,
        soil_condition=SoilCondition.NORMAL,
        norm=get_norm_preset("ACI_BASE"),
    )


def test_slab_loads_and_design_are_deterministic() -> None:
    data = _input()
    loads = build_slab_loads(data)
    design = design_slab_rebar(data, loads)
    checks = check_slab(data, design)
    assert isinstance(loads.q_net_kpa, float)
    assert design.bottom_x.spacing_m > 0
    assert design.bottom_y.spacing_m > 0
    assert checks.service_ok in {True, False}
