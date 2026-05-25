from __future__ import annotations

from core.norm_catalog import get_norm_preset


def _pct(base: float, other: float) -> float:
    if base == 0:
        return 0.0
    return ((other - base) / base) * 100.0


def build_scenario_comparison(
    scenario_reports: dict[str, dict], base_key: str = "ACI_BASE"
) -> dict:
    base = scenario_reports[base_key]
    rows: list[dict] = []
    base_m = float(base["modules"]["wall"]["load_summary"]["m_max_abs_knm_per_m"])
    base_v = float(base["modules"]["wall"]["load_summary"]["v_max_abs_kn_per_m"])
    base_as = float(base["steel_proxy"]["total_as_req_mm2_per_m"])
    base_w = float(base["schedule"]["totals"]["weight_total_kg"])

    for k, rep in scenario_reports.items():
        m = float(rep["modules"]["wall"]["load_summary"]["m_max_abs_knm_per_m"])
        v = float(rep["modules"]["wall"]["load_summary"]["v_max_abs_kn_per_m"])
        as_tot = float(rep["steel_proxy"]["total_as_req_mm2_per_m"])
        w = float(rep["schedule"]["totals"]["weight_total_kg"])
        rows.append(
            {
                "scenario": k,
                "status_global": rep["status_global"],
                "m_wall_knm_per_m": m,
                "v_wall_kn_per_m": v,
                "as_total_mm2_per_m": as_tot,
                "weight_total_kg": w,
                "delta_m_pct_vs_base": _pct(base_m, m),
                "delta_v_pct_vs_base": _pct(base_v, v),
                "delta_as_pct_vs_base": _pct(base_as, as_tot),
                "delta_weight_pct_vs_base": _pct(base_w, w),
            }
        )

    best_weight = min(rows, key=lambda r: r["weight_total_kg"])["scenario"]
    best_status = [r["scenario"] for r in rows if r["status_global"] == "Cumple"]
    return {
        "base_scenario": base_key,
        "rows": rows,
        "insights": {
            "lowest_weight_scenario": best_weight,
            "scenarios_that_comply": best_status,
        },
    }


def clone_payload_with_norm(payload: dict, norm_name: str) -> dict:
    out = {
        "wall": dict(payload["wall"]),
        "slab": dict(payload["slab"]),
        "roof": dict(payload["roof"]),
        "beam": dict(payload["beam"]),
    }
    # validate preset exists
    get_norm_preset(norm_name)
    out["wall"]["norm_preset"] = norm_name
    out["slab"]["norm_preset"] = norm_name
    out["roof"]["norm_preset"] = norm_name
    out["beam"]["norm_preset"] = norm_name
    return out
