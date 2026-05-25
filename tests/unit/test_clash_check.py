from __future__ import annotations

from core.clash_check import build_clash_check


def _bar(
    bar_id: str,
    family: str,
    item_id: str,
    dia: int,
    p0: list[float],
    p1: list[float],
    polyline: list[list[float]] | None = None,
) -> dict:
    return {
        "bar_id": bar_id,
        "family": family,
        "item_id": item_id,
        "diameter_mm": dia,
        "start": p0,
        "end": p1,
        "polyline": polyline or [p0, p1],
    }


def test_clash_check_ignores_orthogonal_mesh_crossing() -> None:
    a = _bar("A", "W-V", "W-V", 8, [0.0, 0.0, 0.0], [1.0, 0.0, 0.0])
    b = _bar("B", "W-H", "W-H", 8, [0.5, -0.5, 0.0], [0.5, 0.5, 0.0])
    r = build_clash_check({"rebars": [a, b]})
    assert r["ok"] is True
    assert len(r["clashes"]) == 0


def test_clash_check_detects_parallel_close_bars() -> None:
    a = _bar("A", "W-V", "A", 10, [0.0, 0.0, 0.0], [1.0, 0.0, 0.0])
    b = _bar("B", "W-H", "B", 10, [0.0, 0.012, 0.0], [1.0, 0.012, 0.0])
    r = build_clash_check({"rebars": [a, b]})
    assert r["ok"] is False
    assert len(r["clashes"]) >= 1
