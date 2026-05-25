from __future__ import annotations

from dataclasses import dataclass
from math import pi

from wall.domain.models import WallInput
from wall.engines.load_engine import LoadEnvelope


@dataclass(frozen=True)
class RebarProposal:
    bar_diameter_mm: int
    spacing_m: float
    as_prov_mm2_per_m_per_face: float


@dataclass(frozen=True)
class WallDesignResult:
    as_vertical_req_mm2_per_m: float
    as_horizontal_req_mm2_per_m: float
    vertical: RebarProposal
    horizontal: RebarProposal
    fs_vertical_service_mpa: float
    vu_kn_per_m: float
    phi_vc_kn_per_m: float
    resistance_ok: bool
    messages: list[str]


def _as_bar_mm2(d_mm: int) -> float:
    return pi * (d_mm**2) / 4.0


def _as_required_vertical_mm2_per_m(data: WallInput, env: LoadEnvelope) -> float:
    # Solve phi*Mn(As)=Mu using rectangular stress block, b=1000 mm strip.
    mu_nmm_per_m = env.m_max_abs_knm_per_m * 1_000_000.0
    b_mm = 1000.0
    d_mm = (data.thickness_m - data.cover_inner_m) * 1000.0
    if d_mm <= 0:
        return float("inf")

    fy = data.fy_mpa
    fc = data.f_c_mpa
    phi = data.norm.phi_flexure

    def phi_mn(as_mm2: float) -> float:
        a_mm = (as_mm2 * fy) / (0.85 * fc * b_mm)
        if a_mm >= d_mm:
            return 0.0
        mn = as_mm2 * fy * (d_mm - a_mm / 2.0)
        return phi * mn

    # Monotonic bisection with expanding upper bound.
    lo = 0.0
    hi = 100.0
    while phi_mn(hi) < mu_nmm_per_m and hi < 1_000_000.0:
        hi *= 1.6
    if hi >= 1_000_000.0 and phi_mn(hi) < mu_nmm_per_m:
        return float("inf")

    for _ in range(80):
        mid = (lo + hi) / 2.0
        if phi_mn(mid) >= mu_nmm_per_m:
            hi = mid
        else:
            lo = mid
    return hi


def _as_min_vertical_mm2_per_m(data: WallInput) -> float:
    return data.norm.min_rho_vertical * 1000.0 * (data.thickness_m * 1000.0)


def _as_min_horizontal_mm2_per_m(data: WallInput) -> float:
    return data.norm.min_rho_horizontal * 1000.0 * (data.thickness_m * 1000.0)


def _pick_rebar(as_req_total_mm2_per_m: float, data: WallInput) -> RebarProposal:
    if as_req_total_mm2_per_m == float("inf"):
        d = data.norm.available_bar_diameters_mm[-1]
        a_bar = _as_bar_mm2(d)
        s_max = data.norm.max_spacing_m
        as_prov = a_bar * (1.0 / s_max)
        return RebarProposal(d, s_max, as_prov)

    # Total required is split by two faces
    as_req_per_face = as_req_total_mm2_per_m / 2.0
    s_max = data.norm.max_spacing_m
    best: RebarProposal | None = None

    for d in data.norm.available_bar_diameters_mm:
        a_bar = _as_bar_mm2(d)
        # Required spacing from As equation: As_prov = Abar * (1/s)
        s_req_m = a_bar / as_req_per_face
        s_use = min(s_req_m, s_max)
        as_prov = a_bar * (1.0 / s_use)
        if as_prov >= as_req_per_face:
            cand = RebarProposal(d, s_use, as_prov)
            if best is None:
                best = cand
            else:
                # Prefer smaller diameter; if same, larger spacing
                if cand.bar_diameter_mm < best.bar_diameter_mm:
                    best = cand
                elif (
                    cand.bar_diameter_mm == best.bar_diameter_mm and cand.spacing_m > best.spacing_m
                ):
                    best = cand

    if best is not None:
        return best

    # Fallback using largest bar at max spacing (will fail in checks, but deterministic output)
    d = data.norm.available_bar_diameters_mm[-1]
    a_bar = _as_bar_mm2(d)
    as_prov = a_bar * (1.0 / s_max)
    return RebarProposal(d, s_max, as_prov)


def _phi_vc_kn_per_m(data: WallInput) -> float:
    b_mm = 1000.0
    d_mm = (data.thickness_m - data.cover_inner_m) * 1000.0
    if d_mm <= 0:
        return 0.0
    vc_n = 0.17 * (data.f_c_mpa**0.5) * b_mm * d_mm
    return data.norm.phi_shear * vc_n / 1000.0


def design_wall_rebar(data: WallInput, env: LoadEnvelope) -> WallDesignResult:
    as_v_req = max(_as_required_vertical_mm2_per_m(data, env), _as_min_vertical_mm2_per_m(data))
    as_h_req = _as_min_horizontal_mm2_per_m(data)

    v_prop = _pick_rebar(as_v_req, data)
    h_prop = _pick_rebar(as_h_req, data)
    as_v_prov_total = v_prop.as_prov_mm2_per_m_per_face * 2.0
    d_eff_mm = 0.9 * (data.thickness_m - data.cover_inner_m) * 1000.0
    fs_service = (
        (env.m_max_abs_knm_per_m * 1_000_000.0) / (as_v_prov_total * d_eff_mm)
        if as_v_prov_total > 0 and d_eff_mm > 0
        else float("inf")
    )
    vu = env.v_max_abs_kn_per_m
    phi_vc = _phi_vc_kn_per_m(data)

    msgs: list[str] = []
    resistance_ok = True

    if as_v_prov_total < as_v_req:
        resistance_ok = False
        msgs.append("El armado vertical propuesto no cubre As requerida.")
    if (h_prop.as_prov_mm2_per_m_per_face * 2.0) < as_h_req:
        resistance_ok = False
        msgs.append("El armado horizontal propuesto no cubre As minima requerida.")
    if v_prop.spacing_m > data.norm.max_spacing_m or h_prop.spacing_m > data.norm.max_spacing_m:
        resistance_ok = False
        msgs.append("La separacion propuesta excede el maximo normativo.")
    if vu > phi_vc:
        resistance_ok = False
        msgs.append("El cortante demandado Vu excede la capacidad preliminar phi*Vc.")
    if as_v_req == float("inf"):
        resistance_ok = False
        msgs.append(
            "La demanda de momento excede el rango de la seccion para este modelo preliminar."
        )

    return WallDesignResult(
        as_vertical_req_mm2_per_m=as_v_req,
        as_horizontal_req_mm2_per_m=as_h_req,
        vertical=v_prop,
        horizontal=h_prop,
        fs_vertical_service_mpa=fs_service,
        vu_kn_per_m=vu,
        phi_vc_kn_per_m=phi_vc,
        resistance_ok=resistance_ok,
        messages=msgs,
    )
