from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from wall.domain.models import ExposureClass, JointType, NormRules


class BeamType(str, Enum):
    TOP = "coronacion"
    BASE = "basal"
    MID = "intermedia"


class SupportCondition(str, Enum):
    SIMPLE = "simple"
    CONTINUOUS = "continua"
    FIXED = "empotrada"


@dataclass(frozen=True)
class BeamInput:
    beam_type: BeamType
    span_m: float
    section_b_m: float
    section_h_m: float
    f_c_mpa: float
    fy_mpa: float
    cover_top_m: float
    cover_bottom_m: float
    support_condition: SupportCondition
    exposure: ExposureClass
    has_waterstop_at_joint: bool
    tie_to_wall: bool
    wall_line_load_kn_m: float
    superimposed_line_load_kn_m: float
    joint_type: JointType = JointType.CONSTRUCTION
    norm: NormRules = NormRules()
