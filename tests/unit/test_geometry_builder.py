from __future__ import annotations

from core.geometry_builder import build_project_geometry


def test_geometry_builder_outputs_concrete_rebars_legend_dimensions() -> None:
    project = {
        "modules": {
            "wall": {
                "input_summary": {"panel_length_m": 6.0, "wall_height_m": 4.0, "thickness_m": 0.3},
                "design_summary": {
                    "vertical_per_face": {"bar_diameter_mm": 10, "spacing_m": 0.2},
                    "horizontal_per_face": {"bar_diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "slab": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.3},
                "design_summary": {
                    "bottom_x": {"diameter_mm": 10, "spacing_m": 0.2},
                    "bottom_y": {"diameter_mm": 10, "spacing_m": 0.2},
                },
            },
            "roof": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.2},
                "design_summary": {
                    "top_x": {"diameter_mm": 8, "spacing_m": 0.2},
                    "top_y": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "beam": {
                "input_summary": {
                    "beam_type": "coronacion",
                    "span_m": 6.0,
                    "section_b_m": 0.3,
                    "section_h_m": 0.5,
                },
                "design_summary": {
                    "longitudinal_top": {"diameter_mm": 12, "bars": 4},
                    "longitudinal_bottom": {"diameter_mm": 12, "bars": 4},
                    "stirrups": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
        }
    }
    g = build_project_geometry(project)
    assert "concrete" in g
    assert "rebars" in g
    assert "legend" in g
    assert "dimensions" in g
    assert len(g["rebars"]) >= 9


def test_geometry_builder_integrates_beam_inside_tank_for_all_types() -> None:
    def _project(beam_type: str) -> dict:
        return {
            "modules": {
                "wall": {
                    "input_summary": {"panel_length_m": 6.0, "wall_height_m": 4.0, "thickness_m": 0.3},
                    "design_summary": {
                        "vertical_per_face": {"bar_diameter_mm": 10, "spacing_m": 0.2},
                        "horizontal_per_face": {"bar_diameter_mm": 8, "spacing_m": 0.2},
                    },
                },
                "slab": {
                    "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.3},
                    "design_summary": {
                        "bottom_x": {"diameter_mm": 10, "spacing_m": 0.2},
                        "bottom_y": {"diameter_mm": 10, "spacing_m": 0.2},
                    },
                },
                "roof": {
                    "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.2},
                    "design_summary": {
                        "top_x": {"diameter_mm": 8, "spacing_m": 0.2},
                        "top_y": {"diameter_mm": 8, "spacing_m": 0.2},
                    },
                },
                "beam": {
                    "input_summary": {
                        "beam_type": beam_type,
                        "span_m": 6.0,
                        "section_b_m": 0.3,
                        "section_h_m": 0.5,
                    },
                    "design_summary": {
                        "longitudinal_top": {"diameter_mm": 12, "bars": 4},
                        "longitudinal_bottom": {"diameter_mm": 12, "bars": 4},
                        "stirrups": {"diameter_mm": 8, "spacing_m": 0.2},
                    },
                },
            }
        }

    g_top = build_project_geometry(_project("coronacion"))
    g_mid = build_project_geometry(_project("intermedia"))
    g_bot = build_project_geometry(_project("basal"))

    b_top = next(c for c in g_top["concrete"] if c["part_id"] == "beam")
    b_mid = next(c for c in g_mid["concrete"] if c["part_id"] == "beam")
    b_bot = next(c for c in g_bot["concrete"] if c["part_id"] == "beam")
    shell = next(c for c in g_top["concrete"] if c["part_id"] == "tank_shell")
    slab = next(c for c in g_top["concrete"] if c["part_id"] == "slab")

    l_ext, b_ext, h_wall = shell["dims_m"]
    t_slab = slab["dims_m"][2]

    for b in (b_top, b_mid, b_bot):
        bx, by, bz = b["origin_m"]
        bl, bw, bh = b["dims_m"]
        assert 0.0 <= bx <= l_ext - bl + 1e-9
        assert 0.0 <= by <= b_ext - bw + 1e-9
        assert t_slab <= bz <= t_slab + h_wall - bh + 1e-9

    assert b_top["origin_m"][2] > b_mid["origin_m"][2] > b_bot["origin_m"][2]


def test_geometry_builder_accepts_enum_like_beam_type_strings() -> None:
    project = {
        "modules": {
            "wall": {
                "input_summary": {"panel_length_m": 6.0, "wall_height_m": 4.0, "thickness_m": 0.3},
                "design_summary": {
                    "vertical_per_face": {"bar_diameter_mm": 10, "spacing_m": 0.2},
                    "horizontal_per_face": {"bar_diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "slab": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.3},
                "design_summary": {
                    "bottom_x": {"diameter_mm": 10, "spacing_m": 0.2},
                    "bottom_y": {"diameter_mm": 10, "spacing_m": 0.2},
                },
            },
            "roof": {
                "input_summary": {"span_x_m": 6.0, "span_y_m": 4.0, "thickness_m": 0.2},
                "design_summary": {
                    "top_x": {"diameter_mm": 8, "spacing_m": 0.2},
                    "top_y": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
            "beam": {
                "input_summary": {
                    "beam_type": "BeamType.MID",
                    "span_m": 6.0,
                    "section_b_m": 0.3,
                    "section_h_m": 0.5,
                },
                "design_summary": {
                    "longitudinal_top": {"diameter_mm": 12, "bars": 4},
                    "longitudinal_bottom": {"diameter_mm": 12, "bars": 4},
                    "stirrups": {"diameter_mm": 8, "spacing_m": 0.2},
                },
            },
        }
    }
    g = build_project_geometry(project)
    beam = next(c for c in g["concrete"] if c["part_id"] == "beam")
    assert beam["origin_m"][2] == 2.05
