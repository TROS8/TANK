from __future__ import annotations

from dataclasses import dataclass
from math import pi

from roof.domain.models import RoofInput
from roof.engines.load_engine import RoofLoadResult


@dataclass(frozen=True)
class RoofRebar:
    diameter_mm: int
    spacing_m: float
    as_req_mm2_per_m: float
    as_prov_mm2_per_m: float


@dataclass(frozen=True)
class RoofDesignResult:
    top_x: RoofRebar
    top_y: RoofRebar
    vu_x_kn_per_m: float
    vu_y_kn_per_m: float
    phi_vc_kn_per_m: float
    resistance_ok: bool
    messages: list[str]


def _a_bar(d: int) -> float:
    return pi * d * d / 4.0


def _as_req(m_knm: float, data: RoofInput) -> float:
    d_mm = (data.thickness_m - data.cover_top_m) * 1000.0
    if d_mm <= 0:
        return float("inf")
    return abs(m_knm) * 1_000_000.0 / (data.norm.phi_flexure * data.fy_mpa * 0.9 * d_mm)


def _as_min(data: RoofInput) -> float:
    return data.norm.min_rho_horizontal * 1000.0 * (data.thickness_m * 1000.0)


def _pick(as_req: float, data: RoofInput) -> RoofRebar:
    req = max(as_req, _as_min(data))
    best: RoofRebar | None = None
    for d in data.norm.available_bar_diameters_mm:
        a = _a_bar(d)
        s = min(a / req, data.norm.max_spacing_m)
        prov = a / s
        if prov >= req:
            cand = RoofRebar(d, s, req, prov)
            if best is None or cand.diameter_mm < best.diameter_mm:
                best = cand
    if best:
        return best
    d = data.norm.available_bar_diameters_mm[-1]
    a = _a_bar(d)
    s = data.norm.max_spacing_m
    return RoofRebar(d, s, req, a / s)


def _phi_vc(data: RoofInput) -> float:
    b_mm = 1000.0
    d_mm = (data.thickness_m - data.cover_top_m) * 1000.0
    if d_mm <= 0:
        return 0.0
    return data.norm.phi_shear * (0.17 * (data.f_c_mpa**0.5) * b_mm * d_mm) / 1000.0


def design_roof_rebar(data: RoofInput, loads: RoofLoadResult) -> RoofDesignResult:
    rx = _pick(_as_req(loads.mx_knm_per_m, data), data)
    ry = _pick(_as_req(loads.my_knm_per_m, data), data)
    phi_vc = _phi_vc(data)
    ok = True
    msgs: list[str] = []
    if loads.vu_x_kn_per_m > phi_vc or loads.vu_y_kn_per_m > phi_vc:
        ok = False
        msgs.append("Cortante en tapa excede capacidad preliminar phi*Vc.")
    return RoofDesignResult(
        top_x=rx,
        top_y=ry,
        vu_x_kn_per_m=loads.vu_x_kn_per_m,
        vu_y_kn_per_m=loads.vu_y_kn_per_m,
        phi_vc_kn_per_m=phi_vc,
        resistance_ok=ok,
        messages=msgs,
    )
