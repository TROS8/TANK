from __future__ import annotations

from dataclasses import dataclass
from math import pi

from slab.domain.models import SlabInput
from slab.engines.load_engine import SlabLoadResult


@dataclass(frozen=True)
class SlabRebar:
    diameter_mm: int
    spacing_m: float
    as_req_mm2_per_m: float
    as_prov_mm2_per_m: float


@dataclass(frozen=True)
class SlabDesignResult:
    bottom_x: SlabRebar
    bottom_y: SlabRebar
    vu_x_kn_per_m: float
    vu_y_kn_per_m: float
    phi_vc_kn_per_m: float
    resistance_ok: bool
    messages: list[str]


def _as_bar_mm2(d_mm: int) -> float:
    return pi * (d_mm**2) / 4.0


def _as_req(mu_knm: float, data: SlabInput) -> float:
    mu_nmm = abs(mu_knm) * 1_000_000.0
    d_mm = (data.thickness_m - data.cover_bottom_m) * 1000.0
    if d_mm <= 0:
        return float("inf")
    # preliminary flexural strip
    return mu_nmm / (data.norm.phi_flexure * data.fy_mpa * 0.9 * d_mm)


def _as_min(data: SlabInput) -> float:
    return data.norm.min_rho_horizontal * 1000.0 * (data.thickness_m * 1000.0)


def _pick(as_req_mm2_m: float, data: SlabInput) -> SlabRebar:
    req = max(as_req_mm2_m, _as_min(data))
    best: SlabRebar | None = None
    for d in data.norm.available_bar_diameters_mm:
        a = _as_bar_mm2(d)
        s = min(a / req, data.norm.max_spacing_m)
        prov = a / s
        if prov >= req:
            cand = SlabRebar(d, s, req, prov)
            if best is None or cand.diameter_mm < best.diameter_mm:
                best = cand
    if best is not None:
        return best
    d = data.norm.available_bar_diameters_mm[-1]
    a = _as_bar_mm2(d)
    s = data.norm.max_spacing_m
    return SlabRebar(d, s, req, a / s)


def _phi_vc(data: SlabInput) -> float:
    b_mm = 1000.0
    d_mm = (data.thickness_m - data.cover_bottom_m) * 1000.0
    if d_mm <= 0:
        return 0.0
    vc_n = 0.17 * (data.f_c_mpa**0.5) * b_mm * d_mm
    return data.norm.phi_shear * vc_n / 1000.0


def design_slab_rebar(data: SlabInput, loads: SlabLoadResult) -> SlabDesignResult:
    rb_x = _pick(_as_req(loads.mx_knm_per_m, data), data)
    rb_y = _pick(_as_req(loads.my_knm_per_m, data), data)
    phi_vc = _phi_vc(data)
    msgs: list[str] = []
    ok = True
    if loads.vu_x_kn_per_m > phi_vc or loads.vu_y_kn_per_m > phi_vc:
        ok = False
        msgs.append("Cortante en losa excede capacidad preliminar phi*Vc.")
    return SlabDesignResult(
        bottom_x=rb_x,
        bottom_y=rb_y,
        vu_x_kn_per_m=loads.vu_x_kn_per_m,
        vu_y_kn_per_m=loads.vu_y_kn_per_m,
        phi_vc_kn_per_m=phi_vc,
        resistance_ok=ok,
        messages=msgs,
    )
