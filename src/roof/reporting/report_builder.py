from __future__ import annotations

from dataclasses import asdict

from roof.checks.checks import RoofCheckResult
from roof.domain.models import RoofInput
from roof.engines.design_engine import RoofDesignResult
from roof.engines.load_engine import RoofLoadResult


def build_roof_report(
    data: RoofInput, loads: RoofLoadResult, design: RoofDesignResult, checks: RoofCheckResult
) -> dict:
    ok = design.resistance_ok and checks.service_ok and checks.durability_ok
    return {
        "status_global": "Cumple" if ok else "No cumple",
        "criteria": {
            "resistencia": "Cumple" if design.resistance_ok else "No cumple",
            "servicio": "Cumple" if checks.service_ok else "No cumple",
            "durabilidad": "Cumple" if checks.durability_ok else "No cumple",
        },
        "input_summary": asdict(data),
        "load_summary": asdict(loads),
        "design_summary": asdict(design),
        "messages": checks.messages + design.messages,
    }
