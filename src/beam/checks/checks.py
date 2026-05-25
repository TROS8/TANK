from __future__ import annotations

from dataclasses import dataclass

from core.constructive_rules import development_length_m
from beam.domain.models import BeamInput, BeamType
from beam.engines.design_engine import BeamDesignResult
from wall.domain.models import ExposureClass, JointType


@dataclass(frozen=True)
class BeamCheckResult:
    service_ok: bool
    durability_ok: bool
    constructive_ok: bool
    crack_width_est_mm: float
    crack_width_limit_mm: float
    messages: list[str]
    recommendations: list[str]


def _min_cover(data: BeamInput) -> float:
    if data.exposure == ExposureClass.SULFATES:
        return data.norm.min_cover_sulfates_m
    if data.exposure == ExposureClass.CHEMICAL:
        return data.norm.min_cover_chemical_m
    return data.norm.min_cover_normal_m


def check_beam(data: BeamInput, design: BeamDesignResult) -> BeamCheckResult:
    msgs: list[str] = []
    recs: list[str] = []
    service_ok = True
    durability_ok = True
    constructive_ok = True

    if design.fs_service_mpa > data.norm.service_max_steel_stress_mpa:
        service_ok = False
        msgs.append("Esfuerzo de acero en servicio excede limite.")
        recs.append("Aumentar peralte de viga o acero longitudinal inferior.")

    if data.exposure == ExposureClass.SULFATES:
        crack_width_limit_mm = data.norm.service_crack_width_limit_sulfates_mm
    elif data.exposure == ExposureClass.CHEMICAL:
        crack_width_limit_mm = data.norm.service_crack_width_limit_chemical_mm
    else:
        crack_width_limit_mm = data.norm.service_crack_width_limit_normal_mm
    eps_s = max(0.0, design.fs_service_mpa) / max(1e-6, data.norm.steel_modulus_mpa)
    s_eff_mm = (
        0.70 * design.stirrups.spacing_m + 0.30 * max(data.cover_top_m, data.cover_bottom_m)
    ) * 1000.0
    crack_width_est_mm = data.norm.service_crack_k_factor * eps_s * s_eff_mm
    if crack_width_est_mm > crack_width_limit_mm:
        service_ok = False
        msgs.append(
            f"Apertura estimada de fisura en viga alta (w={crack_width_est_mm:.3f} mm > {crack_width_limit_mm:.3f} mm)."
        )
        recs.append("Reducir espaciamiento de estribos y/o aumentar seccion de viga.")

    if design.stirrups.spacing_m > min(
        data.norm.max_spacing_m, data.norm.service_crack_spacing_limit_m
    ):
        service_ok = False
        msgs.append("Separacion de estribos alta para control de fisura.")
        recs.append("Reducir separacion de estribos.")

    cmin = _min_cover(data)
    if data.cover_top_m < cmin or data.cover_bottom_m < cmin:
        durability_ok = False
        msgs.append("Recubrimiento de viga por debajo del minimo por exposicion.")
        recs.append("Aumentar recubrimiento superior/inferior.")

    if data.joint_type == JointType.EXPANSION and not data.has_waterstop_at_joint:
        durability_ok = False
        msgs.append("Junta de expansion sin waterstop en zona critica (criterio bloqueante).")
        recs.append("Incluir waterstop o cambiar el detalle de junta.")

    if data.beam_type == BeamType.TOP and data.section_h_m < 0.25:
        durability_ok = False
        msgs.append("Peralte de viga de coronacion por debajo de minimo tecnico.")
        recs.append("Usar peralte >= 0.25 m para viga de coronacion.")

    # Constructive detailing checks (M31).
    conf_spacing_lim = min(
        data.norm.max_spacing_m,
        data.norm.beam_stirrup_confinement_spacing_max_m,
        0.5 * data.section_h_m,
    )
    if design.stirrups.spacing_m > conf_spacing_lim:
        constructive_ok = False
        msgs.append(
            "Separacion de estribos excede limite de confinamiento en zona critica de apoyo."
        )
        recs.append(
            f"Usar separacion de estribos <= {conf_spacing_lim:.3f} m en extremos de viga."
        )

    def _check_clear_spacing(n_bars: int, dia_mm: int, cover_m: float, where: str) -> None:
        nonlocal constructive_ok
        if n_bars <= 1:
            return
        dia_m = dia_mm / 1000.0
        clear = (data.section_b_m - 2.0 * cover_m - n_bars * dia_m) / (n_bars - 1)
        min_clear = max(dia_m, 0.025)
        if clear < min_clear:
            constructive_ok = False
            msgs.append(
                f"Separacion libre entre barras {where} insuficiente ({clear:.3f} m < {min_clear:.3f} m)."
            )
            recs.append("Aumentar ancho de viga o reducir numero/diametro de barras por capa.")

    _check_clear_spacing(
        design.longitudinal_top.bars,
        design.longitudinal_top.diameter_mm,
        data.cover_top_m,
        "superiores",
    )
    _check_clear_spacing(
        design.longitudinal_bottom.bars,
        design.longitudinal_bottom.diameter_mm,
        data.cover_bottom_m,
        "inferiores",
    )

    ld_top = development_length_m(
        design.longitudinal_top.diameter_mm,
        exposure=data.exposure.value,
        norm=data.norm,
    )
    ld_bot = development_length_m(
        design.longitudinal_bottom.diameter_mm,
        exposure=data.exposure.value,
        norm=data.norm,
    )
    if data.span_m < max(ld_top, ld_bot) + 0.20:
        constructive_ok = False
        msgs.append("Luz de viga insuficiente para anclaje preliminar de barras longitudinales.")
        recs.append("Aumentar luz efectiva o ajustar detalle de anclaje/desarrollo.")

    return BeamCheckResult(
        service_ok=service_ok,
        durability_ok=durability_ok,
        constructive_ok=constructive_ok,
        crack_width_est_mm=crack_width_est_mm,
        crack_width_limit_mm=crack_width_limit_mm,
        messages=msgs,
        recommendations=recs,
    )
