from __future__ import annotations

from dataclasses import dataclass

from slab.domain.models import SlabInput
from slab.engines.design_engine import SlabDesignResult


@dataclass(frozen=True)
class SlabCheckResult:
    service_ok: bool
    durability_ok: bool
    messages: list[str]


def check_slab(data: SlabInput, design: SlabDesignResult) -> SlabCheckResult:
    msgs: list[str] = []
    service_ok = True
    durability_ok = True

    limit = min(data.norm.max_spacing_m, data.norm.service_crack_spacing_limit_m)
    if design.bottom_x.spacing_m > limit or design.bottom_y.spacing_m > limit:
        service_ok = False
        msgs.append("Separacion de barras en losa alta para control de fisura.")

    min_cover = data.norm.min_cover_normal_m
    if data.cover_bottom_m < min_cover or data.cover_top_m < min_cover:
        durability_ok = False
        msgs.append("Recubrimiento de losa por debajo del minimo.")
    return SlabCheckResult(service_ok=service_ok, durability_ok=durability_ok, messages=msgs)
