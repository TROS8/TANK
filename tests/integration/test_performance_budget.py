from __future__ import annotations

from time import perf_counter

from fastapi.testclient import TestClient

from interfaces.api.app import app


def _payload() -> dict:
    return {
        "wall": {
            "wall_type": "longitudinal",
            "wall_height_m": 4.0,
            "water_height_max_m": 3.8,
            "water_height_min_m": 0.0,
            "panel_length_m": 6.0,
            "thickness_m": 0.3,
            "top_support": "libre",
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_inner_m": 0.05,
            "cover_outer_m": 0.05,
            "has_lateral_fill": True,
            "has_surcharge": False,
            "surcharge_kpa": 0.0,
            "ext_groundwater_height_m": 1.0,
            "joint_spacing_m": 4.0,
            "joint_type": "construccion",
            "has_waterstop": True,
            "exposure": "normal",
            "norm_preset": "ACI_BASE",
        },
        "slab": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.3,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_bottom_m": 0.05,
            "cover_top_m": 0.05,
            "water_height_m": 3.0,
            "subgrade_kpa": 10.0,
            "soil_condition": "normal",
            "norm_preset": "ACI_BASE",
        },
        "roof": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.2,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.04,
            "cover_bottom_m": 0.04,
            "live_load_kpa": 2.0,
            "superimposed_dead_kpa": 1.0,
            "support_fixed": False,
            "norm_preset": "ACI_BASE",
        },
        "beam": {
            "beam_type": "coronacion",
            "span_m": 6.0,
            "section_b_m": 0.30,
            "section_h_m": 0.50,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.05,
            "cover_bottom_m": 0.05,
            "support_condition": "continua",
            "exposure": "normal",
            "has_waterstop_at_joint": True,
            "tie_to_wall": True,
            "wall_line_load_kn_m": 25.0,
            "superimposed_line_load_kn_m": 5.0,
            "joint_type": "construccion",
            "norm_preset": "ACI_BASE",
        },
    }


def _min_elapsed(client: TestClient, url: str, payload: dict, runs: int = 3) -> float:
    best = 1e9
    for _ in range(runs):
        t0 = perf_counter()
        res = client.post(url, json=payload)
        dt = perf_counter() - t0
        assert res.status_code == 200
        best = min(best, dt)
    return best


def test_pipeline_performance_budget() -> None:
    payload = _payload()
    client = TestClient(app)
    t_eval = _min_elapsed(client, "/project/evaluate", payload)
    t_2d = _min_elapsed(client, "/project/draw2d", payload)
    t_3d = _min_elapsed(client, "/project/draw3d", payload)
    assert t_eval < 1.2
    assert t_2d < 1.2
    assert t_3d < 1.8
