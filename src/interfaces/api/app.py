from __future__ import annotations

from pathlib import Path
from tempfile import NamedTemporaryFile

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.responses import FileResponse
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from core.norm_catalog import (
    CouplingRules,
    NormPresetError,
    get_coupling_rules,
    get_norm_preset,
    list_norm_presets,
)
from wall.checks.durability_check import check_durability
from wall.checks.service_check import check_serviceability
from wall.domain.models import ExposureClass, JointType, TopSupport, WallInput, WallType
from wall.engines.design_engine import design_wall_rebar
from wall.engines.load_engine import build_wall_load_envelope
from wall.reporting.pdf_exporter import export_wall_report_pdf
from wall.reporting.report_builder import build_wall_technical_report
from wall.reporting.drawing_svg import build_wall_drawings_svg
from wall.validation.rules import validate_wall_input
from slab.domain.models import SlabInput, SoilCondition
from slab.engines.load_engine import build_slab_loads
from slab.engines.design_engine import design_slab_rebar
from slab.checks.checks import check_slab
from slab.reporting.report_builder import build_slab_report
from roof.domain.models import RoofInput
from roof.engines.load_engine import build_roof_loads
from roof.engines.design_engine import design_roof_rebar
from roof.checks.checks import check_roof
from roof.reporting.report_builder import build_roof_report
from beam.domain.models import BeamInput, BeamType, SupportCondition
from beam.engines.load_engine import build_beam_load_envelope
from beam.engines.design_engine import design_beam_rebar
from beam.checks.checks import check_beam
from beam.reporting.report_builder import build_beam_report
from core.project_report import build_project_report
from core.project_pdf_exporter import export_project_report_pdf
from core.project_dxf_exporter import export_project_dxf
from core.draw2d_builder import build_draw2d_qc, get_draw2d_standard_metadata
from core.scenario_compare import build_scenario_comparison, clone_payload_with_norm
from core.project_constructive_model import build_project_constructive_model

app = FastAPI(title="Tank Wall API", version="0.1.0")
STATIC_DIR = Path(__file__).resolve().parents[1] / "web" / "static"
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

# Normas activas: se respeta el `norm_preset` enviado por UI/API.
# Para volver a un modo de desarrollo congelado, cambiar a True.
FREEZE_NORMS = False
FROZEN_NORM_PRESET = "ACI_BASE"


@app.get("/", include_in_schema=False)
def root() -> RedirectResponse:
    return RedirectResponse(url="/docs")


@app.get("/app", response_class=HTMLResponse, include_in_schema=False)
def app_page() -> str:
    return (STATIC_DIR / "index.html").read_text(encoding="utf-8")


class WallEvaluateRequest(BaseModel):
    wall_type: str = "longitudinal"
    wall_height_m: float = Field(..., gt=0)
    water_height_max_m: float = Field(..., ge=0)
    water_height_min_m: float = Field(..., ge=0)
    panel_length_m: float = Field(..., gt=0)
    thickness_m: float = Field(..., gt=0)
    top_support: str = "libre"
    f_c_mpa: float = Field(..., gt=0)
    fy_mpa: float = Field(..., gt=0)
    cover_inner_m: float = Field(..., ge=0)
    cover_outer_m: float = Field(..., ge=0)
    has_lateral_fill: bool = True
    has_surcharge: bool = False
    surcharge_kpa: float = 0.0
    ext_groundwater_height_m: float = Field(..., ge=0)
    joint_spacing_m: float = Field(..., gt=0)
    joint_type: str = "construccion"
    has_waterstop: bool = True
    draw_wall_curtains_2d: int = Field(2, ge=1, le=2)
    draw_wall_point_spacing_m: float | None = Field(None, gt=0)
    draw_corner_return_profile: str = "obra"
    draw_reference_mode: str = "referencia_exacta"
    draw_corner_m3_visible_per_corner: int = Field(3, ge=1, le=5)
    draw_corner_m3_leg_m: float | None = Field(None, gt=0)
    exposure: str = "normal"
    ka_soil_override: float | None = None
    gamma_soil_dry_kn_m3_override: float | None = None
    gamma_soil_sat_kn_m3_override: float | None = None
    service_crack_width_limit_mm_override: float | None = None
    service_max_steel_stress_mpa_override: float | None = None
    norm_preset: str = "ACI_BASE"


class SlabEvaluateRequest(BaseModel):
    span_x_m: float = Field(..., gt=0)
    span_y_m: float = Field(..., gt=0)
    thickness_m: float = Field(..., gt=0)
    f_c_mpa: float = Field(..., gt=0)
    fy_mpa: float = Field(..., gt=0)
    cover_bottom_m: float = Field(..., ge=0)
    cover_top_m: float = Field(..., ge=0)
    water_height_m: float = Field(..., ge=0)
    subgrade_kpa: float = Field(..., ge=0)
    soil_condition: str = "normal"
    norm_preset: str = "ACI_BASE"


class RoofEvaluateRequest(BaseModel):
    span_x_m: float = Field(..., gt=0)
    span_y_m: float = Field(..., gt=0)
    thickness_m: float = Field(..., gt=0)
    f_c_mpa: float = Field(..., gt=0)
    fy_mpa: float = Field(..., gt=0)
    cover_top_m: float = Field(..., ge=0)
    cover_bottom_m: float = Field(..., ge=0)
    live_load_kpa: float = Field(..., ge=0)
    superimposed_dead_kpa: float = Field(..., ge=0)
    support_fixed: bool = False
    show_roof_on_drawings: bool = True
    norm_preset: str = "ACI_BASE"


class ProjectEvaluateRequest(BaseModel):
    wall: WallEvaluateRequest
    slab: SlabEvaluateRequest
    roof: RoofEvaluateRequest
    beam: "BeamEvaluateRequest"


class ProjectCompareRequest(BaseModel):
    wall: WallEvaluateRequest
    slab: SlabEvaluateRequest
    roof: RoofEvaluateRequest
    beam: "BeamEvaluateRequest"
    scenarios: list[str] = ["ACI_BASE", "ACI_TECH", "ACI_SEVERO"]
    base_scenario: str = "ACI_BASE"


class BeamEvaluateRequest(BaseModel):
    beam_type: str = "coronacion"
    span_m: float = Field(..., gt=0)
    section_b_m: float = Field(..., gt=0)
    section_h_m: float = Field(..., gt=0)
    f_c_mpa: float = Field(..., gt=0)
    fy_mpa: float = Field(..., gt=0)
    cover_top_m: float = Field(..., ge=0)
    cover_bottom_m: float = Field(..., ge=0)
    support_condition: str = "continua"
    exposure: str = "normal"
    has_waterstop_at_joint: bool = True
    tie_to_wall: bool = True
    show_beam_on_drawings: bool = True
    wall_line_load_kn_m: float = Field(0.0, ge=0)
    superimposed_line_load_kn_m: float = Field(0.0, ge=0)
    joint_type: str = "construccion"
    norm_preset: str = "ACI_BASE"


def _beam_load_coupling_trace(
    wall_report: dict, beam_req_input: BeamEvaluateRequest, beam_req_effective: BeamEvaluateRequest, coupling: CouplingRules
) -> dict:
    wall_v = float(wall_report.get("load_summary", {}).get("v_max_abs_kn_per_m", 0.0))
    base_fac = coupling.beam_type_base_factors.get(beam_req_effective.beam_type, 0.50)
    sup_mult = coupling.support_load_multipliers.get(beam_req_effective.support_condition, 1.00)
    fac = base_fac * sup_mult
    if not beam_req_effective.tie_to_wall:
        mode = "disabled"
    elif beam_req_input.wall_line_load_kn_m > 0:
        mode = "manual_input"
    else:
        mode = "auto_from_wall"
    return {
        "mode": mode,
        "tie_to_wall": beam_req_effective.tie_to_wall,
        "wall_v_ref_kn_per_m": wall_v,
        "beam_type_base_factor": base_fac,
        "support_load_multiplier": sup_mult,
        "effective_factor": fac,
        "derived_wall_line_load_kn_m": wall_v * fac,
        "effective_wall_line_load_kn_m": beam_req_effective.wall_line_load_kn_m,
    }


def _derive_wall_line_load_for_beam(
    wall_report: dict, beam_req: BeamEvaluateRequest, coupling: CouplingRules
) -> float:
    wall_v = float(wall_report.get("load_summary", {}).get("v_max_abs_kn_per_m", 0.0))
    base_fac = coupling.beam_type_base_factors.get(beam_req.beam_type, 0.50)
    sup_mult = coupling.support_load_multipliers.get(beam_req.support_condition, 1.00)
    fac = base_fac * sup_mult
    return wall_v * fac


def _couple_beam_with_wall(
    wall_report: dict, beam_req: BeamEvaluateRequest, coupling: CouplingRules
) -> BeamEvaluateRequest:
    if not beam_req.tie_to_wall:
        return beam_req
    if beam_req.wall_line_load_kn_m > 0:
        return beam_req
    q = _derive_wall_line_load_for_beam(wall_report, beam_req, coupling)
    return beam_req.model_copy(update={"wall_line_load_kn_m": q})


def _effective_wall_top_support_from_beam(
    wall_req: WallEvaluateRequest, beam_req: BeamEvaluateRequest, coupling: CouplingRules
) -> str:
    if not beam_req.tie_to_wall:
        return wall_req.top_support
    if beam_req.beam_type != "coronacion":
        return wall_req.top_support
    base_stiff = beam_req.section_b_m * (beam_req.section_h_m**3) / max(beam_req.span_m, 1e-6)
    beam_type_mult = coupling.beam_type_stiffness_multipliers.get(beam_req.beam_type, 0.70)
    support_mult = coupling.support_stiffness_multipliers.get(beam_req.support_condition, 1.00)
    stiff = base_stiff * beam_type_mult * support_mult
    if beam_req.support_condition == "empotrada" and stiff >= coupling.threshold_empotrado:
        return "empotrado"
    if beam_req.support_condition in {"empotrada", "continua"} and stiff >= coupling.threshold_articulado:
        return "articulado"
    return wall_req.top_support


def _support_coupling_trace(
    wall_req: WallEvaluateRequest, beam_req: BeamEvaluateRequest, coupling: CouplingRules
) -> dict:
    base_stiff = beam_req.section_b_m * (beam_req.section_h_m**3) / max(beam_req.span_m, 1e-6)
    beam_type_mult = coupling.beam_type_stiffness_multipliers.get(beam_req.beam_type, 0.70)
    support_mult = coupling.support_stiffness_multipliers.get(beam_req.support_condition, 1.00)
    stiff = base_stiff * beam_type_mult * support_mult
    effective = _effective_wall_top_support_from_beam(wall_req, beam_req, coupling)
    eligible = bool(beam_req.tie_to_wall and beam_req.beam_type == "coronacion")
    return {
        "eligible": eligible,
        "base_stiffness_index": base_stiff,
        "beam_type_stiffness_multiplier": beam_type_mult,
        "support_stiffness_multiplier": support_mult,
        "effective_stiffness_index": stiff,
        "threshold_articulado": coupling.threshold_articulado,
        "threshold_empotrado": coupling.threshold_empotrado,
        "resulting_top_support": effective,
    }


def _couple_wall_with_beam(
    wall_req: WallEvaluateRequest, beam_req: BeamEvaluateRequest, coupling: CouplingRules
) -> WallEvaluateRequest:
    new_support = _effective_wall_top_support_from_beam(wall_req, beam_req, coupling)
    if new_support == wall_req.top_support:
        return wall_req
    return wall_req.model_copy(update={"top_support": new_support})


def _to_domain(req: WallEvaluateRequest) -> WallInput:
    try:
        norm = get_norm_preset(FROZEN_NORM_PRESET if FREEZE_NORMS else req.norm_preset)
        return WallInput(
            wall_type=WallType(req.wall_type),
            wall_height_m=req.wall_height_m,
            water_height_max_m=req.water_height_max_m,
            water_height_min_m=req.water_height_min_m,
            panel_length_m=req.panel_length_m,
            thickness_m=req.thickness_m,
            top_support=TopSupport(req.top_support),
            f_c_mpa=req.f_c_mpa,
            fy_mpa=req.fy_mpa,
            cover_inner_m=req.cover_inner_m,
            cover_outer_m=req.cover_outer_m,
            has_lateral_fill=req.has_lateral_fill,
            has_surcharge=req.has_surcharge,
            surcharge_kpa=req.surcharge_kpa,
            ext_groundwater_height_m=req.ext_groundwater_height_m,
            joint_spacing_m=req.joint_spacing_m,
            joint_type=JointType(req.joint_type),
            has_waterstop=req.has_waterstop,
            exposure=ExposureClass(req.exposure),
            ka_soil_override=req.ka_soil_override,
            gamma_soil_dry_kn_m3_override=req.gamma_soil_dry_kn_m3_override,
            gamma_soil_sat_kn_m3_override=req.gamma_soil_sat_kn_m3_override,
            service_crack_width_limit_mm_override=req.service_crack_width_limit_mm_override,
            service_max_steel_stress_mpa_override=req.service_max_steel_stress_mpa_override,
            norm=norm,
        )
    except (ValueError, NormPresetError) as exc:
        raise HTTPException(status_code=400, detail=f"Valor invalido en input: {exc}") from exc


def _run_pipeline(req: WallEvaluateRequest) -> dict:
    data = _to_domain(req)
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)
    return build_wall_technical_report(data, validation, envelope, design, service, durability).data


def _run_pipeline_parts(req: WallEvaluateRequest) -> tuple[WallInput, dict]:
    data = _to_domain(req)
    validation = validate_wall_input(data)
    envelope = build_wall_load_envelope(data)
    design = design_wall_rebar(data, envelope)
    service = check_serviceability(data, design)
    durability = check_durability(data, design)
    report = build_wall_technical_report(
        data, validation, envelope, design, service, durability
    ).data
    drawings = build_wall_drawings_svg(data, design)
    return data, {"report": report, "drawings": drawings}


@app.get("/norms")
def get_norms() -> dict:
    if FREEZE_NORMS:
        return {
            "norm_presets": [FROZEN_NORM_PRESET],
            "frozen": True,
            "message": "Normas congeladas temporalmente para desarrollo funcional.",
        }
    return {"norm_presets": list_norm_presets(), "frozen": False}


@app.get("/project/contract")
def get_project_contract() -> dict:
    return {
        "name": "rectangular_project_contract_v1",
        "scope": "Solo tanque rectangular",
        "request": {
            "wall": [
                "wall_type",
                "wall_height_m",
                "water_height_max_m",
                "water_height_min_m",
                "panel_length_m",
                "thickness_m",
                "top_support",
                "f_c_mpa",
                "fy_mpa",
                "cover_inner_m",
                "cover_outer_m",
                "has_lateral_fill",
                "has_surcharge",
                "surcharge_kpa",
                "ext_groundwater_height_m",
                "joint_spacing_m",
                "joint_type",
                "has_waterstop",
                "draw_wall_curtains_2d",
                "draw_wall_point_spacing_m",
                "draw_corner_return_profile",
                "draw_reference_mode",
                "draw_corner_m3_visible_per_corner",
                "draw_corner_m3_leg_m",
                "exposure",
                "ka_soil_override",
                "gamma_soil_dry_kn_m3_override",
                "gamma_soil_sat_kn_m3_override",
                "service_crack_width_limit_mm_override",
                "service_max_steel_stress_mpa_override",
                "norm_preset",
            ],
            "slab": [
                "span_x_m",
                "span_y_m",
                "thickness_m",
                "f_c_mpa",
                "fy_mpa",
                "cover_bottom_m",
                "cover_top_m",
                "water_height_m",
                "subgrade_kpa",
                "soil_condition",
                "norm_preset",
            ],
            "roof": [
                "span_x_m",
                "span_y_m",
                "thickness_m",
                "f_c_mpa",
                "fy_mpa",
                "cover_top_m",
                "cover_bottom_m",
                "live_load_kpa",
                "superimposed_dead_kpa",
                "support_fixed",
                "show_roof_on_drawings",
                "norm_preset",
            ],
            "beam": [
                "beam_type",
                "span_m",
                "section_b_m",
                "section_h_m",
                "f_c_mpa",
                "fy_mpa",
                "cover_top_m",
                "cover_bottom_m",
                "support_condition",
                "exposure",
                "has_waterstop_at_joint",
                "tie_to_wall",
                "show_beam_on_drawings",
                "wall_line_load_kn_m",
                "superimposed_line_load_kn_m",
                "joint_type",
                "norm_preset",
            ],
        },
        "responses": {
            "/project/evaluate": [
                "status_global",
                "criteria",
                "steel_proxy",
                "modules",
                "support_conditions",
                "load_trace",
                "interaction_trace",
                "schedule",
                "consistency",
                "clash_check",
                "constructive_model",
            ],
            "/project/draw2d": ["views", "legend", "dimensions", "schedule", "visual_toggles"],
            "/project/draw3d": ["meshes", "rebars", "instances", "clash_check", "visual_toggles"],
            "/project/report/pdf": ["application/pdf"],
            "/project/report/dxf": ["application/dxf"],
        },
    }


def _filter_schedule_for_drawing(schedule: dict, show_roof: bool, show_beam: bool) -> dict:
    items = list((schedule or {}).get("items", []))
    out_items: list[dict] = []
    for it in items:
        element = str(it.get("element", "")).lower()
        item_id = str(it.get("item_id", ""))
        if (not show_roof) and (element == "tapa" or item_id.startswith("R-")):
            continue
        if (not show_beam) and (element == "viga" or item_id.startswith("B-")):
            continue
        out_items.append(it)

    by_element: dict[str, float] = {}
    by_diameter: dict[str, float] = {}
    total_weight = 0.0
    for it in out_items:
        w = float(it.get("weight_total_kg", 0.0))
        total_weight += w
        el = str(it.get("element", ""))
        by_element[el] = by_element.get(el, 0.0) + w
        dkey = f"{int(round(float(it.get('diameter_mm', 0.0))))}mm"
        by_diameter[dkey] = by_diameter.get(dkey, 0.0) + w

    out = dict(schedule or {})
    out["items"] = out_items
    out["totals"] = {
        "weight_total_kg": total_weight,
        "by_element_kg": by_element,
        "by_diameter_kg": by_diameter,
    }
    return out


def _filter_draw3d_for_drawing(draw3d: dict, show_roof: bool, show_beam: bool) -> dict:
    meshes = list((draw3d or {}).get("meshes", []))
    rebars = list((draw3d or {}).get("rebars", []))
    instances = list((draw3d or {}).get("instances", []))
    if not show_roof:
        meshes = [m for m in meshes if str(m.get("id", "")) != "roof"]
        rebars = [rb for rb in rebars if not str(rb.get("family", rb.get("item_id", ""))).startswith("R-")]
        instances = [it for it in instances if not str(it.get("family", "")).startswith("R-")]
    if not show_beam:
        meshes = [m for m in meshes if str(m.get("id", "")) != "beam"]
        rebars = [rb for rb in rebars if not str(rb.get("family", rb.get("item_id", ""))).startswith("B-")]
        instances = [it for it in instances if not str(it.get("family", "")).startswith("B-")]
    return {"meshes": meshes, "rebars": rebars, "instances": instances}


@app.post("/wall/evaluate")
def evaluate_wall(req: WallEvaluateRequest) -> dict:
    return _run_pipeline(req)


@app.post("/wall/drawings")
def wall_drawings(req: WallEvaluateRequest) -> dict:
    _, out = _run_pipeline_parts(req)
    return {
        "status_global": out["report"].get("status_global"),
        "criteria": out["report"].get("criteria", {}),
        "drawings": out["drawings"],
    }


@app.post("/slab/evaluate")
def evaluate_slab(req: SlabEvaluateRequest) -> dict:
    try:
        norm = get_norm_preset(FROZEN_NORM_PRESET if FREEZE_NORMS else req.norm_preset)
        data = SlabInput(
            span_x_m=req.span_x_m,
            span_y_m=req.span_y_m,
            thickness_m=req.thickness_m,
            f_c_mpa=req.f_c_mpa,
            fy_mpa=req.fy_mpa,
            cover_bottom_m=req.cover_bottom_m,
            cover_top_m=req.cover_top_m,
            water_height_m=req.water_height_m,
            subgrade_kpa=req.subgrade_kpa,
            soil_condition=SoilCondition(req.soil_condition),
            norm=norm,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    loads = build_slab_loads(data)
    design = design_slab_rebar(data, loads)
    checks = check_slab(data, design)
    return build_slab_report(data, loads, design, checks)


@app.post("/roof/evaluate")
def evaluate_roof(req: RoofEvaluateRequest) -> dict:
    try:
        norm = get_norm_preset(FROZEN_NORM_PRESET if FREEZE_NORMS else req.norm_preset)
        data = RoofInput(
            span_x_m=req.span_x_m,
            span_y_m=req.span_y_m,
            thickness_m=req.thickness_m,
            f_c_mpa=req.f_c_mpa,
            fy_mpa=req.fy_mpa,
            cover_top_m=req.cover_top_m,
            cover_bottom_m=req.cover_bottom_m,
            live_load_kpa=req.live_load_kpa,
            superimposed_dead_kpa=req.superimposed_dead_kpa,
            support_fixed=req.support_fixed,
            norm=norm,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    loads = build_roof_loads(data)
    design = design_roof_rebar(data, loads)
    checks = check_roof(data, design)
    return build_roof_report(data, loads, design, checks)


@app.post("/beam/evaluate")
def evaluate_beam(req: BeamEvaluateRequest) -> dict:
    try:
        norm = get_norm_preset(FROZEN_NORM_PRESET if FREEZE_NORMS else req.norm_preset)
        data = BeamInput(
            beam_type=BeamType(req.beam_type),
            span_m=req.span_m,
            section_b_m=req.section_b_m,
            section_h_m=req.section_h_m,
            f_c_mpa=req.f_c_mpa,
            fy_mpa=req.fy_mpa,
            cover_top_m=req.cover_top_m,
            cover_bottom_m=req.cover_bottom_m,
            support_condition=SupportCondition(req.support_condition),
            exposure=ExposureClass(req.exposure),
            has_waterstop_at_joint=req.has_waterstop_at_joint,
            tie_to_wall=req.tie_to_wall,
            wall_line_load_kn_m=req.wall_line_load_kn_m,
            superimposed_line_load_kn_m=req.superimposed_line_load_kn_m,
            joint_type=JointType(req.joint_type),
            norm=norm,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    loads = build_beam_load_envelope(data)
    design = design_beam_rebar(data, loads)
    checks = check_beam(data, design)
    return build_beam_report(data, loads, design, checks)


@app.post("/project/evaluate")
def evaluate_project(req: ProjectEvaluateRequest) -> dict:
    wall_req_1 = req.wall
    try:
        coupling = get_coupling_rules(FROZEN_NORM_PRESET if FREEZE_NORMS else req.beam.norm_preset)
    except NormPresetError as exc:
        raise HTTPException(status_code=400, detail=f"Valor invalido en input: {exc}") from exc
    wall_report = evaluate_wall(wall_req_1)
    coupled_beam_req = _couple_beam_with_wall(wall_report, req.beam, coupling)
    slab_report = evaluate_slab(req.slab)
    roof_report = evaluate_roof(req.roof)
    beam_report = evaluate_beam(coupled_beam_req)
    wall_req_2 = _couple_wall_with_beam(wall_req_1, coupled_beam_req, coupling)
    if wall_req_2.top_support != wall_req_1.top_support:
        wall_report = evaluate_wall(wall_req_2)
        coupled_beam_req = _couple_beam_with_wall(wall_report, coupled_beam_req, coupling)
        beam_report = evaluate_beam(coupled_beam_req)
    load_trace = _beam_load_coupling_trace(wall_report, req.beam, coupled_beam_req, coupling)
    support_trace = _support_coupling_trace(wall_req_1, coupled_beam_req, coupling)
    interaction_trace = {
        "norm_preset": FROZEN_NORM_PRESET if FREEZE_NORMS else req.beam.norm_preset,
        "wall_top_support_initial": wall_req_1.top_support,
        "wall_top_support_effective": wall_req_2.top_support,
        "beam_wall_line_load_input": req.beam.wall_line_load_kn_m,
        "beam_wall_line_load_effective": coupled_beam_req.wall_line_load_kn_m,
        "beam_coupling": load_trace,
        "support_coupling": support_trace,
        "coupling_applied": (
            wall_req_2.top_support != wall_req_1.top_support
            or coupled_beam_req.wall_line_load_kn_m != req.beam.wall_line_load_kn_m
        ),
    }
    project = build_project_report(
        wall_report,
        slab_report,
        roof_report,
        beam_report,
        interaction_trace=interaction_trace,
    )
    constructive_model = build_project_constructive_model(project, request_trace=req.model_dump())
    project["schedule"] = constructive_model["schedule"]
    project["consistency"] = constructive_model["consistency"]
    project["clash_check"] = constructive_model["clash_check"]
    project["constructive_model"] = constructive_model
    return project


@app.post("/project/draw2d")
def draw2d_project(req: ProjectEvaluateRequest) -> dict:
    project = evaluate_project(req)
    constructive = project.get("constructive_model", {})
    geometry = constructive.get("geometry", {})
    views = constructive.get("draw2d", {})
    qc = build_draw2d_qc(geometry, views)
    show_roof = bool(req.roof.show_roof_on_drawings)
    show_beam = bool(req.beam.show_beam_on_drawings)
    schedule_view = _filter_schedule_for_drawing(
        project.get("schedule", {}),
        show_roof=show_roof,
        show_beam=show_beam,
    )
    return {
        "engine": "ezdxf-cad2d-v3-corner-nodes",
        "drawing_standard": get_draw2d_standard_metadata(),
        "drawing_qc": qc,
        "visual_toggles": {"show_roof_on_drawings": show_roof, "show_beam_on_drawings": show_beam},
        "views": views,
        "legend": geometry.get("legend", []),
        "dimensions": geometry.get("dimensions", []),
        "schedule": schedule_view,
    }


@app.post("/project/draw3d")
def draw3d_project(req: ProjectEvaluateRequest) -> dict:
    project = evaluate_project(req)
    constructive = project.get("constructive_model", {})
    draw3d = _filter_draw3d_for_drawing(
        constructive.get("draw3d", {}),
        show_roof=bool(req.roof.show_roof_on_drawings),
        show_beam=bool(req.beam.show_beam_on_drawings),
    )
    return {
        "meshes": draw3d.get("meshes", []),
        "rebars": draw3d.get("rebars", []),
        "instances": draw3d.get("instances", []),
        "visual_toggles": {
            "show_roof_on_drawings": bool(req.roof.show_roof_on_drawings),
            "show_beam_on_drawings": bool(req.beam.show_beam_on_drawings),
        },
        "clash_check": project.get("clash_check", {}),
    }


@app.post("/project/report/pdf")
def evaluate_project_pdf(req: ProjectEvaluateRequest) -> FileResponse:
    project = evaluate_project(req)
    with NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp_path = Path(tmp.name)
    export_project_report_pdf(project, tmp_path)
    return FileResponse(path=tmp_path, media_type="application/pdf", filename="project_report.pdf")


@app.post("/project/report/dxf")
def evaluate_project_dxf(req: ProjectEvaluateRequest) -> FileResponse:
    project = evaluate_project(req)
    constructive = project.get("constructive_model", {})
    with NamedTemporaryFile(delete=False, suffix=".dxf") as tmp:
        tmp_path = Path(tmp.name)
    try:
        export_project_dxf(constructive, tmp_path)
    except RuntimeError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return FileResponse(path=tmp_path, media_type="application/dxf", filename="project_plan.dxf")


@app.post("/project/compare")
def compare_project_scenarios(req: ProjectCompareRequest) -> dict:
    payload = req.model_dump()
    scenario_reports: dict[str, dict] = {}
    for s in req.scenarios:
        p = clone_payload_with_norm(payload, s)
        scenario_reports[s] = evaluate_project(ProjectEvaluateRequest(**p))
    return build_scenario_comparison(scenario_reports, base_key=req.base_scenario)


@app.post("/wall/report/pdf")
def evaluate_wall_pdf(req: WallEvaluateRequest) -> FileResponse:
    report_data = _run_pipeline(req)
    with NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
        tmp_path = Path(tmp.name)
    from wall.reporting.report_builder import WallTechnicalReport

    export_wall_report_pdf(WallTechnicalReport(report_data), tmp_path)
    return FileResponse(path=tmp_path, media_type="application/pdf", filename="wall_report.pdf")


ProjectEvaluateRequest.model_rebuild()
ProjectCompareRequest.model_rebuild()
