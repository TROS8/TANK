from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from wall.domain.models import NormRules


class SoilCondition(str, Enum):
    NORMAL = "normal"
    SOFT = "blando"
    STIFF = "rigido"


@dataclass(frozen=True)
class SlabInput:
    span_x_m: float
    span_y_m: float
    thickness_m: float
    f_c_mpa: float
    fy_mpa: float
    cover_bottom_m: float
    cover_top_m: float
    water_height_m: float
    subgrade_kpa: float
    soil_condition: SoilCondition
    norm: NormRules
