from __future__ import annotations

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
            "show_roof_on_drawings": True,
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
            "show_beam_on_drawings": True,
            "wall_line_load_kn_m": 25.0,
            "superimposed_line_load_kn_m": 5.0,
            "joint_type": "construccion",
            "norm_preset": "ACI_BASE",
        },
    }


def test_project_draw3d_endpoint_and_schedule_consistency() -> None:
    client = TestClient(app)
    payload = _payload()
    r3d = client.post("/project/draw3d", json=payload)
    rpr = client.post("/project/evaluate", json=payload)
    assert r3d.status_code == 200
    assert rpr.status_code == 200
    d3 = r3d.json()
    pr = rpr.json()
    assert "meshes" in d3 and "instances" in d3
    assert "visual_toggles" in d3
    assert len(d3["instances"]) == len(pr["schedule"]["items"])
    assert "consistency" in pr
    assert "ok" in pr["consistency"]


def test_project_draw3d_hides_beam_when_toggle_off() -> None:
    client = TestClient(app)
    payload = _payload()
    payload["beam"]["show_beam_on_drawings"] = False
    r3d = client.post("/project/draw3d", json=payload)
    assert r3d.status_code == 200
    d3 = r3d.json()
    assert all(str(m.get("id", "")) != "beam" for m in d3.get("meshes", []))
    assert all(not str(rb.get("family", rb.get("item_id", ""))).startswith("B-") for rb in d3.get("rebars", []))
    assert all(not str(ins.get("family", "")).startswith("B-") for ins in d3.get("instances", []))


def test_project_draw3d_hides_roof_when_toggle_off() -> None:
    client = TestClient(app)
    payload = _payload()
    payload["roof"]["show_roof_on_drawings"] = False
    r3d = client.post("/project/draw3d", json=payload)
    assert r3d.status_code == 200
    d3 = r3d.json()
    assert all(str(m.get("id", "")) != "roof" for m in d3.get("meshes", []))
    assert all(not str(rb.get("family", rb.get("item_id", ""))).startswith("R-") for rb in d3.get("rebars", []))
    assert all(not str(ins.get("family", "")).startswith("R-") for ins in d3.get("instances", []))
