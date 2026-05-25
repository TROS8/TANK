from __future__ import annotations

from core.consistency_check import build_model_consistency


def test_consistency_check_ok_for_matching_data() -> None:
    geometry = {
        "rebars": [
            {"family_id": "W-V", "quantity": 2},
            {"family_id": "S-X", "quantity": 1},
        ]
    }
    draw3d = {
        "rebars": [
            {"item_id": "W-V", "start": [0, 0, 0], "end": [1, 0, 0]},
            {"item_id": "W-V", "start": [0, 0, 0], "end": [1, 0, 0]},
            {"item_id": "S-X", "start": [0, 0, 0], "end": [2, 0, 0]},
        ]
    }
    schedule = {
        "items": [
            {"item_id": "W-V", "quantity": 2, "total_length_m": 2.0},
            {"item_id": "S-X", "quantity": 1, "total_length_m": 2.0},
        ]
    }
    out = build_model_consistency(geometry, draw3d, schedule)
    assert out["ok"] is True
    assert len(out["by_item"]) == 2
