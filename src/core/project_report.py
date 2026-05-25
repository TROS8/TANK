from __future__ import annotations


def _ok(flag: bool) -> str:
    return "Cumple" if flag else "No cumple"


def _module_trace(module: str, rep: dict) -> dict:
    ls = rep.get("load_summary", {})
    m_combo = ls.get("governing_m_combo") or ls.get("governing_m_case") or "N/A"
    v_combo = ls.get("governing_v_combo") or ls.get("governing_v_case") or "N/A"
    m_val = ls.get("m_max_abs_knm_per_m")
    if m_val is None:
        m_val = ls.get("m_max_abs_knm")
    v_val = ls.get("v_max_abs_kn_per_m")
    if v_val is None:
        v_val = ls.get("v_max_abs_kn")
    return {
        "module": module,
        "governing_m_combo": m_combo,
        "governing_v_combo": v_combo,
        "m_max_abs": m_val,
        "v_max_abs": v_val,
    }


def build_project_report(
    wall_report: dict,
    slab_report: dict,
    roof_report: dict,
    beam_report: dict,
    interaction_trace: dict | None = None,
) -> dict:
    wall_ok = wall_report.get("status_global") == "Cumple"
    slab_ok = slab_report.get("status_global") == "Cumple"
    roof_ok = roof_report.get("status_global") == "Cumple"
    beam_ok = beam_report.get("status_global") == "Cumple"
    global_ok = wall_ok and slab_ok and roof_ok and beam_ok

    # Preliminary total steel quantity proxy by required As (mm2/m)
    wall_as = wall_report.get("design_summary", {}).get(
        "as_vertical_req_mm2_per_m", 0.0
    ) + wall_report.get("design_summary", {}).get("as_horizontal_req_mm2_per_m", 0.0)
    slab_as = slab_report.get("design_summary", {}).get("bottom_x", {}).get(
        "as_req_mm2_per_m", 0.0
    ) + slab_report.get("design_summary", {}).get("bottom_y", {}).get("as_req_mm2_per_m", 0.0)
    roof_as = roof_report.get("design_summary", {}).get("top_x", {}).get(
        "as_req_mm2_per_m", 0.0
    ) + roof_report.get("design_summary", {}).get("top_y", {}).get("as_req_mm2_per_m", 0.0)
    beam_as = (
        beam_report.get("design_summary", {}).get("longitudinal_bottom", {}).get("as_req_mm2", 0.0)
    )

    return {
        "status_global": _ok(global_ok),
        "load_trace": {
            "rows": [
                _module_trace("wall", wall_report),
                _module_trace("slab", slab_report),
                _module_trace("roof", roof_report),
                _module_trace("beam", beam_report),
            ]
        },
        "support_conditions": {
            "wall_top_support": wall_report.get("input_summary", {}).get("top_support"),
            "roof_support_fixed": roof_report.get("input_summary", {}).get("support_fixed"),
            "beam_support_condition": beam_report.get("input_summary", {}).get("support_condition"),
        },
        "interaction_trace": interaction_trace or {},
        "criteria": {
            "muro": _ok(wall_ok),
            "losa": _ok(slab_ok),
            "tapa": _ok(roof_ok),
            "viga": _ok(beam_ok),
            "viga_constructivo": beam_report.get("criteria", {}).get("constructivo", "N/A"),
        },
        "steel_proxy": {
            "wall_as_req_mm2_per_m": wall_as,
            "slab_as_req_mm2_per_m": slab_as,
            "roof_as_req_mm2_per_m": roof_as,
            "beam_as_req_mm2": beam_as,
            "total_as_req_mm2_per_m": wall_as + slab_as + roof_as + beam_as,
        },
        "modules": {
            "wall": wall_report,
            "slab": slab_report,
            "roof": roof_report,
            "beam": beam_report,
        },
    }
