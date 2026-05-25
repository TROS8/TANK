from __future__ import annotations

from dataclasses import asdict

from beam.checks.checks import BeamCheckResult
from beam.domain.models import BeamInput
from beam.engines.design_engine import BeamDesignResult
from beam.engines.load_engine import BeamLoadEnvelope


def build_beam_report(
    data: BeamInput, loads: BeamLoadEnvelope, design: BeamDesignResult, checks: BeamCheckResult
) -> dict:
    input_ok = True
    issues: list[dict] = []
    if data.span_m <= 0 or data.section_b_m <= 0 or data.section_h_m <= 0:
        input_ok = False
        issues.append(
            {"field": "geometry", "message": "Geometria de viga invalida.", "is_blocking": True}
        )
    if data.tie_to_wall and data.beam_type.value == "coronacion" and data.wall_line_load_kn_m <= 0:
        input_ok = False
        issues.append(
            {
                "field": "wall_line_load_kn_m",
                "message": "Viga de coronacion atada al muro requiere carga transferida > 0.",
                "is_blocking": True,
            }
        )
    if data.joint_type.value == "expansion" and not data.has_waterstop_at_joint:
        input_ok = False
        issues.append(
            {
                "field": "has_waterstop_at_joint",
                "message": "Junta de expansion requiere waterstop (bloqueante).",
                "is_blocking": True,
            }
        )

    if not checks.constructive_ok:
        issues.append(
            {
                "field": "constructivo",
                "message": "Reglas de detallado constructivo no cumplen (bloqueante).",
                "is_blocking": True,
            }
        )

    ok = (
        input_ok
        and design.resistance_ok
        and checks.service_ok
        and checks.durability_ok
        and checks.constructive_ok
    )
    gm = next(c for c in loads.cases if c.case == loads.governing_m_case)
    gv = next(c for c in loads.cases if c.case == loads.governing_v_case)
    return {
        "status_global": "Cumple" if ok else "No cumple",
        "criteria": {
            "entrada": "Cumple" if input_ok else "No cumple",
            "resistencia": "Cumple" if design.resistance_ok else "No cumple",
            "servicio": "Cumple" if checks.service_ok else "No cumple",
            "durabilidad": "Cumple" if checks.durability_ok else "No cumple",
            "constructivo": "Cumple" if checks.constructive_ok else "No cumple",
        },
        "input_summary": asdict(data),
        "load_summary": {
            "m_max_abs_knm": loads.m_max_abs_knm,
            "v_max_abs_kn": loads.v_max_abs_kn,
            "governing_m_case": loads.governing_m_case,
            "governing_v_case": loads.governing_v_case,
            "governing_m_case_detail": asdict(gm),
            "governing_v_case_detail": asdict(gv),
        },
        "design_summary": asdict(design),
        "service_check": {
            "ok": checks.service_ok,
            "messages": checks.messages,
            "recommendations": checks.recommendations,
            "crack_width_est_mm": checks.crack_width_est_mm,
            "crack_width_limit_mm": checks.crack_width_limit_mm,
        },
        "durability_check": {
            "ok": checks.durability_ok,
            "messages": checks.messages,
            "recommendations": checks.recommendations,
        },
        "constructive_check": {
            "ok": checks.constructive_ok,
            "messages": checks.messages,
            "recommendations": checks.recommendations,
        },
        "validation_issues": issues,
        "recommendations": checks.recommendations + design.messages,
    }
