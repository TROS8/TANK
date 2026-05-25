from core.project_report import build_project_report


def test_project_report_global_ok_when_all_modules_ok() -> None:
    wall = {
        "status_global": "Cumple",
        "design_summary": {"as_vertical_req_mm2_per_m": 1000, "as_horizontal_req_mm2_per_m": 500},
    }
    slab = {
        "status_global": "Cumple",
        "design_summary": {
            "bottom_x": {"as_req_mm2_per_m": 300},
            "bottom_y": {"as_req_mm2_per_m": 300},
        },
    }
    roof = {
        "status_global": "Cumple",
        "design_summary": {"top_x": {"as_req_mm2_per_m": 200}, "top_y": {"as_req_mm2_per_m": 200}},
    }
    beam = {
        "status_global": "Cumple",
        "design_summary": {"longitudinal_bottom": {"as_req_mm2": 300}},
    }
    interaction = {"norm_preset": "ACI_BASE", "coupling_applied": True}
    report = build_project_report(wall, slab, roof, beam, interaction_trace=interaction)
    assert report["status_global"] == "Cumple"
    assert report["steel_proxy"]["total_as_req_mm2_per_m"] == 2800
    assert "load_trace" in report
    assert len(report["load_trace"]["rows"]) == 4
    assert report["interaction_trace"]["coupling_applied"] is True
