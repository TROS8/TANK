from __future__ import annotations

from dataclasses import dataclass

from wall.domain.models import ExposureClass, JointType, WallInput
from wall.engines.design_engine import WallDesignResult


@dataclass(frozen=True)
class DurabilityCheckResult:
    ok: bool
    messages: list[str]
    recommendations: list[str]


def _required_cover(data: WallInput) -> float:
    if data.exposure == ExposureClass.CHEMICAL:
        return data.norm.min_cover_chemical_m
    if data.exposure == ExposureClass.SULFATES:
        return data.norm.min_cover_sulfates_m
    return data.norm.min_cover_normal_m


def check_durability(data: WallInput, design: WallDesignResult) -> DurabilityCheckResult:
    messages: list[str] = []
    recs: list[str] = []
    ok = True

    min_cover = _required_cover(data)
    if data.cover_inner_m < min_cover:
        ok = False
        messages.append("Recubrimiento interior menor al minimo por exposicion.")
        recs.append(f"Aumentar recubrimiento interior a al menos {min_cover:.3f} m.")
    if data.cover_outer_m < min_cover:
        ok = False
        messages.append("Recubrimiento exterior menor al minimo por exposicion.")
        recs.append(f"Aumentar recubrimiento exterior a al menos {min_cover:.3f} m.")

    if design.vertical.spacing_m > data.norm.max_spacing_m:
        ok = False
        messages.append("Separacion vertical excede limite maximo configurado.")
        recs.append("Reducir separacion vertical.")
    if design.horizontal.spacing_m > data.norm.max_spacing_m:
        ok = False
        messages.append("Separacion horizontal excede limite maximo configurado.")
        recs.append("Reducir separacion horizontal.")

    if data.joint_type == JointType.EXPANSION and not data.has_waterstop:
        ok = False
        messages.append("Junta de expansion sin waterstop afecta durabilidad/estanqueidad.")
        recs.append("Incorporar waterstop en junta de expansion.")

    return DurabilityCheckResult(ok=ok, messages=messages, recommendations=recs)
