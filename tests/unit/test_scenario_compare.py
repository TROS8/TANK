from core.scenario_compare import build_scenario_comparison


def test_scenario_comparison_outputs_rows_and_insights() -> None:
    base = {
        "status_global": "Cumple",
        "steel_proxy": {"total_as_req_mm2_per_m": 1000.0},
        "schedule": {"totals": {"weight_total_kg": 200.0}},
        "modules": {
            "wall": {"load_summary": {"m_max_abs_knm_per_m": 100.0, "v_max_abs_kn_per_m": 50.0}}
        },
    }
    tech = {
        "status_global": "Cumple",
        "steel_proxy": {"total_as_req_mm2_per_m": 1100.0},
        "schedule": {"totals": {"weight_total_kg": 230.0}},
        "modules": {
            "wall": {"load_summary": {"m_max_abs_knm_per_m": 108.0, "v_max_abs_kn_per_m": 52.0}}
        },
    }
    cmp = build_scenario_comparison({"ACI_BASE": base, "ACI_TECH": tech})
    assert len(cmp["rows"]) == 2
    assert "insights" in cmp
