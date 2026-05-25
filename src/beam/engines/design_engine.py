from __future__ import annotations

from dataclasses import dataclass
from math import pi

from beam.domain.models import BeamInput
from beam.engines.load_engine import BeamLoadEnvelope


@dataclass(frozen=True)
class BeamLongitudinal:
    diameter_mm: int
    bars: int
    as_req_mm2: float
    as_prov_mm2: float


@dataclass(frozen=True)
class BeamStirrups:
    diameter_mm: int
    spacing_m: float
    av_s_req_mm2_per_m: float
    av_s_prov_mm2_per_m: float


@dataclass(frozen=True)
class BeamDesignResult:
    longitudinal_top: BeamLongitudinal
    longitudinal_bottom: BeamLongitudinal
    stirrups: BeamStirrups
    fs_service_mpa: float
    vu_kn: float
    phi_vc_kn: float
    resistance_ok: bool
    messages: list[str]


def _a_bar(d: int) -> float:
    return pi * d * d / 4.0


def _as_min(data: BeamInput) -> float:
    return data.norm.min_rho_vertical * (data.section_b_m * 1000.0) * (data.section_h_m * 1000.0)


def _as_req(data: BeamInput, env: BeamLoadEnvelope) -> float:
    mu_nmm = env.m_max_abs_knm * 1_000_000.0
    d_mm = (data.section_h_m - data.cover_bottom_m) * 1000.0
    if d_mm <= 0:
        return float("inf")
    return mu_nmm / (max(1e-6, data.norm.phi_flexure) * data.fy_mpa * 0.9 * d_mm)


def _pick_longitudinal(data: BeamInput, as_req_mm2: float) -> BeamLongitudinal:
    req = max(as_req_mm2, _as_min(data))
    best: BeamLongitudinal | None = None
    for d in data.norm.available_bar_diameters_mm:
        a = _a_bar(d)
        for n in range(2, 13):
            prov = a * n
            if prov >= req:
                cand = BeamLongitudinal(diameter_mm=d, bars=n, as_req_mm2=req, as_prov_mm2=prov)
                if (
                    best is None
                    or cand.diameter_mm < best.diameter_mm
                    or (cand.diameter_mm == best.diameter_mm and cand.bars < best.bars)
                ):
                    best = cand
                break
    if best is not None:
        return best
    d = data.norm.available_bar_diameters_mm[-1]
    a = _a_bar(d)
    return BeamLongitudinal(diameter_mm=d, bars=12, as_req_mm2=req, as_prov_mm2=12 * a)


def _phi_vc_kn(data: BeamInput) -> float:
    b_mm = data.section_b_m * 1000.0
    d_mm = (data.section_h_m - data.cover_bottom_m) * 1000.0
    if d_mm <= 0 or b_mm <= 0:
        return 0.0
    vc_n = 0.17 * (data.f_c_mpa**0.5) * b_mm * d_mm
    return data.norm.phi_shear * vc_n / 1000.0


def _stirrups(data: BeamInput, env: BeamLoadEnvelope, phi_vc_kn: float) -> BeamStirrups:
    vu = env.v_max_abs_kn
    d_mm = (data.section_h_m - data.cover_bottom_m) * 1000.0
    fy = data.fy_mpa
    stirrup_diam = 8
    a_leg = _a_bar(stirrup_diam)
    av = 2.0 * a_leg
    if vu <= phi_vc_kn:
        s = min(data.norm.max_spacing_m, data.norm.beam_stirrup_confinement_spacing_max_m, 0.20)
        return BeamStirrups(stirrup_diam, s, 0.0, av / s)
    # preliminary Av/s demand from Vu-phiVc
    v_s_n = max(0.0, (vu - phi_vc_kn) * 1000.0 / max(1e-6, data.norm.phi_shear))
    av_s_req = v_s_n / max(1e-6, fy * d_mm) * 1000.0
    s_req = av / max(1e-6, av_s_req)
    s = max(0.05, min(s_req, data.norm.max_spacing_m))
    return BeamStirrups(stirrup_diam, s, av_s_req, av / s)


def design_beam_rebar(data: BeamInput, env: BeamLoadEnvelope) -> BeamDesignResult:
    as_req = _as_req(data, env)
    top = _pick_longitudinal(data, 0.5 * as_req)
    bot = _pick_longitudinal(data, as_req)
    phi_vc = _phi_vc_kn(data)
    st = _stirrups(data, env, phi_vc)

    d_mm = (data.section_h_m - data.cover_bottom_m) * 1000.0
    z_mm = 0.9 * d_mm
    fs = env.m_max_abs_knm * 1_000_000.0 / max(1e-6, bot.as_prov_mm2 * z_mm)

    msgs: list[str] = []
    ok = True
    if bot.as_prov_mm2 < as_req:
        ok = False
        msgs.append("Acero longitudinal inferior no cubre As requerida.")
    if env.v_max_abs_kn > phi_vc and st.av_s_prov_mm2_per_m < st.av_s_req_mm2_per_m:
        ok = False
        msgs.append("Estribos no cubren Av/s requerido para cortante.")
    if env.v_max_abs_kn > phi_vc:
        msgs.append("Se requiere diseño a cortante con estribos (Vu > phiVc).")

    return BeamDesignResult(
        longitudinal_top=top,
        longitudinal_bottom=bot,
        stirrups=st,
        fs_service_mpa=fs,
        vu_kn=env.v_max_abs_kn,
        phi_vc_kn=phi_vc,
        resistance_ok=ok,
        messages=msgs,
    )
