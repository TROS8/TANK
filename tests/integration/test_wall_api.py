from fastapi.testclient import TestClient
import importlib.util
import tempfile
from pathlib import Path
import pytest

from interfaces.api.app import app


def _payload() -> dict:
    return {
        "wall_type": "longitudinal",
        "wall_height_m": 4.0,
        "water_height_max_m": 3.8,
        "water_height_min_m": 0.0,
        "panel_length_m": 6.0,
        "thickness_m": 0.3,
        "top_support": "libre",
        "f_c_mpa": 28.0,
        "fy_mpa": 420.0,
        "cover_inner_m": 0.05,
        "cover_outer_m": 0.05,
        "has_lateral_fill": True,
        "has_surcharge": False,
        "surcharge_kpa": 0.0,
        "ext_groundwater_height_m": 1.0,
        "joint_spacing_m": 4.0,
        "joint_type": "construccion",
        "has_waterstop": True,
        "exposure": "normal",
        "norm_preset": "ACI_BASE",
    }


def _beam_payload() -> dict:
    return {
        "beam_type": "coronacion",
        "span_m": 6.0,
        "section_b_m": 0.30,
        "section_h_m": 0.50,
        "f_c_mpa": 28.0,
        "fy_mpa": 420.0,
        "cover_top_m": 0.05,
        "cover_bottom_m": 0.05,
        "support_condition": "continua",
        "exposure": "normal",
        "has_waterstop_at_joint": True,
        "tie_to_wall": True,
        "wall_line_load_kn_m": 25.0,
        "superimposed_line_load_kn_m": 5.0,
        "joint_type": "construccion",
        "norm_preset": "ACI_BASE",
    }


def test_get_norms() -> None:
    client = TestClient(app)
    res = client.get("/norms")
    assert res.status_code == 200
    body = res.json()
    assert "norm_presets" in body
    assert "ACI_BASE" in body["norm_presets"]


def test_frontend_app_page_served() -> None:
    client = TestClient(app)
    res = client.get("/app")
    assert res.status_code == 200
    assert "Evaluador De Muro Estructural" in res.text


def test_evaluate_wall_returns_report() -> None:
    client = TestClient(app)
    res = client.post("/wall/evaluate", json=_payload())
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "criteria" in body
    assert body["criteria"]["entrada"] in {"Cumple", "No cumple"}
    assert "governing_m_combo" in body["load_summary"]
    assert "uls_combinations" in body["load_summary"]


def test_wall_drawings_returns_three_svg_views() -> None:
    client = TestClient(app)
    res = client.post("/wall/drawings", json=_payload())
    assert res.status_code == 200
    body = res.json()
    assert "drawings" in body
    drawings = body["drawings"]
    assert set(drawings.keys()) == {"elevacion", "planta", "corte"}
    assert "<svg" in drawings["elevacion"]


def test_evaluate_wall_pdf_returns_pdf() -> None:
    client = TestClient(app)
    res = client.post("/wall/report/pdf", json=_payload())
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 0


def test_invalid_norm_returns_400() -> None:
    client = TestClient(app)
    payload = _payload()
    payload["norm_preset"] = "NO_EXISTE"
    res = client.post("/wall/evaluate", json=payload)
    assert res.status_code == 400


def test_evaluate_slab_returns_report() -> None:
    client = TestClient(app)
    payload = {
        "span_x_m": 6.0,
        "span_y_m": 4.0,
        "thickness_m": 0.3,
        "f_c_mpa": 28.0,
        "fy_mpa": 420.0,
        "cover_bottom_m": 0.05,
        "cover_top_m": 0.05,
        "water_height_m": 3.0,
        "subgrade_kpa": 10.0,
        "soil_condition": "normal",
        "norm_preset": "ACI_BASE",
    }
    res = client.post("/slab/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "criteria" in body
    assert "governing_m_combo" in body["load_summary"]
    assert "uls_combinations" in body["load_summary"]


def test_evaluate_roof_returns_report() -> None:
    client = TestClient(app)
    payload = {
        "span_x_m": 6.0,
        "span_y_m": 4.0,
        "thickness_m": 0.2,
        "f_c_mpa": 28.0,
        "fy_mpa": 420.0,
        "cover_top_m": 0.04,
        "cover_bottom_m": 0.04,
        "live_load_kpa": 2.0,
        "superimposed_dead_kpa": 1.0,
        "support_fixed": False,
        "norm_preset": "ACI_BASE",
    }
    res = client.post("/roof/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "criteria" in body
    assert "governing_m_combo" in body["load_summary"]
    assert "uls_combinations" in body["load_summary"]


def test_evaluate_beam_returns_report() -> None:
    client = TestClient(app)
    res = client.post("/beam/evaluate", json=_beam_payload())
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "criteria" in body


def test_evaluate_project_returns_integrated_report() -> None:
    client = TestClient(app)
    payload = {
        "wall": _payload(),
        "slab": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.3,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_bottom_m": 0.05,
            "cover_top_m": 0.05,
            "water_height_m": 3.0,
            "subgrade_kpa": 10.0,
            "soil_condition": "normal",
            "norm_preset": "ACI_BASE",
        },
        "roof": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.2,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.04,
            "cover_bottom_m": 0.04,
            "live_load_kpa": 2.0,
            "superimposed_dead_kpa": 1.0,
            "support_fixed": False,
            "norm_preset": "ACI_BASE",
        },
        "beam": _beam_payload(),
    }
    res = client.post("/project/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "status_global" in body
    assert "criteria" in body
    assert "steel_proxy" in body
    assert "schedule" in body
    assert "items" in body["schedule"]
    assert "totals" in body["schedule"]
    assert "clash_check" in body
    assert "ok" in body["clash_check"]
    assert "support_conditions" in body
    assert "load_trace" in body
    assert len(body["load_trace"]["rows"]) == 4
    assert "interaction_trace" in body
    assert "coupling_applied" in body["interaction_trace"]


def test_project_pdf_endpoint_returns_file() -> None:
    client = TestClient(app)
    payload = {
        "wall": _payload(),
        "slab": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.3,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_bottom_m": 0.05,
            "cover_top_m": 0.05,
            "water_height_m": 3.0,
            "subgrade_kpa": 10.0,
            "soil_condition": "normal",
            "norm_preset": "ACI_BASE",
        },
        "roof": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.2,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.04,
            "cover_bottom_m": 0.04,
            "live_load_kpa": 2.0,
            "superimposed_dead_kpa": 1.0,
            "support_fixed": False,
            "norm_preset": "ACI_BASE",
        },
        "beam": _beam_payload(),
    }
    res = client.post("/project/report/pdf", json=payload)
    assert res.status_code == 200
    assert res.headers["content-type"] == "application/pdf"
    assert len(res.content) > 0


@pytest.mark.skipif(importlib.util.find_spec("ezdxf") is None, reason="ezdxf no instalado")
def test_project_dxf_endpoint_returns_file() -> None:
    client = TestClient(app)
    payload = {
        "wall": _payload(),
        "slab": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.3,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_bottom_m": 0.05,
            "cover_top_m": 0.05,
            "water_height_m": 3.0,
            "subgrade_kpa": 10.0,
            "soil_condition": "normal",
            "norm_preset": "ACI_BASE",
        },
        "roof": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.2,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.04,
            "cover_bottom_m": 0.04,
            "live_load_kpa": 2.0,
            "superimposed_dead_kpa": 1.0,
            "support_fixed": False,
            "norm_preset": "ACI_BASE",
        },
        "beam": _beam_payload(),
    }
    res = client.post("/project/report/dxf", json=payload)
    assert res.status_code == 200
    assert "application/dxf" in res.headers.get("content-type", "")
    assert len(res.content) > 0
    assert b"VISTA CORTE" in res.content
    assert b"VISTA PLANTA" in res.content
    assert b"PLANO PROYECTO TANQUE RC" in res.content


@pytest.mark.skipif(importlib.util.find_spec("ezdxf") is None, reason="ezdxf no instalado")
def test_project_dxf_water_height_follows_h_agua_max() -> None:
    import ezdxf

    def _project_payload(h_agua: float) -> dict:
        wall = _payload()
        wall["water_height_max_m"] = h_agua
        return {
            "wall": wall,
            "slab": {
                "span_x_m": 6.0,
                "span_y_m": 4.0,
                "thickness_m": 0.3,
                "f_c_mpa": 28.0,
                "fy_mpa": 420.0,
                "cover_bottom_m": 0.05,
                "cover_top_m": 0.05,
                "water_height_m": 3.0,
                "subgrade_kpa": 10.0,
                "soil_condition": "normal",
                "norm_preset": "ACI_BASE",
            },
            "roof": {
                "span_x_m": 6.0,
                "span_y_m": 4.0,
                "thickness_m": 0.2,
                "f_c_mpa": 28.0,
                "fy_mpa": 420.0,
                "cover_top_m": 0.04,
                "cover_bottom_m": 0.04,
                "live_load_kpa": 2.0,
                "superimposed_dead_kpa": 1.0,
                "support_fixed": False,
                "norm_preset": "ACI_BASE",
            },
            "beam": _beam_payload(),
        }

    def _min_agua_height(dxf_bytes: bytes) -> float:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "water_test.dxf"
            p.write_bytes(dxf_bytes)
            doc = ezdxf.readfile(p)
            msp = doc.modelspace()
            heights = []
            for e in msp.query("LWPOLYLINE[layer=='AGUA']"):
                pts = list(e.get_points("xy"))
                if len(pts) < 4:
                    continue
                ys = [float(pt[1]) for pt in pts]
                h = max(ys) - min(ys)
                if h > 1e-6:
                    heights.append(h)
            return min(heights) if heights else 0.0

    client = TestClient(app)
    low = client.post("/project/report/dxf", json=_project_payload(1.2))
    high = client.post("/project/report/dxf", json=_project_payload(3.2))
    assert low.status_code == 200
    assert high.status_code == 200
    h_low = _min_agua_height(low.content)
    h_high = _min_agua_height(high.content)
    assert h_high > h_low


def test_compare_project_scenarios_returns_rows() -> None:
    client = TestClient(app)
    payload = {
        "wall": _payload(),
        "slab": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.3,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_bottom_m": 0.05,
            "cover_top_m": 0.05,
            "water_height_m": 3.0,
            "subgrade_kpa": 10.0,
            "soil_condition": "normal",
            "norm_preset": "ACI_BASE",
        },
        "roof": {
            "span_x_m": 6.0,
            "span_y_m": 4.0,
            "thickness_m": 0.2,
            "f_c_mpa": 28.0,
            "fy_mpa": 420.0,
            "cover_top_m": 0.04,
            "cover_bottom_m": 0.04,
            "live_load_kpa": 2.0,
            "superimposed_dead_kpa": 1.0,
            "support_fixed": False,
            "norm_preset": "ACI_BASE",
        },
        "beam": _beam_payload(),
        "scenarios": ["ACI_BASE", "ACI_TECH"],
        "base_scenario": "ACI_BASE",
    }
    res = client.post("/project/compare", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert "rows" in body
    assert len(body["rows"]) == 2


def test_wall_service_override_can_force_no_cumple() -> None:
    client = TestClient(app)
    payload = _payload()
    payload["service_crack_width_limit_mm_override"] = 0.01
    res = client.post("/wall/evaluate", json=payload)
    assert res.status_code == 200
    body = res.json()
    assert body["criteria"]["servicio"] == "No cumple"
    assert body["service_check"]["crack_width_limit_mm"] == 0.01


def test_wall_geotech_overrides_change_governing_actions() -> None:
    client = TestClient(app)
    base = client.post("/wall/evaluate", json=_payload()).json()
    payload = _payload()
    payload["ka_soil_override"] = 0.60
    payload["gamma_soil_dry_kn_m3_override"] = 21.0
    payload["gamma_soil_sat_kn_m3_override"] = 22.5
    mod = client.post("/wall/evaluate", json=payload).json()
    m0 = base["load_summary"]["m_max_abs_knm_per_m"]
    m1 = mod["load_summary"]["m_max_abs_knm_per_m"]
    assert m1 != m0
