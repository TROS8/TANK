from __future__ import annotations

from core.draw3d_builder import build_project_draw3d


def test_draw3d_builder_returns_meshes_rebars_instances() -> None:
    geometry = {
        "concrete": [
            {
                "part_id": "slab",
                "kind": "slab",
                "dims_m": [6.6, 4.6, 0.3],
                "origin_m": [0.0, 0.0, 0.0],
            }
        ],
        "rebars": [
            {
                "family_id": "W-V",
                "element": "muro",
                "diameter_mm": 10,
                "spacing_m": 0.2,
                "run_length_m": 6.0,
                "bar_length_m": 4.0,
                "quantity": 31,
            }
        ],
    }
    out = build_project_draw3d(geometry)
    assert "meshes" in out
    assert "rebars" in out
    assert "instances" in out
    assert len(out["meshes"]) == 1
    assert len(out["instances"]) == 1


def test_draw3d_builder_stirrups_include_closed_polyline() -> None:
    geometry = {
        "concrete": [
            {"part_id": "tank_shell", "kind": "shell", "dims_m": [6.6, 4.6, 4.0], "origin_m": [0.0, 0.0, 0.3]},
            {"part_id": "slab", "kind": "slab", "dims_m": [6.6, 4.6, 0.3], "origin_m": [0.0, 0.0, 0.0]},
            {"part_id": "roof", "kind": "roof", "dims_m": [6.6, 4.6, 0.2], "origin_m": [0.0, 0.0, 4.3]},
            {"part_id": "beam", "kind": "beam", "dims_m": [6.0, 0.3, 0.5], "origin_m": [0.3, 2.15, 3.8]},
        ],
        "rebars": [
            {
                "family_id": "B-EST",
                "mark": "B3",
                "element": "viga",
                "diameter_mm": 8,
                "spacing_m": 0.2,
                "run_length_m": 6.0,
                "bar_length_m": 1.6,
                "quantity": 3,
            }
        ],
    }
    out = build_project_draw3d(geometry)
    stirrup = out["rebars"][0]
    assert "polyline" in stirrup
    pts = stirrup["polyline"]
    assert len(pts) >= 4
    assert pts[0] == pts[-1]


def test_draw3d_builder_adds_constructive_detailing_metadata() -> None:
    geometry = {
        "concrete": [
            {"part_id": "tank_shell", "kind": "shell", "dims_m": [6.6, 4.6, 4.0], "origin_m": [0.0, 0.0, 0.3]},
            {"part_id": "slab", "kind": "slab", "dims_m": [6.6, 4.6, 0.3], "origin_m": [0.0, 0.0, 0.0]},
            {"part_id": "roof", "kind": "roof", "dims_m": [6.6, 4.6, 0.2], "origin_m": [0.0, 0.0, 4.3]},
        ],
        "covers": {"wall_inner_m": 0.05, "wall_outer_m": 0.05},
        "rebars": [
            {
                "family_id": "W-V",
                "mark": "M1",
                "element": "muro",
                "diameter_mm": 10,
                "spacing_m": 0.2,
                "run_length_m": 6.0,
                "bar_length_m": 4.0,
                "quantity": 1,
            }
        ],
    }
    out = build_project_draw3d(geometry)
    b = out["rebars"][0]
    assert "detailing" in b
    d = b["detailing"]
    assert d["zone"] == "muro"
    assert d["role"] == "main"
    assert d["hook_length_m"] > 0.0
    assert d["lap_length_m"] > 0.0
    assert d["development_length_m"] > 0.0
