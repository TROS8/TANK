from __future__ import annotations

from dataclasses import asdict, dataclass
import json

from wall.checks.durability_check import DurabilityCheckResult
from wall.checks.service_check import ServiceCheckResult
from wall.domain.models import WallInput
from wall.engines.design_engine import WallDesignResult
from wall.engines.load_engine import LoadEnvelope
from wall.validation.rules import ValidationReport


@dataclass(frozen=True)
class WallTechnicalReport:
    data: dict

    def to_json(self) -> str:
        return json.dumps(self.data, ensure_ascii=True, indent=2, sort_keys=True)


def _status(ok: bool) -> str:
    return "Cumple" if ok else "No cumple"


def build_wall_technical_report(
    wall_input: WallInput,
    validation: ValidationReport,
    envelope: LoadEnvelope,
    design: WallDesignResult,
    service: ServiceCheckResult,
    durability: DurabilityCheckResult,
) -> WallTechnicalReport:
    resistance_ok = design.resistance_ok
    validation_ok = validation.is_valid
    global_ok = validation_ok and resistance_ok and service.ok and durability.ok

    governing_m_case = next(c for c in envelope.cases if c.case == envelope.governing_m_case)
    governing_v_case = next(c for c in envelope.cases if c.case == envelope.governing_v_case)

    result = {
        "status_global": _status(global_ok),
        "criteria": {
            "entrada": _status(validation_ok),
            "resistencia": _status(resistance_ok),
            "servicio": _status(service.ok),
            "durabilidad": _status(durability.ok),
        },
        "input_summary": {
            "wall_type": wall_input.wall_type.value,
            "top_support": wall_input.top_support.value,
            "wall_height_m": wall_input.wall_height_m,
            "water_height_max_m": wall_input.water_height_max_m,
            "panel_length_m": wall_input.panel_length_m,
            "thickness_m": wall_input.thickness_m,
            "f_c_mpa": wall_input.f_c_mpa,
            "fy_mpa": wall_input.fy_mpa,
            "exposure": wall_input.exposure.value,
            "ka_soil_effective": (
                wall_input.ka_soil_override
                if wall_input.ka_soil_override is not None
                else wall_input.norm.ka_soil
            ),
            "gamma_soil_dry_effective_kn_m3": (
                wall_input.gamma_soil_dry_kn_m3_override
                if wall_input.gamma_soil_dry_kn_m3_override is not None
                else wall_input.norm.gamma_soil_kn_m3
            ),
            "gamma_soil_sat_effective_kn_m3": (
                wall_input.gamma_soil_sat_kn_m3_override
                if wall_input.gamma_soil_sat_kn_m3_override is not None
                else wall_input.norm.gamma_soil_kn_m3 + 2.0
            ),
            "norm": wall_input.norm.code_name,
            "analysis_mode": wall_input.norm.analysis_mode,
        },
        "load_summary": {
            "governing_m_combo": envelope.governing_m_combo,
            "governing_v_combo": envelope.governing_v_combo,
            "governing_m_case": envelope.governing_m_case.value,
            "governing_v_case": envelope.governing_v_case.value,
            "m_max_abs_knm_per_m": envelope.m_max_abs_knm_per_m,
            "v_max_abs_kn_per_m": envelope.v_max_abs_kn_per_m,
            "governing_m_case_detail": asdict(governing_m_case),
            "governing_v_case_detail": asdict(governing_v_case),
            "uls_combinations": envelope.uls_combinations,
            "sls_combinations": envelope.sls_combinations,
            "critical_empty_high_gwt": {
                "case": "vacio_freatico_alto",
                "in_water_h_m": wall_input.water_height_min_m,
                "ext_gwt_h_m": wall_input.wall_height_m,
            },
        },
        "design_summary": {
            "as_vertical_req_mm2_per_m": design.as_vertical_req_mm2_per_m,
            "as_horizontal_req_mm2_per_m": design.as_horizontal_req_mm2_per_m,
            "vertical_per_face": asdict(design.vertical),
            "horizontal_per_face": asdict(design.horizontal),
            "fs_vertical_service_mpa": design.fs_vertical_service_mpa,
            "vu_kn_per_m": design.vu_kn_per_m,
            "phi_vc_kn_per_m": design.phi_vc_kn_per_m,
            "resistance_ok": design.resistance_ok,
            "resistance_messages": design.messages,
        },
        "validation_issues": [asdict(i) for i in validation.issues],
        "service_check": {
            "ok": service.ok,
            "messages": service.messages,
            "recommendations": service.recommendations,
            "crack_index": service.crack_index,
            "crack_width_est_mm": service.crack_width_est_mm,
            "crack_width_limit_mm": service.crack_width_limit_mm,
        },
        "service_criteria": {
            "crack_spacing_limit_m": min(
                wall_input.norm.max_spacing_m, wall_input.norm.service_crack_spacing_limit_m
            ),
            "crack_width_limit_normal_mm": wall_input.norm.service_crack_width_limit_normal_mm,
            "crack_width_limit_sulfates_mm": wall_input.norm.service_crack_width_limit_sulfates_mm,
            "crack_width_limit_chemical_mm": wall_input.norm.service_crack_width_limit_chemical_mm,
            "max_vertical_rho": wall_input.norm.service_max_rho_vertical,
            "max_steel_stress_mpa": (
                wall_input.service_max_steel_stress_mpa_override
                if wall_input.service_max_steel_stress_mpa_override is not None
                else wall_input.norm.service_max_steel_stress_mpa
            ),
            "crack_width_limit_effective_mm": service.crack_width_limit_mm,
        },
        "durability_check": {
            "ok": durability.ok,
            "messages": durability.messages,
            "recommendations": durability.recommendations,
        },
        "durability_criteria": {
            "min_cover_normal_m": wall_input.norm.min_cover_normal_m,
            "min_cover_sulfates_m": wall_input.norm.min_cover_sulfates_m,
            "min_cover_chemical_m": wall_input.norm.min_cover_chemical_m,
            "max_spacing_m": wall_input.norm.max_spacing_m,
            "require_waterstop_on_expansion_joint": wall_input.norm.require_waterstop_on_expansion_joint,
        },
        "recommendations": [
            *service.recommendations,
            *durability.recommendations,
            *design.messages,
        ],
    }
    return WallTechnicalReport(data=result)
