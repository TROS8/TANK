from __future__ import annotations

from dataclasses import dataclass

from wall.domain.models import NormRules


@dataclass(frozen=True)
class RoofInput:
    span_x_m: float
    span_y_m: float
    thickness_m: float
    f_c_mpa: float
    fy_mpa: float
    cover_top_m: float
    cover_bottom_m: float
    live_load_kpa: float
    superimposed_dead_kpa: float
    support_fixed: bool
    norm: NormRules
