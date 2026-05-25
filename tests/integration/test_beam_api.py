from __future__ import annotations

from fastapi.testclient import TestClient

from interfaces.api.app import app


def _payload() -> dict:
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


def test_beam_endpoint_ok() -> None:
    client = TestClient(app)
    res = client.post("/beam/evaluate", json=_payload())
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "load_summary" in body
    assert "design_summary" in body
    assert "constructivo" in body["criteria"]
