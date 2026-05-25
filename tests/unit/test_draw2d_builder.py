from __future__ import annotations

import re

from core.draw2d_builder import build_draw2d_qc, build_project_draw2d, get_draw2d_standard_metadata


def test_draw2d_builder_returns_four_svg_views() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 6.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 4.0},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
        ],
        "legend": [{"tag": "W-V", "desc": "muro"}],
    }
    views = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    assert set(views.keys()) == {"corte_l", "corte_b", "planta", "despiece"}
    assert "<svg" in views["corte_l"]
    assert "viewBox" in views["corte_l"]
    assert "<path" in views["corte_l"] or "<polyline" in views["corte_l"]
    assert "<path" in views["corte_b"] or "<polyline" in views["corte_b"]
    assert "<path" in views["planta"] or "<polyline" in views["planta"]
    assert "fallback" not in views["despiece"].lower()


def test_draw2d_standard_metadata_and_qc() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 6.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 4.0},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
        ]
    }
    views = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    meta = get_draw2d_standard_metadata()
    qc = build_draw2d_qc(geometry, views)
    assert meta["code"] == "RC-EXEC-2026.05"
    assert meta["profile"] == "executive_v1_presentable"
    assert qc["checks"]["has_four_views"] is True
    assert qc["checks"]["has_required_dimensions"] is True


def test_draw2d_water_level_changes_with_h_agua_max() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 6.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 4.0},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
            {"name": "H_agua_max", "value_m": 0.0},
        ]
    }
    dry = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    assert "SIN AGUA" in dry["corte_l"]
    assert "SIN AGUA" in dry["corte_b"]

    geometry["dimensions"][-1]["value_m"] = 3.0
    wet = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    assert "WATER" in wet["corte_l"]
    assert "WATER" in wet["corte_b"]
    assert dry["corte_l"] != wet["corte_l"]


def test_draw2d_plan_uses_real_m3_corner_bars_not_static_triangles() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 6.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 4.0},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
            {"name": "H_agua_max", "value_m": 2.8},
        ],
        "rebars": [
            {
                "family_id": "W-CORNER",
                "mark": "M3",
                "element": "muro",
                "diameter_mm": 10,
                "spacing_m": 0.2,
                "run_length_m": 4.0,
                "bar_length_m": 1.2,
                "quantity": 24,
            }
        ],
        "legend": [{"tag": "M3", "item_id": "W-CORNER", "desc": "muro phi10@20cm"}],
    }
    views = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    planta = views["planta"]
    assert "[M3]" in planta
    assert "polygon points" not in planta


def test_draw2d_legend_uses_item_ids_not_mark_ids() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 6.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 4.0},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
            {"name": "H_agua_max", "value_m": 2.8},
        ],
        "legend": [
            {"tag": "M1", "item_id": "W-V", "desc": "W-V custom"},
            {"tag": "M2", "item_id": "W-H", "desc": "W-H custom"},
            {"tag": "L1", "item_id": "S-X", "desc": "S-X custom"},
            {"tag": "L2", "item_id": "S-Y", "desc": "S-Y custom"},
            {"tag": "T1", "item_id": "R-X", "desc": "R-X custom"},
            {"tag": "T2", "item_id": "R-Y", "desc": "R-Y custom"},
        ],
    }
    views = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})
    txt = views["corte_l"] + views["corte_b"] + views["planta"]
    for token in ("W-V custom", "W-H custom", "S-X custom", "S-Y custom", "R-X custom", "R-Y custom"):
        assert token in txt


def test_draw2d_plan_corner_bars_are_not_inside_water_void() -> None:
    geometry = {
        "dimensions": [
            {"name": "L_ext", "value_m": 5.6},
            {"name": "B_ext", "value_m": 4.6},
            {"name": "H", "value_m": 3.1},
            {"name": "e_muro", "value_m": 0.3},
            {"name": "e_losa", "value_m": 0.3},
            {"name": "e_tapa", "value_m": 0.2},
            {"name": "H_agua_max", "value_m": 2.6},
        ],
        "rebars": [
            {
                "family_id": "W-CORNER",
                "mark": "M3",
                "element": "muro",
                "diameter_mm": 10,
                "spacing_m": 0.17,
                "run_length_m": 18.0,
                "bar_length_m": 0.8,
                "quantity": 109,
            }
        ],
        "wall": {
            "draw_corner_m3_visible_per_corner": 2,
            "draw_corner_m3_leg_m": 0.3,
        },
    }
    planta = build_project_draw2d(geometry, draw3d={"rebars": []}, schedule={"items": []})["planta"]
    water = re.search(
        r'<rect x="([0-9.]+)" y="([0-9.]+)" width="([0-9.]+)" height="([0-9.]+)" class="water"/>',
        planta,
    )
    assert water is not None
    wx, wy, ww, wh = [float(v) for v in water.groups()]
    x_min, x_max = wx + 1.0, wx + ww - 1.0
    y_min, y_max = wy + 1.0, wy + wh - 1.0

    corner_paths = re.findall(r'<path d="([^"]+)" class="joint-link corner-main"/>', planta)
    assert corner_paths
    for d in corner_paths:
        vals = [float(v) for v in re.findall(r"-?[0-9]+(?:\\.[0-9]+)?", d)]
        pts = list(zip(vals[0::2], vals[1::2]))
        for px, py in pts:
            assert not (x_min < px < x_max and y_min < py < y_max)
