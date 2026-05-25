from __future__ import annotations

from dataclasses import dataclass

from beam.domain.models import BeamInput, SupportCondition


@dataclass(frozen=True)
class BeamCaseResult:
    case: str
    q_muro_kn_m: float
    q_super_kn_m: float
    q_total_kn_m: float
    m_knm: float
    v_kn: float


@dataclass(frozen=True)
class BeamLoadEnvelope:
    cases: list[BeamCaseResult]
    m_max_abs_knm: float
    v_max_abs_kn: float
    governing_m_case: str
    governing_v_case: str


def _coefs(cond: SupportCondition) -> tuple[float, float]:
    if cond == SupportCondition.SIMPLE:
        return 1.0 / 8.0, 1.0 / 2.0
    if cond == SupportCondition.CONTINUOUS:
        return 1.0 / 10.0, 1.0 / 2.0
    return 1.0 / 12.0, 3.0 / 8.0


def build_beam_load_envelope(data: BeamInput) -> BeamLoadEnvelope:
    c_m, c_v = _coefs(data.support_condition)
    base = max(0.0, data.wall_line_load_kn_m)
    if not data.tie_to_wall:
        base = 0.0

    # Beam role affects how much wall reaction reaches it in each operating case.
    if data.beam_type.value == "coronacion":
        cases_factor = {"lleno": 1.15, "vacio": 0.70, "freatico_alto": 1.25, "freatico_bajo": 0.90}
    elif data.beam_type.value == "basal":
        cases_factor = {"lleno": 0.95, "vacio": 0.85, "freatico_alto": 1.10, "freatico_bajo": 1.00}
    else:
        cases_factor = {"lleno": 1.00, "vacio": 0.75, "freatico_alto": 1.20, "freatico_bajo": 0.85}

    cases: list[BeamCaseResult] = []
    for case, f in cases_factor.items():
        q_muro = base * f
        q_total = q_muro + data.superimposed_line_load_kn_m
        m = q_total * (data.span_m**2) * c_m
        v = q_total * data.span_m * c_v
        cases.append(
            BeamCaseResult(
                case=case,
                q_muro_kn_m=q_muro,
                q_super_kn_m=data.superimposed_line_load_kn_m,
                q_total_kn_m=q_total,
                m_knm=m,
                v_kn=v,
            )
        )

    gm = max(cases, key=lambda x: abs(x.m_knm))
    gv = max(cases, key=lambda x: abs(x.v_kn))
    return BeamLoadEnvelope(
        cases=cases,
        m_max_abs_knm=abs(gm.m_knm),
        v_max_abs_kn=abs(gv.v_kn),
        governing_m_case=gm.case,
        governing_v_case=gv.case,
    )
