from __future__ import annotations

from dataclasses import asdict

from slab.checks.checks import SlabCheckResult
from slab.domain.models import SlabInput
from slab.engines.design_engine import SlabDesignResult
from slab.engines.load_engine import SlabLoadResult


def build_slab_report(
    data: SlabInput, loads: SlabLoadResult, design: SlabDesignResult, checks: SlabCheckResult
) -> dict:
    global_ok = design.resistance_ok and checks.service_ok and checks.durability_ok
    return {
        "status_global": "Cumple" if global_ok else "No cumple",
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
