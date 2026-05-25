from __future__ import annotations

from core.clash_check import build_clash_check
from core.consistency_check import build_model_consistency
from core.draw2d_builder import build_project_draw2d
from core.draw3d_builder import build_project_draw3d
from core.geometry_builder import build_project_geometry
from core.rebar_schedule import build_project_schedule_from_geometry


def build_project_constructive_model(project_report: dict, request_trace: dict | None = None) -> dict:
    geometry = build_project_geometry(project_report)
    if request_trace:
        geometry["request_trace"] = request_trace
    schedule = build_project_schedule_from_geometry(geometry, project_report)
    draw3d = build_project_draw3d(geometry)
    draw2d = build_project_draw2d(geometry, draw3d=draw3d, schedule=schedule)
    consistency = build_model_consistency(geometry, draw3d, schedule)
    clash_check = build_clash_check(draw3d)
    return {
        "geometry": geometry,
        "schedule": schedule,
        "draw2d": draw2d,
        "draw3d": draw3d,
        "consistency": consistency,
        "clash_check": clash_check,
    }
