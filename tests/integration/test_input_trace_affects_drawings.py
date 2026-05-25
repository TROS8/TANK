from __future__ import annotations

import hashlib
import json
from copy import deepcopy

from fastapi.testclient import TestClient

from interfaces.api.app import app


def _hash(obj: object) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=True).encode()).hexdigest()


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
            "show_beam_on_drawings": True,
            "wall_line_load_kn_m": 25.0,
            "superimposed_line_load_kn_m": 5.0,
            "joint_type": "construccion",
            "norm_preset": "ACI_BASE",
        },
    }


def _draw_hashes(client: TestClient, payload: dict) -> tuple[str, str]:
    r2 = client.post("/project/draw2d", json=payload)
    r3 = client.post("/project/draw3d", json=payload)
    assert r2.status_code == 200
    assert r3.status_code == 200
    d2 = r2.json()
    d3 = r3.json()
    h2 = _hash(d2.get("views", {})) + _hash(d2.get("legend", [])) + _hash(d2.get("dimensions", []))
    h3 = _hash(d3.get("meshes", [])) + _hash(d3.get("rebars", [])) + _hash(d3.get("instances", []))
    return h2, h3


def test_critical_inputs_affect_2d_or_3d_drawings() -> None:
    client = TestClient(app)
    base = _payload()
    h2_base, h3_base = _draw_hashes(client, base)
    critical_changes = [
        ("wall", "wall_type", "transversal"),
        ("wall", "top_support", "articulado"),
        ("wall", "cover_outer_m", 0.07),
        ("wall", "has_lateral_fill", False),
        ("wall", "has_surcharge", True),
        ("wall", "surcharge_kpa", 12.0),
        ("wall", "ext_groundwater_height_m", 3.0),
        ("wall", "joint_spacing_m", 6.0),
        ("wall", "joint_type", "expansion"),
        ("wall", "has_waterstop", False),
        ("slab", "f_c_mpa", 32.0),
        ("slab", "cover_top_m", 0.07),
        ("slab", "soil_condition", "blando"),
        ("roof", "f_c_mpa", 35.0),
        ("roof", "cover_bottom_m", 0.06),
        ("beam", "f_c_mpa", 35.0),
        ("beam", "has_waterstop_at_joint", False),
        ("beam", "joint_type", "expansion"),
        ("beam", "show_beam_on_drawings", False),
    ]
    for mod, field, value in critical_changes:
        p = deepcopy(base)
        p[mod][field] = value
        h2, h3 = _draw_hashes(client, p)
        assert (h2 != h2_base) or (h3 != h3_base), f"Field {mod}.{field} no impacto dibujo"
