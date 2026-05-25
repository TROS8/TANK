from __future__ import annotations

from dataclasses import dataclass

from wall.domain.models import ExposureClass, WallInput
from wall.engines.design_engine import WallDesignResult


@dataclass(frozen=True)
class ServiceCheckResult:
    ok: bool
    messages: list[str]
    recommendations: list[str]
    crack_index: float
    crack_width_est_mm: float
    crack_width_limit_mm: float


def _crack_width_limit_mm(data: WallInput) -> float:
    if data.service_crack_width_limit_mm_override is not None:
        return data.service_crack_width_limit_mm_override
    if data.exposure == ExposureClass.SULFATES:
        return data.norm.service_crack_width_limit_sulfates_mm
    if data.exposure == ExposureClass.CHEMICAL:
        return data.norm.service_crack_width_limit_chemical_mm
    return data.norm.service_crack_width_limit_normal_mm


def check_serviceability(data: WallInput, design: WallDesignResult) -> ServiceCheckResult:
    messages: list[str] = []
    recs: list[str] = []
    ok = True
    fs_limit = (
        data.service_max_steel_stress_mpa_override
        if data.service_max_steel_stress_mpa_override is not None
        else data.norm.service_max_steel_stress_mpa
    )

    crack_spacing_limit = min(data.norm.max_spacing_m, data.norm.service_crack_spacing_limit_m)
    if design.vertical.spacing_m > crack_spacing_limit:
        ok = False
        messages.append(
            "Separacion vertical alta para control preliminar de fisuracion/estanqueidad."
        )
        recs.append(
            "Reducir separacion vertical o aumentar diametro para mejorar control de fisura."
        )

    if design.horizontal.spacing_m > crack_spacing_limit:
        ok = False
        messages.append(
            "Separacion horizontal alta para control preliminar de fisuracion/estanqueidad."
        )
        recs.append(
            "Reducir separacion horizontal o aumentar diametro para mejorar distribucion de fisuras."
        )

    # Heuristic: very high required steel ratio indicates potential crack control risk.
    gross_mm2_per_m = 1000.0 * (data.thickness_m * 1000.0)
    rho_v = design.as_vertical_req_mm2_per_m / gross_mm2_per_m if gross_mm2_per_m > 0 else 0.0
    if rho_v > data.norm.service_max_rho_vertical:
        ok = False
        messages.append(
            "Demanda de acero vertical alta; revisar estado de servicio con modelo detallado."
        )
        recs.append(
            "Considerar aumentar espesor del muro para disminuir cuantia y apertura de fisura."
        )
    if design.fs_vertical_service_mpa > fs_limit:
        ok = False
        messages.append("Esfuerzo de acero en servicio elevado para control de fisuracion.")
        recs.append(
            "Reducir demanda en servicio o aumentar seccion/armado para disminuir esfuerzo en barras."
        )

    # Semi-empirical crack-risk index for MVP service screening.
    # Higher stress and larger spacing increase crack risk; larger cover helps durability but penalizes crack control.
    crack_stress_ratio = design.fs_vertical_service_mpa / max(
        1e-6, fs_limit
    )
    crack_spacing_ratio = max(design.vertical.spacing_m, design.horizontal.spacing_m) / max(
        1e-6, crack_spacing_limit
    )
    crack_cover_ratio = max(data.cover_inner_m, data.cover_outer_m) / max(
        1e-6, data.norm.min_cover_normal_m
    )
    crack_index = crack_stress_ratio * (0.65 * crack_spacing_ratio + 0.35 * crack_cover_ratio)

    # Explicit service crack-width proxy (MVP): w ~ k * eps_s * s_eff
    # with combined spacing-cover representative crack spacing.
    es = max(1e-6, data.norm.steel_modulus_mpa)
    eps_s = max(0.0, design.fs_vertical_service_mpa) / es
    s_eff_mm = (
        0.70 * max(design.vertical.spacing_m, design.horizontal.spacing_m)
        + 0.30 * max(data.cover_inner_m, data.cover_outer_m)
    ) * 1000.0
    crack_width_est_mm = data.norm.service_crack_k_factor * eps_s * s_eff_mm
    crack_width_limit_mm = _crack_width_limit_mm(data)
    if crack_width_est_mm > crack_width_limit_mm:
        ok = False
        messages.append(
            f"Apertura de fisura estimada alta (w={crack_width_est_mm:.3f} mm > {crack_width_limit_mm:.3f} mm)."
        )
        recs.append("Incrementar espesor y/o reducir espaciamiento para cumplir control de fisura.")

    if crack_index > 1.0:
        ok = False
        messages.append(f"Indice preliminar de fisura alto (Icr={crack_index:.2f} > 1.00).")
        recs.append("Reducir espaciamiento y/o esfuerzo de acero para mejorar estanqueidad.")

    return ServiceCheckResult(
        ok=ok,
        messages=messages,
        recommendations=recs,
        crack_index=crack_index,
        crack_width_est_mm=crack_width_est_mm,
        crack_width_limit_mm=crack_width_limit_mm,
    )
