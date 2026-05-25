from __future__ import annotations

import hashlib
import json
from pathlib import Path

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


def _hash(obj: object) -> str:
    s = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(s.encode()).hexdigest()


def test_draw2d_and_draw3d_snapshots() -> None:
    fixture = json.loads(Path("tests/fixtures/visual_snapshots.json").read_text(encoding="utf-8"))
    client = TestClient(app)
    payload = _payload()

    r2 = client.post("/project/draw2d", json=payload)
    r3 = client.post("/project/draw3d", json=payload)
    assert r2.status_code == 200
    assert r3.status_code == 200
    d2 = r2.json()
    d3 = r3.json()

    for k in ("corte_l", "corte_b", "planta", "despiece"):
        svg = d2["views"][k]
        assert isinstance(svg, str)
        assert "<svg" in svg
        assert "viewBox" in svg
        assert len(svg) > 2000
    assert _hash(d2["legend"]) == fixture["draw2d"]["legend_hash"]

    assert _hash(d3["meshes"]) == fixture["draw3d"]["meshes_hash"]
    assert _hash(d3["instances"]) == fixture["draw3d"]["instances_hash"]
    assert _hash(d3["rebars"]) == fixture["draw3d"]["rebars_hash"]
