from __future__ import annotations

from dataclasses import dataclass

from wall.domain.models import ExposureClass, JointType, WallInput


@dataclass(frozen=True)
class ValidationIssue:
    field: str
    message: str
    blocking: bool


@dataclass(frozen=True)
class ValidationReport:
    issues: list[ValidationIssue]

    @property
    def is_valid(self) -> bool:
        return not any(i.blocking for i in self.issues)


def _min_cover(data: WallInput) -> float:
    if data.exposure == ExposureClass.SULFATES:
        return data.norm.min_cover_sulfates_m
    if data.exposure == ExposureClass.CHEMICAL:
        return data.norm.min_cover_chemical_m
    return data.norm.min_cover_normal_m


def validate_wall_input(data: WallInput) -> ValidationReport:
    issues: list[ValidationIssue] = []

    if data.wall_height_m <= 0:
        issues.append(
            ValidationIssue("wall_height_m", "La altura del muro debe ser mayor que 0.", True)
        )

    if data.water_height_max_m < 0:
        issues.append(
            ValidationIssue(
                "water_height_max_m", "La altura maxima de agua no puede ser negativa.", True
            )
        )
    if data.water_height_max_m > data.wall_height_m:
        issues.append(
            ValidationIssue(
                "water_height_max_m",
                "La altura maxima de agua no puede superar la altura util del muro.",
                True,
            )
        )
    if data.water_height_min_m < 0 or data.water_height_min_m > data.water_height_max_m:
        issues.append(
            ValidationIssue(
                "water_height_min_m",
                "La altura minima de agua debe estar entre 0 y la altura maxima de agua.",
                True,
            )
        )

    if data.thickness_m < data.norm.min_wall_thickness_m:
        issues.append(
            ValidationIssue(
                "thickness_m",
                f"Espesor menor al minimo tecnico ({data.norm.min_wall_thickness_m:.3f} m).",
                True,
            )
        )

    min_cover = _min_cover(data)
    if data.cover_inner_m < min_cover:
        issues.append(
            ValidationIssue(
                "cover_inner_m",
                f"Recubrimiento interior menor al minimo por exposicion ({min_cover:.3f} m).",
                True,
            )
        )
    if data.cover_outer_m < min_cover:
        issues.append(
            ValidationIssue(
                "cover_outer_m",
                f"Recubrimiento exterior menor al minimo por exposicion ({min_cover:.3f} m).",
                True,
            )
        )

    if data.joint_spacing_m <= 0:
        issues.append(
            ValidationIssue(
                "joint_spacing_m", "La separacion entre juntas debe ser mayor que 0.", True
            )
        )
    if data.joint_spacing_m > data.panel_length_m:
        issues.append(
            ValidationIssue(
                "joint_spacing_m",
                "La separacion entre juntas supera la longitud de pano (revisar criterio).",
                False,
            )
        )

    if data.ext_groundwater_height_m < 0:
        issues.append(
            ValidationIssue(
                "ext_groundwater_height_m",
                "El nivel freatico exterior no puede ser negativo.",
                True,
            )
        )
    if data.ext_groundwater_height_m > data.wall_height_m:
        issues.append(
            ValidationIssue(
                "ext_groundwater_height_m",
                "El nivel freatico exterior no puede superar la altura del muro.",
                True,
            )
        )

    if data.ka_soil_override is not None and not (0.10 <= data.ka_soil_override <= 0.90):
        issues.append(
            ValidationIssue(
                "ka_soil_override",
                "Ka fuera de rango tecnico sugerido (0.10 a 0.90).",
                True,
            )
        )
    if (
        data.gamma_soil_dry_kn_m3_override is not None
        and data.gamma_soil_dry_kn_m3_override <= 0
    ):
        issues.append(
            ValidationIssue(
                "gamma_soil_dry_kn_m3_override",
                "Gamma de suelo seco debe ser mayor que 0.",
                True,
            )
        )
    if (
        data.gamma_soil_sat_kn_m3_override is not None
        and data.gamma_soil_sat_kn_m3_override <= 0
    ):
        issues.append(
            ValidationIssue(
                "gamma_soil_sat_kn_m3_override",
                "Gamma de suelo saturado debe ser mayor que 0.",
                True,
            )
        )
    if (
        data.gamma_soil_dry_kn_m3_override is not None
        and data.gamma_soil_sat_kn_m3_override is not None
        and data.gamma_soil_sat_kn_m3_override < data.gamma_soil_dry_kn_m3_override
    ):
        issues.append(
            ValidationIssue(
                "gamma_soil_sat_kn_m3_override",
                "Gamma saturado no debe ser menor que gamma seco.",
                False,
            )
        )
    if (
        data.service_crack_width_limit_mm_override is not None
        and data.service_crack_width_limit_mm_override <= 0
    ):
        issues.append(
            ValidationIssue(
                "service_crack_width_limit_mm_override",
                "El limite de fisura de servicio debe ser mayor que 0.",
                True,
            )
        )
    if (
        data.service_max_steel_stress_mpa_override is not None
        and data.service_max_steel_stress_mpa_override <= 0
    ):
        issues.append(
            ValidationIssue(
                "service_max_steel_stress_mpa_override",
                "El limite de esfuerzo de acero en servicio debe ser mayor que 0.",
                True,
            )
        )

    if data.has_surcharge and data.surcharge_kpa <= 0:
        issues.append(
            ValidationIssue("surcharge_kpa", "Si existe sobrecarga, debe ser mayor que 0.", True)
        )
    if (not data.has_surcharge) and data.surcharge_kpa > 0:
        issues.append(
            ValidationIssue(
                "surcharge_kpa",
                "Hay valor de sobrecarga pero la opcion de sobrecarga esta desactivada.",
                False,
            )
        )

    if (
        data.norm.require_waterstop_on_expansion_joint
        and data.joint_type == JointType.EXPANSION
        and not data.has_waterstop
    ):
        issues.append(
            ValidationIssue(
                "has_waterstop",
                "Junta de expansion sin waterstop: no cumple la regla de estanqueidad configurada.",
                True,
            )
        )

    return ValidationReport(issues=issues)
