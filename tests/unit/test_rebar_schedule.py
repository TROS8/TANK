from core.rebar_schedule import build_project_schedule


def test_schedule_builds_items_and_totals() -> None:
    project = {
        "modules": {
            "wall": {
                "input_summary": {"panel_length_m": 6.0, "wall_height_m": 4.0},
                "design_summary": {
                    "vertical_per_face": {"bar_diameter_mm": 10, "spacing_m": 0.2},
                    "horizontal_per_face": {"bar_diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "slab": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0},
                "design_summary": {
                    "bottom_x": {"diameter_mm": 10, "spacing_m": 0.2},
                    "bottom_y": {"diameter_mm": 10, "spacing_m": 0.2},
                },
            },
            "roof": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0},
                "design_summary": {
                    "top_x": {"diameter_mm": 8, "spacing_m": 0.2},
                    "top_y": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "beam": {
                "input_summary": {"span_m": 6.0, "section_b_m": 0.3, "section_h_m": 0.5},
                "design_summary": {
                    "longitudinal_top": {"diameter_mm": 12, "bars": 4},
                    "longitudinal_bottom": {"diameter_mm": 12, "bars": 4},
                    "stirrups": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
        }
    }
    sch = build_project_schedule(project)
    assert len(sch["items"]) >= 10
    assert sch["totals"]["weight_total_kg"] > 0
    first = sch["items"][0]
    assert "constructive_length_m" in first
    assert first["constructive_length_m"] >= first["length_m"]
