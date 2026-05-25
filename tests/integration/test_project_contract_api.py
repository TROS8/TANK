from __future__ import annotations

from fastapi.testclient import TestClient

from interfaces.api.app import app


def _wall() -> dict:
    return {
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
    }


def _slab() -> dict:
    return {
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
    }


def _roof() -> dict:
    return {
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
        "show_roof_on_drawings": True,
        "norm_preset": "ACI_BASE",
    }


def _beam() -> dict:
    return {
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
        "show_beam_on_drawings": True,
        "wall_line_load_kn_m": 25.0,
        "superimposed_line_load_kn_m": 5.0,
        "joint_type": "construccion",
        "norm_preset": "ACI_BASE",
    }


def test_project_contract_endpoint_returns_rectangular_contract() -> None:
    client = TestClient(app)
    res = client.get("/project/contract")
    assert res.status_code == 200
    body = res.json()
    assert body["name"] == "rectangular_project_contract_v1"
    assert "wall" in body["request"]
    assert "beam" in body["request"]
    assert "/project/evaluate" in body["responses"]


def test_project_endpoints_follow_contract_keys() -> None:
    client = TestClient(app)
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": _beam()}
    contract = client.get("/project/contract").json()

    r_eval = client.post("/project/evaluate", json=payload)
    r_2d = client.post("/project/draw2d", json=payload)
    r_3d = client.post("/project/draw3d", json=payload)
    assert r_eval.status_code == 200
    assert r_2d.status_code == 200
    assert r_3d.status_code == 200

    eval_keys = set(r_eval.json().keys())
    draw2d_keys = set(r_2d.json().keys())
    draw3d_keys = set(r_3d.json().keys())
    for key in contract["responses"]["/project/evaluate"]:
        assert key in eval_keys
    for key in contract["responses"]["/project/draw2d"]:
        assert key in draw2d_keys
    for key in contract["responses"]["/project/draw3d"]:
        assert key in draw3d_keys


def test_draw2d_schedule_matches_visual_toggles() -> None:
    client = TestClient(app)
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": _beam()}
    payload["roof"]["show_roof_on_drawings"] = False
    payload["beam"]["show_beam_on_drawings"] = False
    r_2d = client.post("/project/draw2d", json=payload)
    assert r_2d.status_code == 200
    body = r_2d.json()
    assert body.get("visual_toggles", {}).get("show_roof_on_drawings") is False
    assert body.get("visual_toggles", {}).get("show_beam_on_drawings") is False
    elems = {str(it.get("element", "")).lower() for it in body.get("schedule", {}).get("items", [])}
    assert "tapa" not in elems
    assert "viga" not in elems
