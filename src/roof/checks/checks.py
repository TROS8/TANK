from __future__ import annotations

from dataclasses import dataclass

from roof.domain.models import RoofInput
from roof.engines.design_engine import RoofDesignResult


@dataclass(frozen=True)
class RoofCheckResult:
    service_ok: bool
    durability_ok: bool
    messages: list[str]


def check_roof(data: RoofInput, design: RoofDesignResult) -> RoofCheckResult:
    service_ok = True
    durability_ok = True
    msgs: list[str] = []
    lim = min(data.norm.max_spacing_m, data.norm.service_crack_spacing_limit_m)
    if design.top_x.spacing_m > lim or design.top_y.spacing_m > lim:
        service_ok = False
        msgs.append("Separacion de barras de tapa alta para control de fisura.")
    min_cover = data.norm.min_cover_normal_m
    if data.cover_top_m < min_cover or data.cover_bottom_m < min_cover:
        durability_ok = False
        msgs.append("Recubrimiento de tapa por debajo del minimo.")
    return RoofCheckResult(service_ok=service_ok, durability_ok=durability_ok, messages=msgs)
