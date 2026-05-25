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
        "wall_line_load_kn_m": 25.0,
        "superimposed_line_load_kn_m": 5.0,
        "joint_type": "construccion",
        "norm_preset": "ACI_BASE",
    }


def test_project_draw2d_endpoint_returns_views_and_meta() -> None:
    client = TestClient(app)
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": _beam()}
    res = client.post("/project/draw2d", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "views" in body
    assert set(body["views"].keys()) == {"corte_l", "corte_b", "planta", "despiece"}
    assert "drawing_standard" in body
    assert body["drawing_standard"]["code"] == "RC-EXEC-2026.05"
    assert "drawing_qc" in body
    assert "checks" in body["drawing_qc"]
    assert "legend" in body
    assert "dimensions" in body
    assert "schedule" in body
    assert "[M3]" in body["views"]["planta"]


def test_project_evaluate_couples_beam_load_from_wall_when_zero_input() -> None:
    client = TestClient(app)
    beam = _beam()
    beam["wall_line_load_kn_m"] = 0.0
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam}
    res = client.post("/project/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    used_load = body["modules"]["beam"]["input_summary"]["wall_line_load_kn_m"]
    assert used_load > 0.0


def test_project_coupling_load_is_higher_for_basal_than_top() -> None:
    client = TestClient(app)
    beam_top = _beam()
    beam_top["beam_type"] = "coronacion"
    beam_top["wall_line_load_kn_m"] = 0.0
    beam_base = _beam()
    beam_base["beam_type"] = "basal"
    beam_base["wall_line_load_kn_m"] = 0.0
    payload_top = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam_top}
    payload_base = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam_base}
    r_top = client.post("/project/evaluate", json=payload_top)
    r_base = client.post("/project/evaluate", json=payload_base)
    assert r_top.status_code == 200
    assert r_base.status_code == 200
    q_top = r_top.json()["modules"]["beam"]["input_summary"]["wall_line_load_kn_m"]
    q_base = r_base.json()["modules"]["beam"]["input_summary"]["wall_line_load_kn_m"]
    assert q_base > q_top


def test_project_coupling_can_upgrade_wall_top_support() -> None:
    client = TestClient(app)
    wall = _wall()
    wall["top_support"] = "libre"
    beam = _beam()
    beam["beam_type"] = "coronacion"
    beam["support_condition"] = "empotrada"
    beam["section_b_m"] = 0.60
    beam["section_h_m"] = 1.20
    payload = {"wall": wall, "slab": _slab(), "roof": _roof(), "beam": beam}
    res = client.post("/project/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["interaction_trace"]["coupling_applied"] is True
    assert body["interaction_trace"]["wall_top_support_effective"] in {"articulado", "empotrado"}
    assert body["interaction_trace"]["support_coupling"]["eligible"] is True


def test_project_coupling_changes_with_norm_preset() -> None:
    client = TestClient(app)
    beam_base = _beam()
    beam_base["wall_line_load_kn_m"] = 0.0
    beam_base["norm_preset"] = "ACI_BASE"
    beam_severe = _beam()
    beam_severe["wall_line_load_kn_m"] = 0.0
    beam_severe["norm_preset"] = "ACI_SEVERO"
    payload_base = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam_base}
    payload_severe = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam_severe}
    r_base = client.post("/project/evaluate", json=payload_base)
    r_severe = client.post("/project/evaluate", json=payload_severe)
    assert r_base.status_code == 200
    assert r_severe.status_code == 200
    q_base = r_base.json()["modules"]["beam"]["input_summary"]["wall_line_load_kn_m"]
    q_severe = r_severe.json()["modules"]["beam"]["input_summary"]["wall_line_load_kn_m"]
    norms = client.get("/norms").json()
    if norms.get("frozen"):
        assert q_severe == q_base
    else:
        assert q_severe > q_base


def test_project_interaction_trace_exposes_coupling_factors() -> None:
    client = TestClient(app)
    beam = _beam()
    beam["wall_line_load_kn_m"] = 0.0
    beam["norm_preset"] = "ACI_BASE"
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": beam}
    res = client.post("/project/evaluate", json=payload)
    assert res.status_code == 200
    trace = res.json()["interaction_trace"]
    assert trace["norm_preset"] == "ACI_BASE"
    assert "beam_coupling" in trace
    assert "support_coupling" in trace
    assert trace["beam_coupling"]["mode"] in {"auto_from_wall", "manual_input", "disabled"}
    assert trace["beam_coupling"]["effective_factor"] > 0.0
    assert trace["support_coupling"]["threshold_articulado"] > 0.0


def test_project_evaluate_includes_constructive_model_and_consistency() -> None:
    client = TestClient(app)
    payload = {"wall": _wall(), "slab": _slab(), "roof": _roof(), "beam": _beam()}
    res = client.post("/project/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "constructive_model" in body
    cm = body["constructive_model"]
    assert "geometry" in cm
    assert "schedule" in cm
    assert "draw2d" in cm
    assert "draw3d" in cm
    assert "consistency" in cm
    assert cm["consistency"]["ok"] is True
