from pathlib import Path

from core.project_pdf_exporter import export_project_report_pdf


def test_project_pdf_exporter_generates_file_with_interaction_trace(tmp_path: Path) -> None:
    report = {
        "status_global": "Cumple",
        "criteria": {"muro": "Cumple", "losa": "Cumple", "tapa": "Cumple", "viga": "Cumple"},
        "steel_proxy": {
            "wall_as_req_mm2_per_m": 1000.0,
            "slab_as_req_mm2_per_m": 600.0,
            "roof_as_req_mm2_per_m": 400.0,
            "beam_as_req_mm2": 300.0,
            "total_as_req_mm2_per_m": 2300.0,
        },
        "schedule": {
            "totals": {
                "weight_total_kg": 123.4,
                "by_element_kg": {"muro": 70.0, "losa": 30.0, "tapa": 23.4},
                "by_diameter_kg": {"8": 12.0, "12": 111.4},
            },
            "items": [
                {
                    "item_id": "M-1",
                    "element": "muro",
                    "diameter_mm": 12,
                    "spacing_m": 0.15,
                    "weight_total_kg": 10.0,
                }
            ],
        },
        "interaction_trace": {
            "norm_preset": "ACI_BASE",
            "wall_top_support_initial": "libre",
            "wall_top_support_effective": "articulado",
            "beam_wall_line_load_input": 0.0,
            "beam_wall_line_load_effective": 41.2,
            "coupling_applied": True,
            "beam_coupling": {
                "mode": "auto_from_wall",
                "beam_type_base_factor": 0.55,
                "support_load_multiplier": 1.0,
                "effective_factor": 0.55,
            },
            "support_coupling": {
                "effective_stiffness_index": 0.0017,
                "threshold_articulado": 0.0011,
                "threshold_empotrado": 0.0028,
            },
        },
    }
    out = tmp_path / "project_report.pdf"
    result = export_project_report_pdf(report, out)
    assert result.exists()
    assert result.stat().st_size > 0
